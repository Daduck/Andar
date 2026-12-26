set -euo pipefail
export PGDATA=/var/lib/postgresql/lab PGHOST=/tmp
initdb --locale=C -E UTF8 --auth-local=trust --auth-host=reject >/dev/null
pg_ctl -l /tmp/server.log -o "-c listen_addresses='' -k /tmp" -w start
trap 'pg_ctl -m fast -w stop' EXIT
sql() { psql -X -v ON_ERROR_STOP=1 -Atq "$@"; }
version=$(sql -c 'SHOW server_version_num')
(( version >= 190000 && version < 200000 ))
test "$(sql -c 'SHOW block_size')" = 8192
for tool in postgres pg_ctl initdb pgbench psql pg_config; do
    "$tool" --version | grep ' 19\.'
done
pg_config --configure
sql -c "SELECT version(); SELECT name, setting, unit FROM pg_settings ORDER BY name"
sql -f fixture.sql | tee /tmp/check
grep -qxF '294|900000|44550000' /tmp/check
sql -c 'SELECT indexdef FROM pg_indexes WHERE schemaname = current_schema()'
sql -c 'EXPLAIN (ANALYZE, BUFFERS) SELECT value FROM active WHERE id = 42' | tee /tmp/point
grep -q 'Index Scan' /tmp/point
sql -c "EXPLAIN (ANALYZE, BUFFERS) $(cat scan.sql)" | tee /tmp/plan
grep -q 'Seq Scan on history' /tmp/plan
grep -Eq 'Buffers: shared .*([0-9]+)' /tmp/plan
snapshot="SELECT coalesce(sum(reads),0),coalesce(sum(read_bytes),0),coalesce(sum(hits),0)
          FROM pg_stat_io WHERE object='relation'"
for clients in 1 8; do
    for extra in 0 1; do
        echo "clients=$clients report=$extra seconds=$SECONDS_PER_TRIAL rate=2000"
        pgbench -n --random-seed=42 -c "$clients" -T 1 -R 2000 -f lookup.sql >/dev/null
        sql -f scan.sql
        sleep 1
        before=$(sql -F ' ' -c "$snapshot")
        if test -r /sys/fs/cgroup/io.stat; then cat /sys/fs/cgroup/io.stat; fi
        if (( extra )); then
            pgbench -n -T "$SECONDS_PER_TRIAL" -c 1 -f scan.sql >/tmp/report &
            job=$!
        fi
        pgbench -n --random-seed=42 -c "$clients" -T "$SECONDS_PER_TRIAL" -R 2000 -f lookup.sql
        if (( extra )); then wait "$job"; cat /tmp/report; fi
        sleep 1
        read -r r b h <<< "$before"
        read -r rr bb hh <<< "$(sql -F ' ' -c "$snapshot")"
        echo "pg_stat_io delta reads=$((rr-r)) bytes=$((bb-b)) hits=$((hh-h))"
        if test -r /sys/fs/cgroup/io.stat; then cat /sys/fs/cgroup/io.stat; fi
    done
done
