# 12/17 · 기존 펌웨어 정적 검사와의 차이

[기존 검사](../../../../03_Firmware/tests/test_firmware_contract.py)를 작업 트리에서 실행했다. 27건 중 22건 통과, 5건 실패다. 새 시험 폴더와 67회차 코드를 제외하고 이 검사가 읽는 파일만 별도 복사해도 실패 이름과 단언 내용이 동일했다. 이 5건은 68회차 PC 통합 검사 집계와 분리한다.

| 실패한 검사 함수의 이름에서 `test_`를 뺀 부분 | 현재 코드와 검사 조건의 차이 |
|---|---|
| `all_bench_hooks_are_present_and_disabled` | 별개 앱인 [esp32_uart_bridge](../../../../03_Firmware/esp32_uart_bridge/main/uart_bridge_main.c)의 `BRIDGE_M2_RUN_TEST_ENABLED`가 1이다. 검사는 0을 요구한다. 이번에 사용한 STM32 모의 시험과 현재 ESP32 Wi-Fi 앱에는 이 앱이 들어가지 않는다. |
| `encoder_initialization_and_vehicle_sign_contract` | 속도만 전달하던 `uart_mvp_set_encoder_cps` 형태를 찾는다. 현재는 `uart_mvp_set_encoder_sample`이 카운트·시각·유효 여부도 함께 전달한다. |
| `estop_disarm_reset_and_polling_contract` | 검사에는 무한 반복문 문자열이 들어 있다. 현재는 처리할 바이트 수를 제한한 반복문에서 비상정지와 명령 만료를 확인한다. |
| `protocol_limits_and_stop_paths` | ARM 처리의 연속 문자열이 일치하지 않는다. 현재는 거리 상태 초기화와 엔코더 회차 설정도 포함한다. |
| `reason_and_command_age_telemetry_contract` | `UART_TX_BUFFER_SIZE`는 512바이트이며 검사는 384바이트를 요구한다. |

검사 조건과 보드 설정은 유지했다. 특히 별도 브리지 앱의 시험 기능이 켜진 사실은 기본 비활성 조건을 충족하지 않는다. 별도 앱을 사용하기 전 설정을 검토해야 한다. 나머지 네 검사는 현재 구현에서 지켜야 할 동작과 비교해 판정식을 따로 검토할 대상이다.

## 재현

프로젝트 디렉터리에서 두 결과의 실패 목록을 대조한다. 두 검사 모두 종료 코드 1을 반환했다.

```bash
T=$(mktemp -d)
F=03_Firmware
M="$F/stm32_uart_mvp/Core"
cp --parents "$F/tests/test_firmware_contract.py" "$F/esp32_uart_bridge/main/uart_bridge_main.c" "$F/stm32_uart_mvp/stm32_uart_mvp.ioc" "$M"/{Inc/*.h,Src/*.c} "$T"
python3 -B "$F/tests/test_firmware_contract.py" > "$T/tree.txt" 2>&1
(cd "$T" && python3 -B "$F/tests/test_firmware_contract.py" > isolated.txt 2>&1)
diff -u <(grep -E '^(FAIL:|AssertionError|FAILED)' "$T/tree.txt") <(grep -E '^(FAIL:|AssertionError|FAILED)' "$T/isolated.txt")
```
