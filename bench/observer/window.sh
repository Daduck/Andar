# Only through lab.isolated in a fresh container. Inputs are trusted build packets.
test "$PWD" = /var/lib/postgresql && test ! -e local && test ! -e probe
test "${method}" = sync || test "$method" = worker
tar xf -
sha256sum --check builds >&2
export PATH="$PWD/local/bin:$PATH" LD_LIBRARY_PATH="$PWD/local/lib"
export PGDATA="$PWD/probe" PGHOST=/tmp
test "$(command -v postgres)" = "$PWD/local/bin/postgres"
test "$(postgres --version | cut -d' ' -f3)" = 19.0
mkdir results
cp builds results/
echo "$method" >results/method
initdb --locale=C -E UTF8 --data-checksums --auth-local=trust --auth-host=reject >/dev/null
sql() { psql -X -v ON_ERROR_STOP=1 -Atq "$@"; }
start() {
    label=$1
    test ! -e "$label.log"
    pg_ctl -s -w -l "$label.log" -p "$PWD/local/bin/$2" -o "-c listen_addresses='' -k /tmp -c shared_buffers=32MB -c autovacuum=off -c max_parallel_workers_per_gather=0 -c effective_io_concurrency=16 -c io_method=$method -c io_combine_limit=128kB" start
    trap 'pg_ctl -s -m fast -w stop' EXIT
    test "$(sql -c 'SHOW io_method')" = "$method"
}
stop() {
    pg_ctl -s -m "${1:-fast}" -w stop
    trap - EXIT
}
unset ANDAR_WINDOW
start init postgres
sql <<'SQL'
CREATE TABLE fixture (id integer NOT NULL, value integer NOT NULL);
INSERT INTO fixture SELECT i, i*7 FROM generate_series(1,50000) i;
VACUUM (FREEZE, ANALYZE) fixture;
CHECKPOINT;
SQL
file=$(sql -c "SELECT pg_relation_filepath('fixture')")
echo "$file" > results/file
stop
test "$(stat -c %s "$PGDATA/$file")" = 1818624
cp "$PGDATA/$file" saved
scan='SELECT sum(value) FROM fixture;'
for label in stock off enabled partial error cancel terminate corrupt ignored zero; do
    binary=window
    test "$label" != stock || binary=postgres
    unset ANDAR_WINDOW
    dd if=/dev/zero of=window.bin bs=262144 count=1 status=none
    fault=0
    case "$label" in
        partial) fault=1 ;;
        error) fault=2 ;;
        corrupt|ignored|zero)
            cp saved "$PGDATA/$file"
            # Modify only a checksum byte in block zero of the stopped disposable cluster.
            old=$(od -An -tu1 -j8 -N1 "$PGDATA/$file")
            printf '%b' "$(printf '\\%03o' "$((old ^ 1))")" | dd of="$PGDATA/$file" bs=1 seek=8 conv=notrunc status=none ;;
    esac
    if [[ $label != stock && $label != off ]]; then
        export ANDAR_WINDOW="${file#base/}/$fault"
    fi
    start "$label" "$binary"
    answer=results/$label.answer
    case "$label" in
        cancel|terminate)
            PGAPPNAME=window_reader sql -v VERBOSITY=verbose -c 'SELECT pg_sleep(0.005) FROM fixture' >/dev/null 2>"$label.err" &
            reader=$!
            action=pg_${label}_backend
            for _ in {1..100}; do
                hit=$(sql -c "SELECT $action(pid) FROM pg_stat_activity WHERE application_name='window_reader' AND wait_event='PgSleep'")
                if test "$hit" = t; then break; fi
                sleep 0.02
            done
            test "$hit" = t
            if wait "$reader"; then exit 1; fi
            code=57014
            test "$label" != terminate || code=57P01
            grep -q "$code" "$label.err"
            echo "$code" > "$answer"
            test "$(sql -c 'SELECT 1')" = 1 ;;
        corrupt|error)
            if sql -v VERBOSITY=verbose -c "$scan" > /dev/null 2>"$label.err"; then exit 1; fi
            grep -Eo '(XX001|58030):' "$label.err" |head -1 > "$answer" ;;
        ignored) sql -c "SET ignore_checksum_failure=on; $scan" > "$answer" ;;
        zero) sql -c "SET zero_damaged_pages=on; $scan" > "$answer" ;;
        *) sql -c "$scan" > "$answer" ;;
    esac
    stop
    mv window.bin "results/$label.bin"
    echo "completed $label" >&2
done
unset ANDAR_WINDOW
cp saved "$PGDATA/$file"
# Probe independent change cases only on a second relation.
start mutable postgres
sql -c "CREATE TABLE tiny AS SELECT i, i*7 AS v FROM generate_series(1,100) i"
sql -c CHECKPOINT
tiny=$(sql -c "SELECT pg_relation_filepath('tiny')")
stop
snapshot() {
    test ! -e "$PGDATA/postmaster.pid"
    echo "$1 $tiny $(stat -c %s "$PGDATA/$tiny") $(sha256sum "$PGDATA/$tiny"|cut -d' ' -f1)" >> results/snapshots
}
snapshot initial
for item in hint freeze frozen rollback crash restart rewrite truncate refill; do
    start "$item" postgres
    case "$item" in
        hint|frozen) sql -c 'BEGIN READ ONLY; SELECT sum(v) FROM tiny; COMMIT' >"results/$item.sum" ;;
        freeze) sql -c 'VACUUM (FREEZE, ANALYZE) tiny' ;;
        rollback) sql -c 'BEGIN; UPDATE tiny SET v=0 WHERE i=1; ROLLBACK' ;;
        crash) sql -c 'BEGIN; UPDATE tiny SET v=1; ROLLBACK' ;;
        rewrite) sql -c 'VACUUM FULL tiny' ;;
        truncate) sql -c 'TRUNCATE tiny' ;;
        refill) sql -c 'INSERT INTO tiny SELECT i,i*7 FROM generate_series(1,100) i' ;;
    esac
    tiny=$(sql -c "SELECT pg_relation_filepath('tiny')")
    case "$item" in
        hint|frozen|freeze) ;;
        *) sql -c 'SELECT coalesce(sum(v),0) FROM tiny' >"results/$item.sum" ;;
    esac
    if test "$item" = crash; then
        stop immediate
    else
        sql -c CHECKPOINT
        stop
    fi
    snapshot "$item"
done
chmod 400 "$PGDATA/$tiny"
start permissions postgres
if sql -c 'BEGIN READ ONLY; SELECT sum(v) FROM tiny; COMMIT' > results/permissions 2>permission.err; then
    echo "read succeeded" >&2
else
    grep -q 'Permission denied' permission.err
    echo denied > results/permissions
fi
stop
chmod 600 "$PGDATA/$tiny"
test "$(du -sm "$PGDATA" |cut -f1)" -lt 512
tar -cf - results
