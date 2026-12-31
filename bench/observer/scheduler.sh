# Invoked by the same psql session on both sides of the 32-scan block.
set -euo pipefail
server=${SCAN_SERVER:-postgres}
[[ "$server" = postgres || "$server" = diagnostic || "$server" = observed ]]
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
    test "${fields[1]}" = "($server)"
    if [[ "$server" = diagnostic || "$server" = observed ]]; then
        test "/proc/$pid/exe" -ef "$PWD/local/bin/$server"
    fi
    if [[ "${confirm:-}" = 1 ]]; then
        local suffix=""
        if [[ -n "${SCAN_PLACEMENT:-}" ]]; then
            local field allowed
            while read -r field value; do
                if [[ "$field" = Cpus_allowed_list: ]]; then allowed=$value; fi
            done < "/proc/$pid/status"
            suffix=" $allowed"
        fi
        echo "verify $role $pid ${fields[3]} ${fields[21]}$suffix"
        return
    fi
    read -r run wait slices < "/proc/$pid/schedstat"
    local record="$role $pid ${fields[3]} ${fields[21]} $run $wait $slices"
    if [[ "${SCAN_MODES:-}" = 1 ]]; then
        # utime and stime, excluding waited-for children.
        record+=" ${fields[13]} ${fields[14]}"
    fi
    if [[ "${SCAN_READS:-}" = 1 ]]; then
        local key value calls bytes voluntary involuntary
        while read -r key value; do
            case "$key" in
                syscr:) calls=$value ;;
                rchar:) bytes=$value ;;
            esac
        done < "/proc/$pid/io"
        while read -r key value; do
            case "$key" in
                voluntary_ctxt_switches:) voluntary=$value ;;
                nonvoluntary_ctxt_switches:) involuntary=$value ;;
            esac
        done < "/proc/$pid/status"
        record+=" $calls $bytes $voluntary $involuntary"
    fi
    echo "$record"
}

enumerate_tasks() {
    task backend "$SCAN_PID"
    for dir in /proc/[0-9]*; do
        if [[ -r "$dir/comm" && $(<"$dir/comm") = "$server" ]]; then
            IFS= read -r -d '' name < "$dir/cmdline" || true
            if [[ "$name" = "postgres: io worker "* ]]; then
                task worker "${dir##*/}"
            fi
        fi
    done
}

enumerate_tasks
echo complete
if test "$#" -eq 1; then
    if [[ "${SCAN_FENCE:-}" = 1 ]]; then
        confirm=1 enumerate_tasks
        read -r close _ < /proc/uptime
        sleep 0.012
        read -r released _ < /proc/uptime
        test "${released/./}" -gt "${close/./}"
        echo "boundary $1 $SCAN_HZ ${close/./} ${released/./}"
        exit
    fi
    read -r close _ < /proc/uptime
    echo "boundary $1 $SCAN_HZ ${close/./}"
fi
