if test -n "${nonce:-}${relay_size:-}"; then
    head -c "$packet_size" > packet.tar
    test "$(wc -c <packet.tar)" = "$packet_size"
    tar xf packet.tar
    if test -n "${relay_size:-}"; then
        head -c "$relay_size" > relay
        echo "$relay_sha  relay" | sha256sum -c - >&2
        chmod 700 relay
    fi
else
    tar xf -
fi
warm_mb=32
if test -n "${exposure:-}"; then
    test "$smoke" = 1 && test "$binary" = 1 || exit 1
    if test "$exposure" = demand-check; then
        test "$stock_only" = 1 && test -x local/bin/diagnostic && test ! -e capture || exit 1
    else
        if [[ "$exposure" = mapped || "$exposure" = mapped-cost ]]; then test "$(cat capture)" = A2
        else test "$(cat capture)" = A1; fi
    fi
    if [[ "$exposure" = mapped || "$exposure" = mapped-cost || "$exposure" = million* || "$exposure" = read-widths || "$exposure" = serial-widths || -n "${nonce:-}" || "$exposure" = sequence || "$exposure" = group-check || "$exposure" = cpu-check || "$exposure" = split-check ]]; then
        export fixture_rows=1000000 fixture_sum=3500003500000 warm_mb=160
    else
        export fixture_rows=400000 fixture_sum=560001400000 warm_mb=64
    fi
elif test "$binary" = 1; then
    test "$(cat capture)" = A1 && test "$smoke" = 1 && test "$stock_only" = 0 || exit 1
else
    test ! -e capture
fi
sha256sum --check builds >&2
export PATH="$PWD/local/bin:$PATH" LD_LIBRARY_PATH="$PWD/local/lib"
export PGDATA="$PWD/frozen" PGHOST=/tmp
test "$(command -v postgres)" = "$PWD/local/bin/postgres"
mkdir results
cp builds results/
printf '%s %s %s\n' "$method" "$width" "$smoke" > results/cell
(
    bash fixture.sh
) > results/export.tar
export ANDAR_DB=$(awk -F'[/|]' 'NR==1 {print $3}' export/map)
export ANDAR_HEAP=$(awk -F'[/|]' 'NR==1 {print $4}' export/map)
export ANDAR_INDEX=$(awk -F'[/|]' 'NR==2 {print $4}' export/map)
test -n "$ANDAR_DB" && test -n "$ANDAR_INDEX" && test -n "$ANDAR_HEAP"

sql() { psql -X -v ON_ERROR_STOP=1 -Atq "$@"; }
start() {
    label=$1
    log="$PWD/$label.log"
    marker="echo STEP"
    test ! -e "$log"
    if test "$binary" = 1 && test "$2" = observed; then
        export ANDAR_CAPTURE="$PWD/results/$label.events"
        export ANDAR_COUNTER="$PWD/results/$label.count"
        : > "$ANDAR_CAPTURE"
        if [[ "${exposure:-}" = mapped || "${exposure:-}" = mapped-cost ]]; then
            truncate -s 33554432 "$ANDAR_CAPTURE"
            marker="$PWD/local/bin/mark"
        fi
        printf '\0\0\0\0' > "$ANDAR_COUNTER"
    fi
    if [[ -n "${relay_size:-}" && "$2" = observed ]]; then start_relay; fi
    local -a bind=()
    if [[ "${SCAN_PLACEMENT:-}" = split ]]; then bind=(taskset -c 3); fi
    "${bind[@]}" pg_ctl -s -w -l "$log" -p "$PWD/local/bin/$2" -o "-c listen_addresses='' -k /tmp -c shared_buffers=${3}MB -c autovacuum=off -c max_parallel_workers_per_gather=0 -c effective_io_concurrency=${scan_concurrency:-16} -c io_method=$method -c io_combine_limit=${width}kB" start
    trap 'pg_ctl -s -m fast -w stop' EXIT
    test "$(sql -c 'SHOW io_method')" = "$method"
    test "$(sql -c 'SHOW io_combine_limit')" = "${width}kB"
    if test -n "${ANDAR_CAPTURE:-}"; then log=$ANDAR_CAPTURE; fi
}
stop() {
    if [[ -n "${relay_size:-}" && -n "${ANDAR_CAPTURE:-}" ]]; then stop_relay; fi
    pg_ctl -s -m fast -w stop
    trap - EXIT
    if test -n "${ANDAR_CAPTURE:-}"; then
        if [[ "${exposure:-}" = mapped || "${exposure:-}" = mapped-cost ]]; then
            # All writers have exited. Keep the bounded prefix, including any holes.
            local count
            count=$(od -An -tu4 "$ANDAR_COUNTER")
            (( count > 0 && count <= 524288 ))
            truncate -s "$((64 * count))" "$ANDAR_CAPTURE"
            if [[ "$exposure" = mapped-cost ]]; then gzip -1 "$ANDAR_CAPTURE"; fi
        fi
        unset ANDAR_CAPTURE ANDAR_COUNTER
    else
        awk '/^(ANDAR |STEP )/' "$log" > "results/$label.events"
    fi
}
step() { $marker "$1" >> "$log"; }
start setup postgres 32
sql -c "CREATE EXTENSION pg_prewarm"
stop
point="SELECT value FROM fixture WHERE id=42"
scan="SELECT sum(value) FROM fixture"
if [[ "$stock_only" = 0 && "${exposure:-}" != mapped-cost ]]; then
    for work in point scan; do
        query=${!work}
        start "$work" observed "$warm_mb"
        step prepare
        {
            echo "PREPARE probe AS $query;"
            echo "EXPLAIN (FORMAT JSON) EXECUTE probe;"
            for phase in cold warm; do
                echo "\\! $marker $phase >> $log"
                echo "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) EXECUTE probe;"
            done
            echo "\\! $marker answer >> $log"
            echo "EXECUTE probe;"
        } | sql > "results/$work.sql"
        stop
    done
    start single observed 32
    step prefetch
    sql -c "SELECT pg_prewarm('fixture','prefetch','main',0,15)" > results/single.sql
    step read
    sql -c "SELECT pg_prewarm('fixture','read','main',0,15)" >> results/single.sql
    stop

    for fault in partial error cancel; do
        if test "$fault" = partial && test "$width" = 8; then continue; fi
        export ANDAR_FAULT="$fault" ANDAR_BLOCK=0
        if test "$fault" = partial; then
            if test "$binary" = 1; then
                # The first combined range in both original 128 KiB scans starts at 1.
                ANDAR_BLOCK=1
            else
                ANDAR_BLOCK=$(awk -v heap="$ANDAR_HEAP" '$2=="B" && $10==heap && $13>1 {print $12; exit}' results/scan.events)
            fi
            test -n "$ANDAR_BLOCK"
        fi
        start "$fault" observed "$warm_mb"
        step inject
        prefix=""
        if test "$fault" = cancel; then prefix="SET statement_timeout='100ms';"; fi
        if sql -v VERBOSITY=verbose -c "$prefix $scan" > "results/$fault.sql" 2> "$fault.err"; then
            test "$fault" = partial
        else
            test "$fault" != partial
            awk '/ERROR:/ {print $2}' "$fault.err" > "results/$fault.sql"
        fi
        stop
        unset ANDAR_FAULT ANDAR_BLOCK
        start "recover-$fault" observed "$warm_mb"
        step recover
        sql -c "$scan" > "results/recover-$fault.sql"
        stop
    done
fi

if test -n "${exposure:-}"; then
    if test -n "${relay_probe:-}"; then relay_controls; else run_exposure; fi
elif test "$smoke" = 0; then
    pairs=6
    last=8
    if test "$stock_only" = 1; then
        pairs=3
        last=64
    fi
    for ((i=0; i<pairs; i++)); do
        for side in 0 1; do
            server=postgres
            if test "$stock_only" = 0 && test "$i" != 0 && test "$side" = "$((i%2))"; then server=observed; fi
            start "time-$i-$side" "$server" 2
            if test "$stock_only" = 1; then
                sql -c "SELECT current_setting('server_version_num'), current_setting('shared_buffers'), current_setting('effective_io_concurrency'), current_setting('autovacuum'), current_setting('max_parallel_workers_per_gather'), current_setting('io_method'), current_setting('io_combine_limit')" > "results/$label.settings"
            fi
            step prepare
            {
                echo "PREPARE probe AS $scan;"
                for ((pass=0; pass<=last; pass++)); do
                    echo "\\! $marker pass$pass >> $log"
                    echo "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) EXECUTE probe;"
                done
                echo "\\! $marker answer >> $log"
                echo "EXECUTE probe;"
            } | sql > "results/$label.sql"
            stop
        done
    done
fi
pg_controldata "$PGDATA" | grep -Eq '^Database cluster state: +shut down$'
pg_checksums --check -D "$PGDATA" >/dev/null
while IFS='|' read -r name path bytes; do
    for suffix in "" _fsm _vm _init; do
        if test -f "export/$name$suffix.bin"; then
            test -f "$PGDATA/$path$suffix"
        fi
    done
    for src in "$PGDATA/$path" "$PGDATA/$path"_* "$PGDATA/$path".*; do
        test -f "$src" || continue
        suffix=${src#"$PGDATA/$path"}
        cmp "$src" "export/$name$suffix.bin"
    done
done < export/map
test "$(du -sb results | cut -f1)" -lt 134000000
cd results
tar -cf - -- *
