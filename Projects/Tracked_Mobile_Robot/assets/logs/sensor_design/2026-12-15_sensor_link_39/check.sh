#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
stm=../../../../03_Firmware/stm32_uart_mvp/Core
esp=../../../../03_Firmware/esp32_wifi_link/main
tmp=$(mktemp -d)
trap 'rm -f -- "$tmp/check"; rmdir -- "$tmp"' EXIT
gcc -std=c11 -Wall -Wextra -Werror -I"$stm/Inc" -I"$esp" check.c \
    "$stm/Src/drive_command_mapper.c" "$esp/wifi_control_contract.c" \
    "$esp/wifi_control_owner.c" -o "$tmp/check"
"$tmp/check"
