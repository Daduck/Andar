# Included only in the isolated 7b.2 packet, before run.sh.
run_exposure() {
    local profile i side server pairs sides summary mb
    local sizes=(2)
    case "$exposure" in
        mapped-cost) pairs=6; sides=2; server=postgres; summary=ON; sizes=(16) ;;
        stock) pairs=3; sides=2; server=postgres; summary=ON ;;
        million-stock|guarded-stock|scheduler|group-stock|cpu-stock|split-stock) pairs=3; sides=2; server=postgres; summary=ON; sizes=(16) ;;
        limit-check|read-check|serial-check|wait-check|demand-check)
            pairs=3; sides=2; server=postgres; summary=OFF; sizes=(16)
            if test "$exposure" != limit-check; then export SCAN_READS=1; fi
            export SCAN_MODES=1 SCAN_FENCE=1 ;;
        group-check|cpu-check|split-check) pairs=1; sides=1; server=postgres; summary=OFF; sizes=(16) ;;
        sequence) test "$stock_only" = 1 || exit 1
            echo sequence > results/stage
            summary=OFF
            run_sequence
            return ;;
        check) pairs=1; sides=1; server=observed; summary=OFF ;;
        widths) pairs=1; sides=1; server=observed; summary=OFF; sizes=(2 4 8 16) ;;
        mapped|million|read-widths|serial-widths) pairs=1; sides=1; server=observed; summary=OFF; sizes=(16) ;;
        *) exit 1 ;;
    esac
    if [[ "$exposure" = split-* || "$exposure" = mapped-cost ]]; then
        export SCAN_MODES=1 SCAN_FENCE=1 SCAN_READS=1 SCAN_PLACEMENT=split
    fi
    if [[ "$exposure" = cpu-* ]]; then export SCAN_MODES=1; fi
    if [[ "$exposure" = group-* || -n "${SCAN_MODES:-}" ]]; then
        SCAN_HZ=$(getconf CLK_TCK)
        test "$SCAN_HZ" = 100
        export SCAN_HZ
    fi
    if [[ "$summary" = ON && "$exposure" != mapped-cost ]]; then
        test "$stock_only" = 1 && test "$server" = postgres || exit 1
    fi
    echo "$exposure" > results/stage
    for mb in "${sizes[@]}"; do
        run_profiles
    done
}

scan_block() {
    local pass io=""
    if [[ "$exposure" = wait-check || "$exposure" = demand-check ]]; then io="IO, "; fi
    if [[ "$exposure" = scheduler || -n "${SCAN_HZ:-}" ]]; then
        echo 'SELECT pg_backend_pid() AS scan_pid \gset'
        echo '\setenv SCAN_PID :scan_pid'
        if [[ "${SCAN_PLACEMENT:-}" = split ]]; then
            echo '\! taskset -cp 2 "$SCAN_PID" >/dev/null'
        fi
    fi
    echo "PREPARE probe AS $scan;"
    echo "EXPLAIN (FORMAT JSON) EXECUTE probe;"
    for ((pass=0; pass<=32; pass++)); do
        if test "$exposure" = scheduler && test "$pass" = 1; then
            echo "\! bash scheduler.sh > results/$label.before"
        fi
        if test "$profile" = cold && test "$pass" != 0; then
            echo "SELECT 1 / (buffers_skipped = 0)::int FROM pg_buffercache_evict_relation('fixture'::regclass) \g /dev/null"
        fi
        echo "\! $marker pass$pass >> $log"
        echo "EXPLAIN (ANALYZE, BUFFERS, ${io}TIMING OFF, SUMMARY $summary, FORMAT JSON) EXECUTE probe;"
        if [[ -n "${SCAN_HZ:-}" ]] && ((pass%8 == 0)); then
            echo "\! bash scheduler.sh $pass > results/$label.at$pass"
        fi
    done
    if test "$exposure" = scheduler; then
        echo "\! bash scheduler.sh > results/$label.after"
    fi
    echo "\! $marker answer >> $log"
    echo "EXECUTE probe;"
}

run_sequence() {
    local phase block
    for profile in stream cold; do
        for phase in first restart; do
            start "$profile-$phase" postgres 16
            {
                for block in "$phase" retained; do
                    echo "\o results/$profile-$block.settings"
                    echo "SELECT current_setting('server_version_num'), current_setting('shared_buffers'), current_setting('effective_io_concurrency'), current_setting('autovacuum'), current_setting('max_parallel_workers_per_gather'), current_setting('io_method'), current_setting('io_combine_limit'), pg_backend_pid(), extract(epoch from pg_postmaster_start_time());"
                    echo "\o results/$profile-$block.sql"
                    scan_block
                    echo "DEALLOCATE probe;"
                    if test "$phase" = restart; then break; fi
                done
            } | sql
            stop
        done
    done
}

admit_member() {
    local key="$nonce:$method-$width-$profile-$i-$side:$1" reply
    echo "ADMIT $key" >&2
    if ! IFS= read -r -t 2 reply || [[ "$reply" != "$key clear "* ]]; then
        # Preserve evidence from earlier members. A failed container has no receipt.
        (cd results && tar -cf - -- *)
        exit 2
    fi
    echo "$reply" >> results/activity
}

run_profiles() {
    local first=$width scan_concurrency=16 pause=${restart_arm:-}
    if [[ -n "${confirmation_arm:-}" ]]; then
        test -z "$pause" && test "$stock_only" = 0 && test "$confirmation_arm" = B || exit 1
        pause=B
    fi
    if [[ "$exposure" = serial-* || "$exposure" = wait-check ]]; then scan_concurrency=1; fi
    local -a steps=(8 16 24 128)
    local -a limits=(24 128 24 24 128 128) modes=(n n n h n h)
    local index
    for profile in stream cold; do
        for ((i=0; i<pairs; i++)); do
            for ((side=0; side<sides; side++)); do
                if test "$exposure" = mapped-cost; then
                    server=postgres
                    if [[ -n "${restart_arm:-}" ]]; then
                        test "$stock_only" = 1 && test "$method-$width" = sync-8 || exit 1
                        test "$restart_arm" = A || test "$restart_arm" = B || exit 1
                    elif (( i > 0 && side == i % 2 )); then
                        server=observed
                    fi
                    export SCAN_SERVER=$server
                elif test "$exposure" = demand-check; then
                    server=diagnostic
                    export SCAN_SERVER=diagnostic
                    scan_concurrency=1
                    index=$((2*i+side))
                    if test "$first" = 128; then index=$((5-index)); fi
                    width=${limits[index]}
                    export ANDAR_WAIT=${modes[index]}
                elif [[ "$exposure" = read-check || "$exposure" = serial-check || "$exposure" = wait-check ]]; then
                    if test "$first" = 8; then width=${steps[i+side]}
                    else width=${steps[3-i-side]}; fi
                elif test "$exposure" = limit-check; then
                    width=$first
                    if (((i+side)%2)); then width=$((136-first)); fi
                fi
                if test -n "${nonce:-}"; then admit_member open; fi
                if [[ -n "$pause" ]]; then
                    before=$EPOCHREALTIME
                    if test "$pause" = B; then sleep 2; fi
                    echo "$profile-$i-$side $pause $before $EPOCHREALTIME" >> results/restarts
                fi
                if test "$exposure" = mapped || test "$exposure" = widths || test "$exposure" = million ||
                    test "$exposure" = read-widths || test "$exposure" = serial-widths; then
                    start "$profile-$mb-$side" "$server" "$mb"
                else
                    start "$profile-$i-$side" "$server" "$mb"
                fi
                sql -c "SELECT current_setting('server_version_num'), current_setting('shared_buffers'), current_setting('effective_io_concurrency'), current_setting('autovacuum'), current_setting('max_parallel_workers_per_gather'), current_setting('io_method'), current_setting('io_combine_limit')" > "results/$label.settings"
                step prepare
                if test -n "${nonce:-}"; then admit_member begin; fi
                scan_block | sql > "results/$label.sql"
                if test "$exposure" = demand-check; then
                    for edge in 0 8 16 24 32; do
                        grep -q "^boundary $edge $SCAN_HZ " "results/$label.at$edge"
                    done
                fi
                if test -n "${nonce:-}"; then admit_member end; fi
                stop
            done
        done
    done
}
