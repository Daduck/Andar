# Only inside lab.isolated. Read relation files only after a clean stop.
export PGDATA="$PWD/control" PGHOST=/tmp
test "$(postgres --version | cut -d' ' -f3)" = 19.0
mkdir snapshots
initdb --locale=C -E UTF8 --data-checksums --auth-local=trust --auth-host=reject >/dev/null
sql() { psql -X -v ON_ERROR_STOP=1 -Atq "$@"; }
fill="INSERT INTO fixture SELECT i, i*7 FROM generate_series(1,100) i"
for stage in initial update restore rewrite empty refill; do
    pg_ctl -s -w -l /tmp/control.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=16MB -c autovacuum=off" start
    trap 'pg_ctl -s -m fast -w stop' EXIT
    case "$stage" in
        initial) sql -c "CREATE TABLE fixture (id integer, value integer)" -c "$fill" ;;
        update) sql -c "UPDATE fixture SET value=value+1 WHERE id=1" ;;
        restore) sql -c "UPDATE fixture SET value=value-1 WHERE id=1" ;;
        rewrite) sql -c "VACUUM FULL fixture" ;;
        empty) sql -c "TRUNCATE fixture" ;;
        refill) sql -c "$fill" ;;
    esac
    line=$(sql -c "SELECT pg_relation_filepath('fixture'),pg_relation_size('fixture'),count(*),coalesce(sum(value),0) FROM fixture")
    pg_ctl -s -m fast -w stop
    trap - EXIT
    path=${line%%|*}
    [[ "$path" =~ ^base/[0-9]+/[0-9]+$ ]]
    cp "$PGDATA/$path" "snapshots/$stage.bin"
    printf '%s|%s|%s\n' "$stage" "$line" "$(sha256sum "snapshots/$stage.bin" | cut -d' ' -f1)" >> snapshots/manifest
done
tar -C snapshots -cf - manifest initial.bin update.bin restore.bin rewrite.bin empty.bin refill.bin
