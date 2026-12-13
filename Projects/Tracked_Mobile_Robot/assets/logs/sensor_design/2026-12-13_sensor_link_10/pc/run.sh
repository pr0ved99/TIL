set -eu
cd "$(dirname "$0")"
[ -x ./drive ] && [ -f ./page.html ] || { echo 'Run bash pc/reproduce.sh in the test directory.' >&2; exit 1; }
for round in "$@"; do
  case "$round" in release|blur|close) ;; *) exit 1 ;; esac
  [ ! -e "$round.trace" ] || { echo 'Existing trace. Use a fresh temporary directory.' >&2; exit 1; }
  rm -f ./url
  PYTHONPATH=deps python3 loop.py > "$round.trace" 2>"$round.log" &
  pid=$!
  for trial in $(seq 1 80); do if [ -s url ];then break;fi;sleep .05;done
  timeout 15 "$nodejs" keys.mjs "$round" > "$round.browser" 2>"$round.errors" || {
    sed -n '1,16p' "$round.errors" |cut -c1-250; tail -8 "$round.log" |cut -c1-160; tail -6 "$round.trace" |cut -c1-144
    wait "$pid" || true; exit 1; }
  wait "$pid"
  cat "$round.browser"
  tail -6 "$round.trace" |cut -c1-149
done
