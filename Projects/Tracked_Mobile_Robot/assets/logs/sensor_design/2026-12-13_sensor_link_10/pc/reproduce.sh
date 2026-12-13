#!/usr/bin/env bash
# Use a temporary directory so the original traces remain intact.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
project=$(cd "$here/../../../../.." && pwd)
scratch=$(mktemp -d)
echo "Temporary PC simulation directory $scratch"
export nodejs="${nodejs:-node}"
export PYTHONDONTWRITEBYTECODE=1
cp "$here"/{keys.mjs,loop.py,mock.py,run.sh} "$scratch/"
cd "$scratch"
PYTHONPATH="$project/03_Firmware/tests" python3 mock.py
for scenario in release blur close; do
  bash run.sh "$scenario"
done
