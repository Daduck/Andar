set -euo pipefail
export PGDATA=/var/lib/postgresql/pressure PGHOST=/tmp LC_ALL=C
cd /tmp
cg=/sys/fs/cgroup
test "$(pgbench --version | cut -d' ' -f3)" = 19.0
test "$(postgres --version | cut -d' ' -f3)" = 19.0
test "$(cat $cg/memory.max)" = "$((CAP*1048576))"
test "$(cat $cg/memory.swap.max)" = 0
test "$(cat $cg/cpu.max)" = '400000 100000'
test "$(id -u)" != 0
initdb --locale=C -E UTF8 --auth-local=trust --auth-host=reject >/dev/null
pg_ctl -s -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=${BUFFERS}MB -c max_parallel_workers_per_gather=$PARALLEL -c track_io_timing=on -c effective_io_concurrency=$CONCURRENCY -c autovacuum=off -c statement_timeout=30000" -w start
trap 'pg_ctl -m fast -s -w stop' EXIT
sql() { psql -X -v ON_ERROR_STOP=1 -Atq "$@"; }
sql <<'SQL'
CREATE TABLE active (id integer PRIMARY KEY, value integer NOT NULL);
INSERT INTO active SELECT i,i*7 FROM generate_series(1,100000) i;
VACUUM (FREEZE, ANALYZE) active;
CREATE UNLOGGED TABLE history(tick int, value int, padding text);
SQL
sql -c "INSERT INTO history SELECT i,i%100,repeat('s',1024) FROM generate_series(1,$ROWS) i"
sql -c 'VACUUM (FREEZE, ANALYZE) history'
sql -c 'CHECKPOINT'
point="SELECT value FROM active WHERE id = 42"
scan="SELECT count(*),sum(value),sum(tick) FROM history"
sql -c "SELECT json_build_object('kind','setup','version',version(),'settings',(SELECT json_object_agg(name,setting) FROM pg_settings WHERE name IN ('server_version_num','block_size','shared_buffers','work_mem','io_method','io_workers','io_combine_limit','effective_io_concurrency','max_parallel_workers_per_gather','max_parallel_workers','track_io_timing','autovacuum','listen_addresses','temp_buffers','jit','max_connections','huge_pages','synchronous_commit','fsync')), 'active',pg_total_relation_size('active'),'history',pg_relation_size('history'),'check',(SELECT json_build_array(count(*),sum(value),bool_and(value=id*7),($point)) FROM active))"
for table in active history; do
    query=$point
    if [[ $table == history ]]; then query=$scan; fi
    sql -c "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) $query" > "$table.plan"
    printf 'plan %s ' "$table"; tr -d '\n' < "$table.plan"; echo
done
# Read costs at phase boundaries, never infer device reads from shared reads.
cat > counters.sql <<'SQL'
SELECT json_build_object(
 'history_hits',h.heap_blks_hit,'history_reads',h.heap_blks_read,
 'hot_hits',a.heap_blks_hit+a.idx_blks_hit,'hot_reads',a.heap_blks_read+a.idx_blks_read,
 'reads',io.reads,'read_bytes',io.bytes,'hits',io.hits,'bulk_reads',io.bulk,
 'bulk_reuses',io.reuses,'read_ms',io.read_ms,
 'temp_bytes',d.temp_bytes,'temp_files',d.temp_files,'sessions',s.sessions,
 'running',s.running,'waiting',s.waiting,'wait_io',s.wait_io,'parallel',s.parallel)
FROM pg_statio_user_tables a, pg_statio_user_tables h, pg_stat_database d,
 (SELECT sum(reads) reads,sum(read_bytes) bytes,sum(hits) hits,
         sum(reads) FILTER(WHERE context='bulkread') bulk,
         sum(reuses) FILTER(WHERE context='bulkread') reuses,sum(read_time) read_ms
  FROM pg_stat_io WHERE object='relation') io,
 (SELECT count(*) sessions,count(*) FILTER(WHERE state='active') running,
    count(*) FILTER(WHERE state='active' AND wait_event IS NOT NULL) waiting,
    count(*) FILTER(WHERE wait_event_type='IO') wait_io,
    count(*) FILTER(WHERE backend_type='parallel worker') parallel
  FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid()) s
WHERE a.relname='active' AND h.relname='history' AND d.datname=current_database();
SQL
sample() {
    local at=$EPOCHREALTIME
    printf 'sample %s %s ' "$1" "$at"
    sql -f counters.sql
    printf 'kernel %s ' "$at"
    awk '
      FILENAME~/memory.current$/ {printval["current"]=$1}
      FILENAME~/memory.swap.current$/ {printval["swap"]=$1}
      FILENAME~/memory.pressure$/ && $1=="some" {split($5,a,"="); printval["stall_us"]=a[2]}
      FILENAME~/io.stat$/ {for(i=2;i<=NF;i++){split($i,a,"="); if(a[1]=="rbytes"||a[1]=="wbytes")printval[a[1]]+=a[2]}}
      $1~/^(file|anon|workingset_refault_file|pgmajfault|usage_usec|throttled_usec|nr_throttled|oom|oom_kill|high|max)$/ {printval[$1]=$2}
      END {for(k in printval)printf "%s=%.0f ",k,printval[k]; print ""}' "$cg"/memory.{current,stat,events,pressure,swap.current} "$cg"/{io.stat,cpu.stat}
}
report() {
    local begin=$EPOCHREALTIME answer
    answer=$(sql -c "$scan")
    printf 'scan %s %s %s %s\n' "$1" "$begin" "$EPOCHREALTIME" "$answer"
}
report warm
sample probe
report verify
sample warm
bench() { pgbench -n --random-seed="$SEED" -M prepared -c "$CLIENTS" -R "$RATE" -f lookup.sql "$@"; }
if [[ $MODE != scan ]]; then bench -T 2 >warm.log; fi
sample start
origin=$EPOCHREALTIME
printf 'origin %s\n' "$origin"
until_at() {
    local us=$((10#${origin/./} + $1*1000000 - 10#${EPOCHREALTIME/./}))
    if (( us>0 )); then sleep "$(printf '%d.%06d' "$((us/1000000))" "$((us%1000000))")"; fi
}
if [[ $MODE != scan ]]; then
    bench -T "$((PRE+SPAN+POST))" -l --log-prefix=lookup >bench.log &
    pg=$!
fi
if [[ $OBSERVE == 1 ]]; then
    (
        for ((second=1;second<PRE+SPAN+POST;second++)); do
            until_at "$second"
            sample tick
        done
    ) >ticks &
    telemetry=$!
fi
if [[ $MODE == fixed || $MODE == scan ]]; then
    for ((second=PRE; second<PRE+SPAN; second+=STEP)); do
        until_at "$second"
        report timed
    done
elif [[ $MODE == continuous ]]; then
    until_at "$PRE"
    while (( 10#${EPOCHREALTIME/./}<10#${origin/./}+(PRE+SPAN)*1000000 )); do report timed; done
fi
if [[ $MODE != scan ]]; then wait "$pg"; else until_at "$((PRE+SPAN+POST))"; fi
if [[ $OBSERVE == 1 ]]; then wait "$telemetry"; cat ticks; fi
sample end
if [[ $MODE != scan ]]; then
    grep '^number of transactions actually processed:' bench.log
    grep '^number of failed transactions:' bench.log
    echo transactions
    cat lookup.[0-9]*
fi
echo done
