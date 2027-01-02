# Fresh stock 19.0 cluster. Reuse window_lock.sh setup through closed().
mkfifo commands
exec 3<>commands
wait_for() {
    local actual
    for _ in {1..250}; do
        actual=$(sql -c "$1" 2>/dev/null || true)
        if test "$actual" = "$2"; then return; fi
        sleep 0.02
    done
    echo "Expected $2 from $1, got $actual" >&2
    exit 1
}
start
sql -c 'CREATE TABLE decisions (label text PRIMARY KEY)'
for variant in plain frozen; do
    sql -c 'CREATE TABLE tiny AS SELECT i, i*7 AS v FROM generate_series(1,100) i'
    if test "$variant" = frozen; then sql -c 'VACUUM (FREEZE, ANALYZE) tiny'; fi
    sql -c CHECKPOINT
    file=$(sql -c "SELECT pg_relation_filepath('tiny')")
    stop
    before=$(closed)
    start
    # A cold read of committed tuples can set hint bits under EXCLUSIVE.
    sql -c 'BEGIN; LOCK TABLE tiny IN EXCLUSIVE MODE; SELECT sum(v) FROM tiny; COMMIT' >answer
    test "$(cat answer)" = 35350
    sql -c CHECKPOINT
    stop
    echo "read $variant $before $(closed)"
    start
    sql -c 'DROP TABLE tiny'
done
for label in commit rollback subabort retained promoted cancel terminate_copy terminate_compare crash; do
    sql -c 'CREATE TABLE tiny AS SELECT i, i*7 AS v FROM generate_series(1,100) i'
    sql -c 'VACUUM (FREEZE, ANALYZE) tiny'
    sql -c CHECKPOINT
    # A pending reply remains outside the database. Only the transaction
    # holding the lock may create a provisional decision.
    setup="BEGIN;"
    if [[ $label == subabort || $label == promoted ]]; then setup+=" SAVEPOINT s;"; fi
    setup+=" LOCK TABLE tiny IN EXCLUSIVE MODE;"
    if [[ $label == retained ]]; then setup+=" SAVEPOINT s; ROLLBACK TO s;"; fi
    if [[ $label == promoted ]]; then setup+=" RELEASE SAVEPOINT s;"; fi
    setup+=" INSERT INTO decisions VALUES ('$label');"
    if [[ $label == cancel || $label == terminate_* || $label == crash ]]; then setup+=" SELECT pg_sleep(60);"; fi
    PGAPPNAME=holder psql -X -qAt -v ON_ERROR_STOP=1 -v VERBOSITY=verbose <&3 >holder.out 2>holder.err &
    client=$!
    echo "$setup" >&3
    lock="SELECT pid FROM pg_locks JOIN pg_stat_activity USING(pid) WHERE application_name='holder' AND relation='tiny'::regclass AND mode='ExclusiveLock' AND granted"
    state="state='idle in transaction'"
    if [[ $label == cancel || $label == terminate_* || $label == crash ]]; then state="wait_event='PgSleep'"; fi
    wait_for "SELECT count(*) FROM ($lock AND $state) q" 1
    backend=$(sql -c "$lock")
    [[ $backend =~ ^[0-9]+$ ]]
    if [[ $label == commit ]]; then
        for op in 'UPDATE tiny SET v=0' 'TRUNCATE tiny' 'VACUUM tiny' 'VACUUM FULL tiny' 'ALTER TABLE tiny ADD COLUMN extra int' 'SELECT * FROM tiny FOR UPDATE' 'ALTER TABLE tiny ALTER COLUMN v TYPE bigint'; do
            if PGOPTIONS="-c lock_timeout=150ms" sql -v VERBOSITY=verbose -c "$op" >/dev/null 2>failed; then exit 1; fi
            grep -q '55P03:' failed
            echo "blocked $op"
        done
        sql -c CHECKPOINT
        test "$(sql -c "$lock")" = "$backend"
    fi
    # Confirm a real writer is queued behind this exact backend.
    PGAPPNAME=waiting psql -qAtX -v ON_ERROR_STOP=1 -c 'UPDATE tiny SET v=v+1 WHERE i=1' >writer.out 2>writer.err &
    writer=$!
    wait_for "SELECT count(*) FROM pg_stat_activity WHERE application_name='waiting' AND $backend=ANY(pg_blocking_pids(pid))" 1
    decision=0
    case $label in
        commit|retained|promoted) echo 'COMMIT;' >&3; decision=1 ;;
        rollback) echo 'ROLLBACK;' >&3 ;;
        subabort) echo 'ROLLBACK TO s;' >&3 ;;
        cancel) test "$(sql -c "SELECT pg_cancel_backend($backend)")" = t ;;
        terminate_*) test "$(sql -c "SELECT pg_terminate_backend($backend,5000)")" = t ;;
        crash)
            # Only the checked child of this disposable, private postmaster.
            test "$(awk '/^PPid:/{print $2}' "/proc/$backend/status")" = "$(head -1 "$PGDATA/postmaster.pid")"
            test "$(sql -c "$lock")" = "$backend"
            kill -KILL "$backend" ;;
    esac
    if [[ $label == crash ]]; then
        if wait "$writer"; then exit 1; fi
        wait_for "SELECT sum(v) FROM tiny" 35350
        grep -q 'database system was interrupted\|automatic recovery in progress' server.log
        sql -c 'UPDATE tiny SET v=v+1 WHERE i=1'
    else
        wait "$writer"
    fi
    if [[ $label == subabort ]]; then
        wait_for "SELECT count(*) FROM pg_stat_activity WHERE pid=$backend AND state='idle in transaction'" 1
        echo 'COMMIT;' >&3
    fi
    case $label in
        cancel|terminate_*|crash)
            if wait "$client"; then exit 1; fi
            if [[ $label == cancel ]]; then grep -q '57014:' holder.err; fi ;;
        *) echo '\q' >&3; wait "$client" ;;
    esac
    test "$(sql -c "SELECT count(*) FROM decisions WHERE label='$label'")" = "$decision"
    test "$(sql -c 'SELECT sum(v) FROM tiny')" = 35351
    echo "release $label 35351 $decision"
    sql -c 'DROP TABLE tiny'
done
sql -c 'CREATE TABLE tiny AS SELECT i, i*7 AS v FROM generate_series(1,100) i'
sql -c 'VACUUM (FREEZE, ANALYZE) tiny'
original=$(sql -c "SELECT pg_relation_filepath('tiny')")
sql -c 'VACUUM FULL tiny'
rewrite=$(sql -c "SELECT pg_relation_filepath('tiny')")
sql -c 'TRUNCATE tiny'
empty=$(sql -c "SELECT pg_relation_filepath('tiny')")
sql -c 'INSERT INTO tiny VALUES(1,8)'
test "$original" != "$rewrite"
test "$rewrite" != "$empty"
test "$empty" = "$(sql -c "SELECT pg_relation_filepath('tiny')")"
test "$(sql -c 'SELECT pg_relation_size(oid) FROM pg_class WHERE relname='\''tiny'\''')" = 8192
echo 'address rewrite truncate refill'
stop
# Force an autovacuum attempt on a separate, deliberately unfrozen control.
pg_ctl -s -w -l server.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=32MB -c autovacuum=on -c autovacuum_naptime=1s -c log_min_messages=debug3 -c log_autovacuum_min_duration=0 -c io_method=sync" start
trap 'pg_ctl -s -m fast -w stop' EXIT
sql -c 'CREATE TABLE hot(i int) WITH (autovacuum_vacuum_insert_threshold=0,autovacuum_vacuum_insert_scale_factor=0)'
PGAPPNAME=holder psql -X -qAt -v ON_ERROR_STOP=1 <&3 >holder.out 2>holder.err &
client=$!
echo 'BEGIN; LOCK TABLE hot IN EXCLUSIVE MODE; INSERT INTO hot SELECT generate_series(1,100); SELECT pg_stat_force_next_flush();' >&3
echo 'COMMIT; BEGIN; LOCK TABLE hot IN EXCLUSIVE MODE; SELECT pg_stat_force_next_flush();' >&3
wait_for "SELECT count(*) FROM pg_locks JOIN pg_stat_activity USING(pid) WHERE application_name='holder' AND relation='hot'::regclass AND mode='ExclusiveLock' AND granted AND state='idle in transaction'" 1
wait_for "SELECT n_ins_since_vacuum FROM pg_stat_user_tables WHERE relname='hot'" 100
for _ in {1..150}; do
    if grep -i 'skipping vacuum.*hot' server.log >/dev/null; then break; fi
    sleep .1
done
if grep -i 'skipping vacuum.*hot' server.log >/dev/null; then
    echo 'auto blocked'
elif grep -q 'hot: vac: .*ins: 100 (thresh 0,' server.log; then
    echo 'auto considered'
else
    echo 'auto unknown'
fi
test "$(sql -c "SELECT autovacuum_count FROM pg_stat_user_tables WHERE relname='hot'")" = 0
test "$(sql -c 'SELECT count(*) FROM hot')" = 100
echo 'COMMIT;' >&3
echo '\q' >&3
wait "$client"
wait_for "SELECT count(*) FROM pg_stat_user_tables WHERE relname='hot' AND autovacuum_count>0" 1
echo 'auto completed'
stop
test "$(du -sm "$PGDATA"|cut -f1)" -lt 512
