# Included only in the isolated forwarding study. Never pass a database socket to the relay.
start_relay() {
    relay_ready="$label.ready"
    relay_done="$label.done"
    test ! -e "$relay_ready" && test ! -e "$relay_done" || exit 1
    ./relay "${relay_mode:-normal}" "$relay_ready" "$relay_done" > "results/$label.relay" &
    relay_pid=$!
    for ((attempt=0;attempt<500;attempt++)); do
        if test -f "$relay_ready"; then return; fi
        sleep 0.01
    done
    exit 1
}

stop_relay() {
    if test "${relay_expected:-0}" = 0; then : > "$relay_done"; fi
    local status=0
    wait "$relay_pid" || status=$?
    echo "$status" > "results/$label.exit"
    relay_pid=""
    test "$status" = "${relay_expected:-0}"
}

relay_controls() {
    local relay_mode relay_expected
    for relay_mode in refuse exit corrupt delay; do
        case "$relay_mode" in
            refuse) relay_expected=10 ;;
            exit) relay_expected=11 ;;
            corrupt) relay_expected=12 ;;
            delay) relay_expected=0 ;;
        esac
        start "$relay_mode" observed 16
        step first
        sql -c "$scan" > "results/$label.sql"
        if test "$relay_expected" != 0; then
            stop_relay
        fi
        step retry
        sql -c "$scan" >> "results/$label.sql"
        stop
    done
}
