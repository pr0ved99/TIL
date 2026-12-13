#!/usr/bin/env bash
# Fresh, PC-only ROS domain. Play marker and scan only. No control path.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
mock="$here/../../2026-12-14_sensor_link_17/loopback.py"
export TMR_LOCAL_BENCH="$(realpath "$here/../../../../../05_ROS2_Integration/bench/encoder_odom")"
export ROS_AUTOMATIC_DISCOVERY_RANGE="${ROS_AUTOMATIC_DISCOVERY_RANGE:-LOCALHOST}"
python3 "$TMR_LOCAL_BENCH/local_dds.py" --check
nodes=$(ros2 node list --no-daemon)
test -z "$nodes"
follow=false
case "${3:-}" in
    split) follow=true ;;
    "") ;;
    *) echo "Expected split or no third argument" >&2; exit 2 ;;
esac
out=$(realpath -m "$1")
mkdir "$out"
export TMR_LOCAL_TIMES="$out/times.csv"
python3 - "$here" "$out" <<'PY'
import os
from pathlib import Path
import sys
here, out = map(Path,sys.argv[1:])
bench = Path(os.environ["TMR_LOCAL_BENCH"])
s = (bench/"wifi_motion.launch.py").read_text()
s = s.replace("bench = Path(__file__).resolve().parent", f"bench = Path({str(bench)!r})")
s = s.replace('str(bench / "wifi_motion.py")', repr(str(here/"publish_probe.py")))
assert s.count("publish_probe.py") == 2
(out/"local.launch.py").write_text(s)
PY
cleanup() {
    if [ -n "${capture:-}" ]; then
        kill -INT "$capture" 2>/dev/null || true
        wait "$capture" || true
    fi
    for id in ${player:-} ${launch:-} ${recorder:-} ${server:-}; do
        kill -INT "$id" 2>/dev/null || true
    done
    wait || true
}
trap cleanup EXIT
env --default-signal=INT python3 "$mock" "$out" --seconds 25 > "$out/server.log" 2>&1 & server=$!
env --default-signal=INT ros2 bag record -s mcap --disable-keyboard-controls -o "$out/bag" --topics /wheel/odom /imu/data /joint_states /tf_static /tf /odom /tmr_motion/estimate /c1_live/scan /c1_live/front_range > "$out/record.log" 2>&1 & recorder=$!
for i in {1..100}; do
    if test -s "$out/host" && grep -q 'Recording' "$out/record.log"; then break; fi
    sleep .1
done
grep -Eq '^127\.0\.0\.1:[0-9]+$' "$out/host"
probe=()
if [ "${TMR_TRACE:-0}" = 1 ]; then
    probe=(strace -ff -ttt -T -s 0 -o "$out/calls" -e trace=futex,sendto,sendmsg,recvfrom,recvmsg,ioctl,flock,clock_nanosleep,fcntl,poll,ppoll)
fi
env --default-signal=INT "${probe[@]}" ros2 launch "$out/local.launch.py" host_file:="$out/host" status_log:="$out/status.ndjson.gz" rviz:=false follow_log:="$follow" > "$out/launch.log" 2>&1 & launch=$!
if [ "$follow" = true ]; then
    for i in {1..150}; do
        grep -q 'Waiting for new raw capture' "$out/launch.log" && break
        kill -0 "$launch"
        sleep .1
    done
    grep -q 'Waiting for new raw capture' "$out/launch.log"
    env --default-signal=INT python3 "$TMR_LOCAL_BENCH/wifi_motion.py" --capture-only \
        --host-file "$out/host" --log "$out/status.ndjson.gz" >"$out/capture.log" 2>&1 & capture=$!
fi
for i in {1..150}; do
    if test -s "$out/status.ndjson.gz"; then break; fi
    kill -0 "$launch"
    sleep .1
done
test -s "$out/status.ndjson.gz"
date +'%s.%N start' >"$out/events"
env --default-signal=INT ros2 bag play "$here/../run04/bag" --disable-keyboard-controls --topics /c1_live/scan /c1_live/front_range > "$out/play.log" 2>&1 & player=$!
if [ "${2:-}" = observe ]; then
    sleep 7.5
    for i in 1 2 3; do
        kill -0 "$launch" 2>/dev/null || break
        date +'%s.%N observe' >>"$out/events"
        timeout 4 ros2 topic echo /c1_live/front_range visualization_msgs/msg/Marker --field text --no-daemon >>"$out/echo.log" 2>&1 || true
        date +'%s.%N end' >>"$out/events"
        sleep .6
    done
elif [ "${2:-}" = churn ]; then
    # Add temporary read-only nodes while leaving the input stream untouched.
    for i in {1..18}; do
        kill -0 "$launch" 2>/dev/null || break
        date +'%s.%N observe' >>"$out/events"
        (
            python3 "$here/observer.py" "$i" >"$out/observer-$i.log" 2>&1
            date +'%s.%N end' >>"$out/events"
        ) &
        sleep 1.06
    done
fi
wait "$launch" || true
launch=
if [ "$follow" = true ]; then
    kill -INT "$capture"
    wait "$capture" || true
    capture=
    wait "$server"
    server=
fi
grep 'Motion receiver stopped' "$out/launch.log"
sort -t, -nrk3 "$out/times.csv" | sed -n '1,4p'
