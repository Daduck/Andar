# Included only in the isolated 7b.2 packet, before run.sh.
run_exposure() {
    local profile i side server pairs sides summary mb
    local sizes=(2)
    case "$exposure" in
        stock) pairs=3; sides=2; server=postgres; summary=ON ;;
        million-stock) pairs=3; sides=2; server=postgres; summary=ON; sizes=(16) ;;
        check) pairs=1; sides=1; server=observed; summary=OFF ;;
        widths) pairs=1; sides=1; server=observed; summary=OFF; sizes=(2 4 8 16) ;;
        million) pairs=1; sides=1; server=observed; summary=OFF; sizes=(16) ;;
        *) exit 1 ;;
    esac
    if test "$summary" = ON; then
        test "$stock_only" = 1 && test "$server" = postgres || exit 1
    fi
    echo "$exposure" > results/stage
    for mb in "${sizes[@]}"; do
        run_profiles
    done
}

run_profiles() {
    for profile in stream cold; do
        for ((i=0; i<pairs; i++)); do
            for ((side=0; side<sides; side++)); do
                if test "$exposure" = widths || test "$exposure" = million; then
                    start "$profile-$mb-$side" "$server" "$mb"
                else
                    start "$profile-$i-$side" "$server" "$mb"
                fi
                sql -c "SELECT current_setting('server_version_num'), current_setting('shared_buffers'), current_setting('effective_io_concurrency'), current_setting('autovacuum'), current_setting('max_parallel_workers_per_gather'), current_setting('io_method'), current_setting('io_combine_limit')" > "results/$label.settings"
                step prepare
                {
                    echo "PREPARE probe AS $scan;"
                    echo "EXPLAIN (FORMAT JSON) EXECUTE probe;"
                    for ((pass=0; pass<=32; pass++)); do
                        if test "$profile" = cold && test "$pass" != 0; then
                            echo "SELECT 1 / (buffers_skipped = 0)::int FROM pg_buffercache_evict_relation('fixture'::regclass) \g /dev/null"
                        fi
                        echo "\! echo STEP pass$pass >> $log"
                        echo "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, SUMMARY $summary, FORMAT JSON) EXECUTE probe;"
                    done
                    echo "\! echo STEP answer >> $log"
                    echo "EXECUTE probe;"
                } | sql > "results/$label.sql"
                stop
            done
        done
    done
}
