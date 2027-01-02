# Disposable synthetic stock control. The caller supplies the window_lock.sh prelude.
start
sql <<'SQL'
CREATE ROLE verifier LOGIN;
CREATE TABLE tiny AS SELECT i, i*7 AS v FROM generate_series(1,100) i;
VACUUM (FREEZE, ANALYZE) tiny;
CHECKPOINT;
CREATE SEQUENCE publication NO CYCLE CACHE 1;
CREATE TABLE pending (
    epoch bigint PRIMARY KEY, boot timestamptz NOT NULL, owner_pid int NOT NULL,
    tx xid8 NOT NULL, rel oid NOT NULL, locator oid NOT NULL
);
CREATE TABLE admitted (LIKE pending INCLUDING ALL);
-- A transaction may end without a reply, including rollback of finish()
-- to a savepoint. Never keep a request alive beyond its transaction.
CREATE FUNCTION discard_request() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, pg_temp AS $$
BEGIN
    DELETE FROM public.pending WHERE epoch = NEW.epoch;
    RETURN NULL;
END $$;
REVOKE ALL ON FUNCTION discard_request() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER discard_request AFTER INSERT ON pending
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION discard_request();
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO verifier;

-- The fixture owner controls the only two entry points. No caller-supplied SQL.
CREATE FUNCTION issue() RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    id bigint;
BEGIN
    IF session_user <> 'verifier' THEN RETURN NULL; END IF;
    LOCK TABLE public.tiny IN ACCESS EXCLUSIVE MODE;
    IF NOT EXISTS (SELECT FROM pg_class WHERE oid = 'public.tiny'::regclass
                   AND relkind = 'r' AND relpersistence = 'p'
                   AND relpages = 1 AND relallfrozen = 1 AND pg_relation_size(oid) = 8192) THEN
        RAISE EXCEPTION 'ineligible fixture';
    END IF;
    INSERT INTO public.pending
        VALUES(nextval('public.publication'), pg_postmaster_start_time(), pg_backend_pid(),
               pg_current_xact_id(), 'public.tiny'::regclass, pg_relation_filenode('public.tiny'))
        RETURNING epoch INTO id;
    RETURN id;
END $$;

CREATE FUNCTION finish(id bigint, verified int, completed int, clean boolean)
RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, pg_temp AS $$
DECLARE
    p public.pending%ROWTYPE;
BEGIN
    IF session_user <> 'verifier' THEN RETURN false; END IF;
    SELECT * INTO p FROM public.pending WHERE epoch = id
        AND tx = pg_current_xact_id() AND owner_pid = pg_backend_pid()
        AND boot = pg_postmaster_start_time();
    IF NOT FOUND OR NOT EXISTS (SELECT FROM pg_locks WHERE pid = pg_backend_pid()
        AND locktype = 'relation' AND relation = p.rel AND mode = 'AccessExclusiveLock'
        AND database = (SELECT oid FROM pg_database WHERE datname=current_database())
        AND granted) THEN RETURN false; END IF;
    -- The sequence is not rolled back with a savepoint. Only a current
    -- owner holding the exclusive source lock may consume the publication.
    IF (SELECT last_value FROM public.publication) <> p.epoch THEN RETURN false; END IF;
    PERFORM nextval('public.publication');
    DELETE FROM public.pending WHERE epoch = p.epoch;
    IF verified IS DISTINCT FROM 1 OR completed IS DISTINCT FROM 1 OR clean IS NOT TRUE
       OR p.rel IS DISTINCT FROM 'public.tiny'::regclass
       OR p.locator IS DISTINCT FROM pg_relation_filenode(p.rel)
       OR pg_relation_size(p.rel) IS DISTINCT FROM 8192::bigint THEN
        RETURN false;
    END IF;
    INSERT INTO public.admitted SELECT p.*;
    RETURN true;
END $$;
REVOKE ALL ON FUNCTION issue(), finish(bigint,int,int,boolean) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION issue(), finish(bigint,int,int,boolean) TO verifier;
SQL
peer() { sql -U verifier -d postgres "$@"; }
file=$(sql -c "SELECT pg_relation_filepath('tiny')")
stop
baseline=$(closed)
start
for op in 'UPDATE tiny SET v=0' 'SELECT * FROM tiny FOR UPDATE' 'SELECT * FROM tiny' \
          'TRUNCATE pending' 'DELETE FROM admitted' "SELECT nextval('publication')"; do
    if peer -v VERBOSITY=verbose -c "$op" >/dev/null 2>denied; then exit 1; fi
    grep -q '42501:' denied
done
echo 'role denied 6'

# A successful call is provisional until the outer COMMIT.
peer <<'SQL'
BEGIN;
SELECT issue() AS id \gset
SAVEPOINT sub;
SELECT 'commit '||finish(:id,1,1,true)::int;
RELEASE SAVEPOINT sub;
SELECT 'duplicate '||finish(:id,1,1,true)::int;
COMMIT;
BEGIN;
SELECT issue() AS id \gset
SELECT 'aborted '||finish(:id,1,1,true)::int;
ROLLBACK;
BEGIN;
SELECT issue() AS id \gset
SAVEPOINT sub;
SELECT 'rolled_seal '||finish(:id,1,1,true)::int;
ROLLBACK TO sub;
SELECT 'replayed_seal '||finish(:id,1,1,true)::int;
COMMIT;
BEGIN;
SAVEPOINT sub;
SELECT issue() AS id \gset
ROLLBACK TO sub;
SELECT 'lost_lock '||finish(:id,1,1,true)::int;
COMMIT;
BEGIN;
SELECT issue() AS old \gset
SELECT issue() AS id \gset
SELECT 'superseded '||finish(:old,1,1,true)::int;
SELECT 'current '||finish(:id,1,1,true)::int;
COMMIT;
BEGIN;
SELECT issue() AS old \gset
COMMIT;
BEGIN;
SELECT issue() AS id \gset
SELECT 'other_tx '||finish(:old,1,1,true)::int;
ROLLBACK;
BEGIN;
SET CONSTRAINTS ALL IMMEDIATE;
SELECT issue() AS id \gset
SELECT 'early_cleanup '||finish(:id,1,1,true)::int;
ROLLBACK;
SQL
for args in '0,1,true' '1,0,true' '1,2,true' '1,1,false' 'NULL,1,true' '1,1,NULL'; do
    test "$(peer <<SQL
BEGIN;
SELECT issue() AS id \gset
SELECT finish(:id,$args);
SELECT finish(:id,1,1,true);
COMMIT;
SQL
)" = $'f\nf'
done
echo 'invalid consumed 6'
test "$(sql -c 'SELECT count(*) FROM admitted')" = 2

for label in cancel crash; do
    PGAPPNAME=seal psql -U verifier -d postgres -XAtq -v ON_ERROR_STOP=1 -c \
        'BEGIN; SELECT finish(issue(),1,1,true); SELECT pg_sleep(60); COMMIT' >holder.out 2>holder.err &
    client=$!
    holder="SELECT pid FROM pg_locks JOIN pg_stat_activity USING(pid)
        WHERE application_name='seal' AND usename='verifier' AND wait_event='PgSleep'
        AND relation='tiny'::regclass AND mode='AccessExclusiveLock' AND granted"
    for _ in {1..150}; do
        backend=$(sql -c "$holder")
        test -z "$backend" || break
        sleep .02
    done
    [[ "$backend" =~ ^[0-9]+$ ]]
    test "$(sql -c 'SELECT count(*) FROM admitted')" = 2
    for op in 'SELECT sum(v) FROM tiny' 'UPDATE tiny SET v=0' 'VACUUM tiny'; do
        if PGOPTIONS="-c lock_timeout=150ms" sql -v VERBOSITY=verbose -c "$op" > /dev/null 2>failed; then exit 1; fi
        grep -q '55P03:' failed
    done
    old=$(sql -c 'SELECT last_value-1 FROM publication')
    if test "$label" = cancel; then
        test "$(sql -c "SELECT pg_cancel_backend($backend)")" = t
    else
        test "$(awk '/^PPid:/{print $2}' "/proc/$backend/status")" = "$(head -1 "$PGDATA/postmaster.pid")"
        test "$(sql -c "$holder")" = "$backend"
        kill -KILL "$backend"
    fi
    if wait "$client"; then exit 1; fi
    for _ in {1..150}; do
        if sql -c 'SELECT 1' > /dev/null 2>&1; then break; fi
        sleep .02
    done
    test "$(sql -c 'SELECT count(*) FROM admitted')" = 2
    test "$(peer -c "SELECT finish($old,1,1,true)")" = f
    echo "$label blocked 3 retained 2"
done
grep -q 'automatic recovery in progress' server.log
sql -c CHECKPOINT
stop
test "$(closed)" = "$baseline"
echo 'frozen snapshots equal'
start
# Repeat the recorded mutation with the privileged login, including
# SET ROLE. This must not mint a token or admit a provisional result.
sql <<'SQL'
BEGIN;
LOCK TABLE tiny IN ACCESS EXCLUSIVE MODE;
SELECT 'owner_issue '||(issue() IS NOT NULL)::int;
SET LOCAL ROLE verifier;
SELECT 'switched_issue '||(issue() IS NOT NULL)::int;
RESET ROLE;
SAVEPOINT changed;
SELECT v FROM tiny WHERE i=1 FOR UPDATE;
ROLLBACK TO changed;
SELECT 'owner_hint '||finish(1,1,1,true)::int;
ROLLBACK;
SQL
sql -c CHECKPOINT
stop
if test "$(closed)" = "$baseline"; then echo 'owner equal'; else echo 'owner changed'; fi
start
test "$(sql -c 'SELECT count(*) FROM pending')" = 0
echo 'pending 0'
test "$(sql -c 'SELECT count(*) FROM admitted')" = 2
test "$(sql -c 'SELECT sum(v) FROM tiny')" = 35350
echo 'final 2 35350'
stop
test "$(du -sm "$PGDATA"|cut -f1)" -lt 512
