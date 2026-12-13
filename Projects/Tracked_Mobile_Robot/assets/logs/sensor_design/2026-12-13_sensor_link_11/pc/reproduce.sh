#!/usr/bin/env bash
# Use a temporary directory so the original traces remain intact.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
project=$(cd "$here/../../../../.." && pwd)
scratch=$(mktemp -d)
echo "Temporary PC simulation directory $scratch"
export nodejs="${nodejs:-node}"
export PYTHONDONTWRITEBYTECODE=1
cp "$here"/{keys.mjs,run.sh,stop_after_disarm.py} "$scratch/"
cp "$here"/../../2026-12-13_sensor_link_10/pc/{loop.py,mock.py} "$scratch/"
cd "$scratch"
PYTHONPATH="$project/03_Firmware/tests" python3 mock.py
for scenario in onlyD both; do
  bash run.sh "$scenario"
done
python3 stop_after_disarm.py .
