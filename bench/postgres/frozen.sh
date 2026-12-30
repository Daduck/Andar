# Only stdin of the pinned, network-disabled, disposable 7a container.
export PGDATA=/var/lib/postgresql/frozen PGHOST=/tmp
test "$(postgres --version | cut -d' ' -f3)" = 19.0
mkdir export
initdb --locale=C -E UTF8 --data-checksums --auth-local=trust --auth-host=reject >/dev/null
start() {
    pg_ctl -s -w -l /tmp/frozen.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=${warm_mb:-32}MB -c autovacuum=off -c max_parallel_workers_per_gather=0 -c io_method=$method" start
    trap 'pg_ctl -s -m fast -w stop' EXIT
}
stop() {
    pg_ctl -s -m fast -w stop
    trap - EXIT
}
sql() { psql -X -v ON_ERROR_STOP=1 -Atq "$@"; }
start
sql -v rows="${fixture_rows:-50000}" <<'SQL'
CREATE EXTENSION pg_buffercache;
CREATE TABLE fixture (id integer PRIMARY KEY, value integer NOT NULL);
INSERT INTO fixture SELECT i, i*7 FROM generate_series(1,:rows) i;
VACUUM (FREEZE, ANALYZE) fixture;
CHECKPOINT;
SQL
test "$(sql -c 'SHOW block_size')" = 8192
test "$(sql -c 'SHOW io_method')" = "$method"
test "$(sql -c 'SELECT count(*),sum(value) FROM fixture')" = "${fixture_rows:-50000}|${fixture_sum:-8750175000}"
test "$(sql -c 'SELECT value FROM fixture WHERE id=42')" = 294
sql -c "SELECT relname,pg_relation_filepath(oid),pg_relation_size(oid) FROM pg_class WHERE oid IN ('fixture'::regclass,'fixture_pkey'::regclass) ORDER BY 1" > export/map
sql -c 'SELECT system_identifier FROM pg_control_system()' > export/cluster
echo "$method" > export/method
stop
for workload in point scan; do
    start
    query='SELECT value FROM fixture WHERE id=42'
    if test "$workload" = scan; then query='SELECT sum(value) FROM fixture'; fi
    for phase in before cold warm; do
        if test "$phase" != before; then
            sql -c "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) $query" > "export/$workload-$phase.json"
        fi
        sql -c "SELECT c.relname,b.relblocknumber FROM pg_buffercache b JOIN pg_class c ON pg_relation_filenode(c.oid)=b.relfilenode WHERE c.oid IN ('fixture'::regclass,'fixture_pkey'::regclass) AND b.reldatabase=(SELECT oid FROM pg_database WHERE datname=current_database()) AND b.relforknumber=0 ORDER BY 1,2" > "export/$workload-$phase.blocks"
    done
    stop
done
test ! -e "$PGDATA/postmaster.pid"
pg_controldata "$PGDATA" | grep -Eq '^Database cluster state: +shut down$'
pg_checksums --check -D "$PGDATA" >/dev/null
while IFS='|' read -r name path bytes; do
    [[ "$path" =~ ^base/[0-9]+/[0-9]+$ ]]
    [[ "$name" = fixture || "$name" = fixture_pkey ]]
    test "$(stat -c %s "$PGDATA/$path")" = "$bytes"
    for src in "$PGDATA/$path" "$PGDATA/$path"_* "$PGDATA/$path".*; do
        test -f "$src" || continue
        suffix=${src#"$PGDATA/$path"}
        case "$suffix" in ''|_fsm|_vm) ;; *) exit 1 ;; esac
        cp "$src" "export/$name$suffix.bin"
        cmp "$src" "export/$name$suffix.bin"
    done
done < export/map
cd export
sha256sum *.bin > checks
test "$(du -sb . | cut -f1)" -le 65000000
tar -cf - -- *
