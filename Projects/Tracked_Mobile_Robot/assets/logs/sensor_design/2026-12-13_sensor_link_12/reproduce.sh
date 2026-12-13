#!/usr/bin/env bash
# PC only. Native test doubles and pipes, no radio, GPIO, or board toolchain.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
project=$(cd "$here/../../../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export PYTHONDONTWRITEBYTECODE=1
python3 "$here/timing.py" > "$tmp/timing.json"
cmp "$here/timing.json" "$tmp/timing.json"
PYTHONPATH="$project/03_Firmware/tests" python3 - "$tmp" "$here" <<'PY'
import hashlib,json,re,sys
from pathlib import Path
from test_wasd_sensor_link import build, ESP
assert __debug__
tmp, here = map(Path, sys.argv[1:])
source = (ESP / 'wifi_link_main.c').read_text()
page = re.search(r'static const char PAGE\[\] =([\s\S]*?);\r?\n\r?\nstatic ', source)[1]
html = ''.join(json.loads(m[0]) for m in re.finditer(r'"(?:[^"\\]|\\.)*"', page))
ref = json.loads((here.parent / '2026-12-13_sensor_link_10' / 'locked.json').read_text())
assert hashlib.sha256(html.encode()).hexdigest() == ref['page_sha256']
build(tmp, 0)
PY
"${nodejs:-node}" "$here/delay_matrix.js" "$project/03_Firmware/esp32_wifi_link/main/wifi_link_main.c" "$tmp/drive" > "$tmp/matrix.json"
cmp "$here/matrix.json" "$tmp/matrix.json"
"${nodejs:-node}" "$here/keyboard_case.js" > "$tmp/keyboard_case.json"
cmp "$here/keyboard_case.json" "$tmp/keyboard_case.json"
echo 'PASS · 3 measured windows, 172 PC cases and 2 keyboard patterns'
