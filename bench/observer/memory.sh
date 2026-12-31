# Included after the verified PostgreSQL packet and a fresh initdb.
profile=${profile:-cold}
probe=${probe:-0}
fixture_rows=${fixture_rows:-1000000}
[[ "$fixture_rows" = 1000000 || "$fixture_rows" = 2000000 ]]
mkdir results
cp builds results/builds
sql() {
    psql -X -v ON_ERROR_STOP=1 -Atq postgres
}

admit() {
    if test "$nonce" = smoke; then return; fi
    local key="$nonce:worker-$width-$profile-$pair-$side:$1" reply
    echo "ADMIT $key" >&2
    if ! IFS= read -r -t 2 reply || [[ "$reply" != "$key clear "* ]]; then
        (cd results && tar -cf - -- *)
        exit 2
    fi
    echo "$reply" >> results/activity
}

block() {
    echo 'SELECT pg_backend_pid() AS scan_pid \gset'
    echo '\setenv SCAN_PID :scan_pid'
    if [[ "$SCAN_PLACEMENT" = split ]]; then
        echo '\! taskset -cp 2 "$SCAN_PID" >/dev/null'
    fi
    echo "SELECT json_build_array(current_setting('server_version_num'),current_setting('shared_buffers'),current_setting('max_connections'),current_setting('effective_io_concurrency'),current_setting('autovacuum'),current_setting('max_parallel_workers_per_gather'),current_setting('io_method'),current_setting('io_combine_limit'));"
    echo 'PREPARE probe AS SELECT sum(value) FROM fixture;'
    echo "SELECT 1 / (buffers_skipped = 0)::int FROM pg_buffercache_evict_relation('fixture'::regclass) \g /dev/null"
    echo 'EXPLAIN (ANALYZE, BUFFERS, IO, TIMING OFF, SUMMARY OFF, FORMAT JSON) EXECUTE probe;'
    local pass
    for ((pass=0; pass<=32; pass++)); do
        if ((pass)); then
            if test "$profile" = cold; then
                echo "SELECT 1 / (buffers_skipped = 0)::int FROM pg_buffercache_evict_relation('fixture'::regclass) \g /dev/null"
            fi
            if ((probe)); then
                echo 'EXECUTE probe;'
            elif test "$mode" = p; then
                echo '\timing on'
                echo 'EXECUTE probe;'
                echo '\timing off'
            else
                echo 'EXPLAIN (ANALYZE, BUFFERS, IO, TIMING OFF, SUMMARY OFF, FORMAT JSON) EXECUTE probe;'
            fi
        fi
        if test "$mode" = p; then
            echo 'SELECT pg_stat_force_next_flush() \g /dev/null'
            echo "SELECT json_build_array(heap_blks_read,heap_blks_hit) FROM pg_statio_user_tables WHERE relname = 'fixture';"
        fi
        if ((!probe && pass%8 == 0)); then
            echo "\! bash scheduler.sh $pass >results/$id.at$pass"
        fi
    done
    echo 'EXECUTE probe;'
}

member() {
    local id=$1 nonce=$2 mb=$3 width=$4 mode=$5 pair=$6 side=$7
    local profile=${9:-$profile}
    local -a bind=()
    export SCAN_PLACEMENT=${8:-}
    case "$SCAN_PLACEMENT" in
        free) bind=(taskset -c 0-3) ;;
        split) bind=(taskset -c 3) ;;
        "") ;;
        *) exit 1 ;;
    esac
    export SCAN_SERVER=diagnostic ANDAR_WAIT=$mode
    if test "$mode" = p; then export SCAN_SERVER=postgres; fi
    admit open
    "${bind[@]}" pg_ctl -s -w -l server.log -p "$PWD/local/bin/$SCAN_SERVER" -o "-c listen_addresses='' -k /tmp -c shared_buffers=${mb}MB -c max_connections=100 -c autovacuum=off -c max_parallel_workers_per_gather=0 -c effective_io_concurrency=1 -c io_method=worker -c io_combine_limit=${width}kB" start || { tail server.log >&2; exit 1; }
    if test "$id" = 0; then
        sql <<SQL
CREATE EXTENSION pg_buffercache;
CREATE TABLE fixture(id integer, value integer);
INSERT INTO fixture SELECT i,i*7 FROM generate_series(1,$fixture_rows) AS i;
VACUUM (FREEZE, ANALYZE) fixture;
CHECKPOINT;
SQL
    fi
    admit begin
    block | sql > "results/$id.sql"
    admit end
    if ((!probe)); then
        for edge in 0 8 16 24 32; do
            grep -q "^boundary $edge $SCAN_HZ " "results/$id.at$edge"
        done
    fi
    pg_ctl -s -w -m fast stop
}
