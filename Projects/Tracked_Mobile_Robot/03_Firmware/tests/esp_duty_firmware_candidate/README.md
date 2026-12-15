# SENSOR-LINK-48 · ESP32 첫 듀티 계산 화면 적용

[교체할 코드 전체](wifi_link_main.c.txt) · [대상 파일](../../esp32_wifi_link/main/wifi_link_main.c) · [PC 검사 결과](../../../assets/logs/sensor_design/2026-12-15_sensor_link_48/README.md)

**저장본 대조 완료**　[PC 재검사 기록](../../../assets/logs/sensor_design/2026-12-15_sensor_link_48/saved.txt) · [사용자 ESP-IDF 빌드와 BIN 검사](../../../assets/logs/sensor_design/2026-12-15_sensor_link_48/build.txt)까지 확인했다. 아래는 최초 적용 절차다.

## 최초 저장할 부분

1. 대상은 `03_Firmware/esp32_wifi_link/main/wifi_link_main.c` 한 파일이다. 교체 전 기준은 3,634줄이다. 따로 편집한 내용이 있으면 덮어쓰기 전에 대조한다.
2. [wifi_link_main.c.txt](wifi_link_main.c.txt)의 첫 줄 `#include <stdlib.h>`부터 마지막 `app_main()`을 닫는 `}`까지 전부 복사한다.
3. 대상 파일 전체를 선택해 붙여 넣고 저장한다. 적용 후 4,581줄이고 51행은 아래와 같다.

```c
#define TMR_ESP_DUTY_PREVIEW_ENABLED 1U
```

여기서 저장본을 대조한다. 지금은 빌드·플래시·전원 연결을 진행하지 않는다. Wi-Fi 설정, CMake, STM32 파일은 그대로 둔다. `.inc`, `.js`, `.txt` 파일을 ESP32 프로젝트로 복사할 필요가 없다.

## 왜 한 파일에 모았나

기존 조종 화면과 시험 화면은 모두 같은 `/`와 `/ws`, STM32로 향하는 UART1을 쓴다. 화면만 바꾸면 예전에 열어 둔 탭도 일반 명령을 보낼 수 있다. 컴파일 설정 하나로 화면·명령 접수·UART 처리 세 곳을 함께 고른다. 시험 중에는 기존 탭의 일반 ARM·CMD·PING을 거부하고, 정지 요청은 따로 처리한다.

| 입력안에서 볼 곳 | 하는 일 |
| --- | --- |
| 51행, 262행 | `1U`는 첫 값 계산 화면, `0U`는 기존 조종 경로를 선택한다. 이 설정을 운전 중에 바꿀 수는 없다. |
| `connectPreview()`, `ws_receive()` | 연결 시 `HELLO`만 보낸다. 준비 버튼과 방향 키 입력이 있어야 `SELECT`를 보낸다. |
| `pv_admit_locked()`, `preview_step()` | 연결·회차·일회용 번호를 확인한다. UART 태스크가 새 정지 표본과 허가를 다시 확인한다. |
| `dp_step()`, `dp_reply()`, `dp_tel()` | STM32에 시험 선택, ARM, 속도 0, 시작과 유지 요청을 보낸다. 첫 값이 일치하면 해제를 요청한다. |
| `pv_snapshot()` | 해제 승인과 그 이후 정지 표본까지 받은 회차만 성공으로 표시한다. |

**표시값과 실제 출력**　예를 들어 1~100‰를 1‰씩 감소시키는 후진 계획의 첫 값은 −100‰다. 이 단계에서 STM32 시험 펌웨어는 첫 값만 계산한다. 실제 PWM 목표는 좌우 0이고 시험은 ESP32 기동당 한 회차다. 1초마다 변경하거나 매번 정지하고 재출발하는 구동은 아직 구현·검증 대상이다. 상한은 150‰다.

**중단 조건**　키를 놓거나 창이 가려지면 해제를 요청한다. 연결이 끊기거나 유지 허가가 만료되면 이어서 시작하지 않는다. 해제 승인이나 새 정지 표본이 없으면 성공값을 표시하지 않는다. 브라우저 연결이 끊기면 그 창은 실제 정지 여부를 확인할 수 없다.

## PC 검사 재현

이 폴더에서 GCC, Chrome 또는 Chromium, Python과 `websockets.sync`를 사용한다. 아래 명령은 검사 담당자가 실행한다. ESP-IDF 도구 경로의 Python은 PC용 모듈을 사용하기 위해 선택했다.

```bash
# 원본을 저장하기 전
~/.espressif/tools/python/v6.0.2/venv/bin/python -B check.py
# 사용자가 입력안을 저장한 뒤
~/.espressif/tools/python/v6.0.2/venv/bin/python -B check.py --saved
```

`compose.py`는 원본 해시가 맞을 때만 이 폴더의 입력안을 생성한다. `check.py --saved`는 펌웨어 저장본과 검토한 입력안이 일치할 때만 PC 검사를 시작한다. 보드에는 접속하지 않는다.
