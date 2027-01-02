# Private disposable stock controls. Never read a running relation file.
test "$PWD" = /var/lib/postgresql && test ! -e local && test ! -e guard
tar xf -
sha256sum --check builds >&2
export PATH="$PWD/local/bin:$PATH" LD_LIBRARY_PATH="$PWD/local/lib"
export PGDATA="$PWD/guard" PGHOST=/tmp
test "$(command -v postgres)" = "$PWD/local/bin/postgres"
test "$(postgres --version | cut -d' ' -f3)" = 19.0
initdb --locale=C -E UTF8 --data-checksums --auth-local=trust --auth-host=reject >/dev/null
sql() { psql -X -v ON_ERROR_STOP=1 -Atq "$@"; }
start() {
    pg_ctl -s -w -l server.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=32MB -c autovacuum=off -c io_method=sync" start
    trap 'pg_ctl -s -m fast -w stop' EXIT
}
stop() {
    pg_ctl -s -m fast -w stop
    trap - EXIT
}
closed() {
    test ! -e "$PGDATA/postmaster.pid"
    test "$(stat -c %s "$PGDATA/$file")" = 8192
    sha256sum "$PGDATA/$file" |cut -f1 -d' '
}
tests="plain frozen"
if test "$method" = rowlock; then tests="share exclusive"; fi
for label in $tests; do
    echo "$label"
    start
    sql -c 'CREATE TABLE tiny AS SELECT i, i*7 AS v FROM generate_series(1,100) i'
    if test "$label" != plain; then sql -c 'VACUUM (FREEZE, ANALYZE) tiny'; fi
    sql -c CHECKPOINT
    file=$(sql -c "SELECT pg_relation_filepath('tiny')")
    stop
    closed
    start
    level=Share
    if test "$label" = exclusive; then level=Exclusive; fi
    PGAPPNAME=holder sql -v VERBOSITY=verbose -c "BEGIN; LOCK TABLE tiny IN $level MODE; SELECT pg_sleep(60)" > /dev/null 2>holder.err &
    holder=$!
    lock="SELECT pid FROM pg_locks JOIN pg_stat_activity USING(pid) WHERE application_name='holder' AND relation='tiny'::regclass AND mode='${level}Lock' AND granted"
    for _ in {1..100}; do
        backend=$(sql -c "$lock")
        test -z "$backend" || break
        sleep 0.02
    done
    [[ "$backend" =~ ^[0-9]+$ ]]
    for op in 'UPDATE tiny SET v=0' 'TRUNCATE tiny' 'VACUUM tiny' 'VACUUM FULL tiny'; do
        if PGOPTIONS="-c lock_timeout=150ms" sql -v VERBOSITY=verbose -c "$op" >/dev/null 2>failed; then exit 1; fi
        grep -q '55P03:' failed
        echo "blocked $op"
    done
    if test "$method" = rowlock; then
        if PGOPTIONS="-c lock_timeout=150ms" sql -v VERBOSITY=verbose -c 'BEGIN; SELECT v FROM tiny WHERE i=1 FOR UPDATE; ROLLBACK' >picked 2>failed; then
            test "$(cat picked)" = 7
            echo "row locked"
        else
            grep -q '55P03:' failed
            echo "row blocked"
        fi
    fi
    sql -c 'BEGIN READ ONLY; SELECT sum(v) FROM tiny; COMMIT'
    sql -c CHECKPOINT
    test "$(sql -c "$lock")" = "$backend"
    test "$(sql -c "SELECT pg_terminate_backend($backend,5000)")" = t
    if wait "$holder"; then exit 1; fi
    grep -q '57P01:' holder.err
    test -z "$(sql -c "$lock")"
    stop
    closed
    start
    sql -c 'UPDATE tiny SET v=v+1 WHERE i=1; SELECT sum(v) FROM tiny'
    sql -c 'DROP TABLE tiny'
    stop
done
test "$(du -sm "$PGDATA"|cut -f1)" -lt 512
