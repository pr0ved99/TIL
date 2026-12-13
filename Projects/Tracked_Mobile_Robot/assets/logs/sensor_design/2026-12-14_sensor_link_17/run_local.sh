#!/bin/bash
# Isolated PC replay. Pass a new output directory and optionally a shorter duration.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
bench="$here/../../../../05_ROS2_Integration/bench/encoder_odom"
out=$(realpath -m "$1")
shift
mkdir "$out"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
: "${ROS_DOMAIN_ID:?Set an unused nonzero ROS_DOMAIN_ID}"
test "$ROS_DOMAIN_ID" -gt 0
test -z "$(ros2 node list --no-daemon)"
cleanup() {
    if [ -n "${recorder:-}" ]; then kill -INT "$recorder" 2>/dev/null || true; fi
    if [ -n "${server:-}" ]; then kill -TERM "$server" 2>/dev/null || true; fi
}
trap cleanup EXIT
python3 "$here/loopback.py" "$out" "$@" > "$out/mock.log" 2>&1 & server=$!
env --default-signal=INT ros2 bag record -s mcap --disable-keyboard-controls -o "$out/bag" --topics /wheel/odom /imu/data /joint_states /tf_static /tf /odom /tmr_motion/estimate >"$out/record.log" 2>&1 & recorder=$!
for i in {1..60}; do
    if [ -s "$out/host" ] && grep -q 'Recording' "$out/record.log"; then break; fi
    sleep .1
done
test -s "$out/host"
kill -0 "$recorder"
view=(rviz:=false)
if [ "${TMR_REPLAY_VIEW:-0}" = 1 ]; then
    # This recording does not include scans. Keep the chassis in the odom frame.
    python3 - "$bench/../rplidar_c1/C1_wifi_ekf.rviz" "$out/REPLAY_17.rviz" <<'PYVIEW'
from pathlib import Path
import sys
import yaml
config = yaml.safe_load(Path(sys.argv[1]).read_text())
vm = config["Visualization Manager"]
vm["Displays"] = [d for d in vm["Displays"] if d["Class"].split("/")[-1] not in ("Marker", "LaserScan")]
vm["Displays"][1]["Name"] = "REPLAY 17 - EKF"
vm["Views"]["Current"]["Scale"] = 450
Path(sys.argv[2]).write_text(yaml.safe_dump(config,sort_keys=False))
PYVIEW
    view=(rviz:=true view:="$out/REPLAY_17.rviz")
fi
# The intentional sensor timeout should end the launch group.
result=0
timeout --signal=INT --kill-after=5 85 ros2 launch "$bench/wifi_motion.launch.py" host_file:="$out/host" status_log:="$out/status.ndjson.gz" "${view[@]}" > "$out/launch.log" 2>&1 || result=$?
printf 'launch result: %s\n' "$result"
tail -12 "$out/launch.log"
kill -INT "$recorder"
wait "$recorder" || true
recorder=
test -e "$out/server.json"
wait "$server"
server=
cat "$out/server.json"
grep -q "not updated within 250 ms" "$out/launch.log"
test -z "$(ros2 node list --no-daemon)"
