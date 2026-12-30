# Invoked by the same psql session on both sides of the 32-scan block.
set -euo pipefail
read -r uptime _ < /proc/uptime
while read -r name value; do
    case "$name" in
        usage_usec) usage=$value ;;
        nr_throttled) count=$value ;;
        throttled_usec) throttle=$value ;;
    esac
done < /sys/fs/cgroup/cpu.stat
echo "group ${uptime/./} $usage $count $throttle"

task() {
    local role=$1 pid=$2 run wait slices
    local -a fields
    read -ra fields < "/proc/$pid/stat"
    test "${fields[1]}" = '(postgres)'
    read -r run wait slices < "/proc/$pid/schedstat"
    local record="$role $pid ${fields[3]} ${fields[21]} $run $wait $slices"
    if [[ "${SCAN_MODES:-}" = 1 ]]; then
        # utime and stime, excluding waited-for children.
        record+=" ${fields[13]} ${fields[14]}"
    fi
    echo "$record"
}

task backend "$SCAN_PID"
for dir in /proc/[0-9]*; do
    if [[ -r "$dir/comm" && $(<"$dir/comm") = postgres ]]; then
        IFS= read -r -d '' name < "$dir/cmdline" || true
        if [[ "$name" = "postgres: io worker "* ]]; then
            task worker "${dir##*/}"
        fi
    fi
done
echo complete
if test "$#" -eq 1; then
    read -r close _ < /proc/uptime
    echo "boundary $1 $SCAN_HZ ${close/./}"
fi
