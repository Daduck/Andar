# Isolated fixture. Each cell starts a fresh shared buffer pool.
export PGDATA=/var/lib/postgresql/visibility PGHOST=/tmp
test "$(postgres --version | cut -d' ' -f3)" = 19.0
initdb --locale=C -E UTF8 --data-checksums --auth-local=trust --auth-host=reject >/dev/null
start() {
    pg_ctl -s -w -l /tmp/sql.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=32MB -c autovacuum=off -c max_parallel_workers_per_gather=0 -c effective_io_concurrency=16 -c io_method=$method -c io_combine_limit=${1}kB" start
    trap 'pg_ctl -s -m fast -w stop' EXIT
}
stop() {
    pg_ctl -s -m fast -w stop
    trap - EXIT
}
sql() { psql -X -v ON_ERROR_STOP=1 -Atq "$@"; }
start 8
sql <<'SQL'
CREATE TABLE fixture (id integer PRIMARY KEY, value integer NOT NULL);
INSERT INTO fixture SELECT i, i*7 FROM generate_series(1,50000) i;
VACUUM (FREEZE, ANALYZE) fixture;
CHECKPOINT;
SQL
test "$(sql -c 'SELECT count(*),sum(value) FROM fixture')" = '50000|8750175000'
test "$(sql -c 'SELECT value FROM fixture WHERE id=42')" = 294
stop
sample="SELECT pg_stat_force_next_flush();
SELECT json_build_array(sum(reads),sum(read_bytes),sum(hits)) FROM pg_stat_get_backend_io(pg_backend_pid()) WHERE object='relation';"
for width in 8 128; do
    for workload in point scan; do
        start "$width"
        query='SELECT value FROM fixture WHERE id=42'
        if test "$workload" = scan; then query='SELECT sum(value) FROM fixture'; fi
        {
            echo "SET stats_fetch_consistency=none;"
            echo "SELECT json_build_array(current_setting('io_method'),current_setting('io_combine_limit'),current_setting('block_size'),current_setting('effective_io_concurrency'),'$workload');"
            if test "$prepared" = 1; then
                echo "PREPARE probe AS $query;"
                echo "EXPLAIN (FORMAT JSON) EXECUTE probe;"
                query='EXECUTE probe'
            fi
            echo "$sample"
            echo "$sample"
            echo "$sample"
            for phase in cold warm repeat; do
                echo "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) $query;"
                echo "$sample"
            done
        } | sql
        stop
    done
done
