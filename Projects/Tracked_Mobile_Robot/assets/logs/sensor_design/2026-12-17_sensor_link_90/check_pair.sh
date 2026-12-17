#!/bin/bash
set -eu
cd "$(dirname "$0")"
core=../../../../03_Firmware/stm32_uart_mvp/Core
tempdir=$(mktemp -d)
trap 'rm -rf -- "$tempdir"' EXIT
/usr/bin/cc -std=c11 -Wall -Wextra -Werror -O1 -fsanitize=undefined -fno-sanitize-recover=undefined \
    -I"$core/Inc" pair_host.c "$core/Src/duty_trial.c" -o "$tempdir/check_pair"
"$tempdir/check_pair" > "$tempdir/results.csv"
cp "$tempdir/results.csv" pair_host.csv
