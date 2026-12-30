# DV1 · STM32 송신 시각 변경 후 USB 기동 대조

2026-12-31 KST · STM32 `744dc870` · [변경과 빌드 기록](../../../../../03_Firmware/tests/common_drive/drive_ack_clock.md) · [USB 원문·무선 응답·커널 USB 사건](capture.zip)

사용자가 STM32 Run 성공, 허브 동시 재연결 후 화면 준비 잠금과 실제 정지를 보고했다. PC에서는 ESP32 상태와 무선 이력, ST-LINK 직렬 출력을 읽었다. 주행·제어권 요청은 보내지 않았다. 사용자 보고와 로컬 Debug ELF 지문을 근거로 설치를 기록한다. 보드의 플래시 전체를 읽어 대조하지 않았다.

## 한 번의 허브 재연결에서 관찰한 순서

| PC 시각 | 기록 |
|---|---|
| 03:31:26.831~03:33:20.224 | Run 후 상태 756건 전부 TRK183 · RESTART · ESTOP_ACTIVE · BOTH_LOW. ESP32 기동 번호 4114956385, 기억한 STM32 번호 989090739. 좌우 PWM·CPS와 drop은 0이다. |
| 03:33:20.284~03:33:22.998 | Linux에서 허브와 두 하위 장치가 사라지고 허브가 다시 등록됐다. 이 시각은 USB 장치 이벤트다. 전압이 실제로 사라진 시간은 측정하지 않았다. |
| 03:34:05.775~03:34:14.927 | 두 직렬 장치가 아직 보이지 않아 Wi-Fi로 따로 조회했다. 연속 62건에서 ESP32 1790767571과 STM32 2435713816이 MATCH였다. 두 전압이 낮고 좌우 PWM·CPS는 0이었다. |
| 03:34:14.696~03:34:15.067 | ST-LINK와 ESP32 USB가 차례로 등록됐다. 허브가 처음 등록되고 약 52초 뒤다. PC는 그 사이 허브만 인식했고 두 하위 포트는 `not attached`였다. |
| 03:34:15.075~03:34:15.225 | Wi-Fi 상태는 STALE 한 건을 거쳐 RESTART로 바뀌었다. STM32 시각은 50,058에서 234 ms로 돌아갔고 ESP32 시각은 51,953 → 52,101 → 52,250 ms로 증가했다. USB에서도 STM32 시각 334 ms의 표본이 보였다. |

허브의 상태를 `lsusb -v -d 214b:7250`으로 조회하던 시점에 하위 장치 등록과 STM32 재기동이 겹쳤다. 허브 전원 관리나 ST-LINK 초기화가 재기동을 일으켰는지, 그 밖의 원인이 있는지는 이 기록으로 확정할 수 없다. PC에서 USB 컨트롤러를 재설정하거나 펌웨어 재시작 명령을 보내지 않았다.

[ESP32의 기동 번호 처리](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2589-L2603)는 다른 STM32 기동이 감지되면 [재기동 표시를 유지한다](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L278-L282). 이때 `pair41.stm`은 ESP32가 기억한 이전 번호다. `READY`와 `startup_reason=no matching DISARM ACK`가 함께 보였다. [기동 재시도](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L1394-L1406)에서 남을 수 있는 사유다. 구동 도중의 `TARGET_EXPIRED`는 이번 대기 상태에서 시험하지 않았다.

## ESP32만 재기동한 뒤

사용자가 [이 실물에서 EN에 연결된 왼쪽 BOOT 표기 버튼](../../../../../docs/verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md#L58-L68)을 한 번 눌렀고 MATCH·실제 정지를 확인했다. 03시 36분 22초에 ESP32 USB만 사라졌다가 재등록됐다. STM32 직렬 수신은 이어졌다. ESP32 조회는 재기동 중 5회 만료된 뒤 돌아왔다.

**03시 36분 26.467초~03시 37분 00.708초에 받은 마지막 229건은 모두 TRK183 · READY · MATCH · ESTOP_ACTIVE · BOTH_LOW였다.** ESP32 4166736270과 STM32 2936295856이다. TEL 누계는 매번 늘었고 최대 표본 나이는 100 ms였다. J7·J8 최대는 각각 21.299·15.004 mV다. 좌우 PWM·CPS, err·drop은 모두 0이다. 새 ESP32와 결합한 USB 표본 343건도 모두 MATCH·ESTOP_ACTIVE·IMU OK였다.

기록을 종료할 때 두 USB 장치가 인식된 상태였다. 이 결과로 확인한 범위는 재기동 후의 통신과 준비 잠금까지다. 늦은 USB 등록과 동시에 일어난 STM32 재기동의 원인과 재발 여부가 남는다. 이전에 337 ms에 끝난 PI 주행의 목표 만료 개선, 2초 정상 종료와 같은 기동에서 ROS 2 좌우 0 인계는 아직 확인하지 않았다.

## 원본 대조

| 폴더 | 상태 조회 | USB 결합 표본 | 무선 TEL | 첫 조회 이전 이력 |
|---|---:|---:|---:|---:|
| `post_run` · Run 보고 후 | 756 | 1,137 | 1,188 | 3,065 |
| `wifi` · 장치 인식 전후 무선 보조 기록 | 234 | 수집 안 함 | 387 | 1,454 |
| `cold` · ST-LINK 등록부터 ESP32 재기동 뒤까지 | 1,076 | 1,656 | 1,686 | 1,819 |

`wifi`와 `cold`는 일부 겹친다. 무선 이력은 조회 시작 전 보관분도 가져오므로 행을 합산하지 않는다. 각 무선 재생에서 첫 조회 범위 이후 누락·판독 오류와 주행 시험은 0건이다. USB 재생 두 건의 판독 오류는 0건이다. `post_run` 첫 줄의 앞부분은 깨져 있고 첫 결합 표본에는 IMU 상태가 없다. `cold`의 첫 상태는 K1 값이 없고 두 번째는 PENDING이다. USB에서는 K1 한 건이 PENDING이고 IMU는 WAIT 3건 뒤 OK였다. `usb-events.txt`는 기기 등록과 분리 시각을 추린 Linux 커널 로그다. 호스트명과 장치 일련번호는 제외했다.

프로젝트 루트에서 아래처럼 임시 폴더에 풀어 재생할 수 있다. 실물에 연결하지 않는다.

~~~bash
data=$(mktemp -d)
unzip -q assets/logs/sensor_design/2026-12-31_common_drive/ack_clock_idle/capture.zip -d "$data"
for name in post_run cold
do
    python3 -B 04_PC_Serial_Control/tools/monitor_c46.py "$data/$name"
done
for name in post_run wifi cold
do
    python3 -B 04_PC_Serial_Control/tools/monitor_wifi183.py "$data/$name-wifi" --replay "$data/$name/wire.jsonl"
done
~~~
