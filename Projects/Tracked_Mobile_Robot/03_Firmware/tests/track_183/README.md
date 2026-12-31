# TRK183 · 궤도 주행 통합 시험

**12/31 설치판**　[검증 71](../../../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md) · [ESP32 화면 원본](../../../assets/logs/sensor_design/2026-12-31_common_drive/dispatch_idle/README.md). 브라우저와 ROS 2의 PI는 DV1, PWM·P는 TX1이다. 아래 미리보기는 보관한 47,322바이트 화면과 대기 중 전압 표본을 PC에서 재생한 설정 예시다. 실물 명령은 보내지 않았다.

[PI 선택 화면 미리보기](preview.png) · [공통 계획](../../shared/track_control_config.h) · [STM32 제어](../../stm32_uart_mvp/Core/Src/track_controller.inc) · [ESP32 화면](../../esp32_wifi_link/main/ui/track_control_page.inc) · [PC 검사](test_track183.py)

**12/29 설치 이력**　[ESP32 종료 사유 표시](stop_result.md) · [설치 대조](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/stop_result_idle/README.md) · [PC 검사](test_stop_result.py). `9125390e`의 수신 화면과 빌드가 일치했다. PC에서 이전 두 회차의 `apply_late`와 `time`을 구분하고 정지 확인 결과를 따로 저장했다. [이후 카펫 직진](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/README.md)에서 JSON의 STM32 시간 종료 2,000 ms와 USB·무선 보고가 일치했다. 미리보기는 설치 당시 HTML과 저장한 상태 한 건을 PC에서 재생해 PI를 선택한 화면이다.

**PI 설정창 설치 이력**　[PI 설정창](pi_panel.md) · [화면 예시](pi_panel.png) · [설치 후 대조](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_panel_idle/README.md). 사용자 입력 소스 `bbd2afe4`는 궤도별 FF·Kp·Ki와 공통 적분 한계, 첫 보정 미리보기를 지원한다. PC 검사 189건이 통과했고 실제 ESP32 화면이 BIN과 일치했다. 무선 상태 199건 모두 좌우 PWM·CPS 0이었다. [카펫 우회전 고정 FF 15%](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_fixed15_right/README.md)에서 2초간 양축이 진행했고 마지막 약 1초 평균은 좌 477·우 456 CPS였다.

**이전 설치판**　[목표 100~8,000 CPS](speed_target_8000.md) · [무선 기록](wireless.md) · [PC 모니터](../../../04_PC_Serial_Control/tools/monitor_wifi183.md) · [검증 69](../../../docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md). `cc2eb395`의 두 보드 빌드·설치를 사용자가 완료했다. [설치 대조](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/README.md)에서 화면과 BIN이 일치했고, 상태 226건 모두 좌우 PWM·CPS가 0이었다. 실물에서 확장된 목표에 따른 속도 응답은 아직 검증하지 않았다.

**이전 무선판의 실측**　[USB 대조](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_idle/README.md)에서 전압·전류·자이로 각 260건과 온도 26건이 일치했다. [카펫 16회](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md)는 고정 PWM 12회와 PI 4회다. 15% 고정에서 양방향 회전이 이어졌다. [첫 정지 표본 기한을 1초로 변경](stop_window.md)한 뒤 16회 모두 정지 증거를 확보했다.

한 번 설치한 TRK183으로 좌우의 시험 조합을 바꿀 수 있다. 예전에는 MAN181의 좌우 우회전과 AIR182의 오른쪽 후진이 서로 다른 빌드에 묶였다. 이제 한 화면에서 방향과 제어법을 고른다. 기존 시험 소스는 남겨 두며, 통합판은 옛 프로필의 자동 시험 순서를 모두 재현하는 기능까지 제공하지는 않는다.

## 시험자가 정하는 값

| 항목 | 설정과 적용 시점 |
|---|---|
| 환경 | 공중 또는 지면. 사용자가 선택한다. 공중에서 정지로 지정한 축의 움직임은 차단 사유다. |
| 방향 | 왼쪽과 오른쪽 각각 정지·전진·후진. 전진·후진·제자리 좌회전·제자리 우회전은 빠른 선택이다. 초기값은 양쪽 정지다. |
| PWM | 기동 시간을 0으로 두면 바로 유지 듀티를 적용한다. 좌우 각각 0~90%, 0.1%p 단위다. 움직일 축의 기본 유지값은 12%다. |
| 기동 | 축별 0.1~90%. 공통 기동 시간은 수동 PWM에서 0~500 ms, P·PI에서 100~500 ms다. 0 ms이면 기동값을 쓰지 않는다. |
| 유지 상한 | 좌우 각각 0.1~90%, 기본 90%. **기동 듀티는 별도**다. 초기 목표가 0인 활성 축에는 기동 출력을 걸 수 없다. |
| P·PI | 축별 목표 100~8,000 CPS, 기본 400, 10 CPS 단위. 공통 Kp는 0~0.300 ‰/CPS, Ki는 0~0.500 ‰/(CPS·s)이며 기본은 0.100, 0.200이다. P는 Ki를 쓰지 않는다. |
| PI 설정 · 미리보기 | 준비 전에 축별 FF를 자동 또는 0~유지 상한으로 정하고 Kp·Ki를 따로 조절한다. 공통 적분 한계는 자동 또는 수동으로 고른다. 수동일 때 감소폭과 증가폭을 따로 지정한다. 적용은 다음 시험 설정만 바꾼다. |
| 시간 | 0은 G를 누르는 동안 별도 초 제한을 두지 않는다. 1~60초는 STM32 첫 출력부터 적용하는 추가 상한이다. 통신·속도·변위 제한은 별개다. |
| 구동 중 조절 | ±는 해당 축, ↑·↓는 활성 축을 함께 변경한다. PWM 0.1·0.5·1·5%p, 속도 10·50·100 CPS 중 선택한다. 직전 설정에 대한 확인 전까지 추가 입력을 쌓지 않는다. |
| 기록 | 시험 메모와 설정 한 세트를 현재 브라우저에 저장한다. 결과 JSON에는 시작 설정, 바꾼 목표, 요청·응답, 상태, 전압, 종료 입력과 정지 확인 여부가 남는다. |

방향을 ‘정지’로 선택한 축은 시험 내내 출력이 0이다. 방향을 고르고 PWM을 0으로 두면 다른 축을 시험하면서 그 축을 이후 올릴 수 있다. 양쪽 목표가 0이면 시작할 수 없으며 조절로 둘 다 0이 되면 종료 요청을 보낸다. 속도 제어에서 CPS는 초당 엔코더 카운트다.

![PI DV1 지면 우회전 500 CPS·2초 설정 예시. 설치 당시 양쪽 저전압 표본을 PC에서 재생해 준비가 잠겨 있다.](preview.png)

## 조작과 증거

1. USB 전원에서 두 보드의 프로필과 준비 잠금이 맞는지 먼저 확인하는 단계와 실제 주행 단계는 구분한다. 이 문서의 화면 예시는 PC에서 웹소켓을 대체해 렌더링한 것이다.
2. 설정을 바꾸거나 불러오면 확인란을 해제한다. 전압·기동 대조·정지·소유권 조건이 맞고 확인란을 체크한 경우에만 준비가 가능하다. 준비 후 5초 내 새 G 입력이 필요하다. 이미 누르고 있던 키, 반복 입력, 합성 키 이벤트로 시작하지 않는다.
3. G를 놓거나 종료 버튼·Space·창 이탈로 중단한다. 시험 중 방향, 방식, 기동, 상한, 시간과 게인은 잠긴다. 설정을 바꾸려면 정지 확인 이후 새로 준비한다. 다른 시험으로 넘어가기 전에 필요한 JSON을 먼저 저장한다.
4. PI DV1에서는 출력 종료와 STOPPED, 100 ms 간격의 정지 표본 두 건과 제어권 반납을 구분한다. TX1에서는 DISARM 회신과 두 정지 표본을 확인한다. 물리적 전원 차단이나 육안 확인은 별도다. 증거가 빠지면 ‘정지 미확인’이며 자동 재시작하지 않는다.
5. ‘다음 시험’은 화면을 다시 열어 새 세션을 받는다. 직전 소유자 종료, 정지 증거, 같은 보드 기동, DISARM 번호, 다음 선택의 증가한 세션·공지·순번, 유효한 전압과 통신이 필요하다. 보드 재설치가 필요 없다는 뜻이며 S0 잠금, 전원 차단 또는 재기동 뒤의 준비 조건은 유지된다.

**90%는 코드에서 허용하는 명령 상한이다.** 과전류·과열에 따른 별도 자동 차단은 구현하지 않았다. 전류와 온도는 기존 PC 모니터에서 확인한다. J7·J8, PWM, 속도와 누계는 브라우저에서도 확인할 수 있다. PWM은 MCU에 적용된 값이고 궤도의 실제 이동이나 바닥에서의 변위를 보장하지 않는다.

## 제어 흐름과 한계

PI는 [DV1 시작 설정과 목표 갱신](../common_drive/drive_runtime.md)을 쓴다. ESP32에서 주체를 정한 뒤 STM32에 BEGIN, SET, END를 전달하고 FEEDBACK을 받는다. 아래 TX1 선택·유지 방식과 교체 코드는 통합 시험판을 처음 만들었을 때의 흐름이다. 현 설치판에서 수동 PWM·P는 TX1을 유지한다.

- 브라우저가 환경, 제어법, 방향, 기동, 상한, 게인, 시간과 목표를 고정 폭 38자로 만든다. 앞 28자는 시험 중 고정하고 좌우 목표 6자와 검사값 4자만 바뀐다. 1‰는 0.1%p다. 속도 명령 `V`와 축별 PI 명령 `W`의 목표 세 자리는 10 CPS 단위이며 기존 `T`의 속도는 1 CPS 단위다. ESP32는 기동·세션·티켓·순서와 수치를 검사한다. 값의 범위는 두 보드가 독립적으로 검사한다.
- ESP32는 TRK183 페어에서 TX1 선택 → ARM → ZERO → START → 유지 요청을 보낸다. STM32가 응답한 계획을 기록하고 실제 출력 표본과 대조한다. CRC는 전송 오류를 찾는 용도다. 기존 네트워크 접근 정책과 인증 범위는 변경하지 않았다.
- STM32는 출력 0에서 DIR을 설정한 뒤 약 400 ms의 정지 확인 구간을 거친다. 이후 적용 전 대기 시간, 회신, 엔코더, ADC, 전압과 S0를 확인한다. 출력 중 DIR은 유지한다. 한쪽을 0으로 낮추는 순간 반대쪽까지 끊기지 않도록 했다.
- 수동 PWM은 PI 계산을 건너뛴다. 명령한 축의 저속·무반응·일시적 역방향 움직임이나 좌우 편차로 조기 종료하지 않는다. 양쪽 각각 속도 절댓값 1,000 CPS 또는 시작점 대비 순변위 절댓값 2,100카운트에 도달하면 차단한다. 순변위는 누적 이동 거리와 다르다.
- PI에서 고정 FF를 선택한 축은 그 기본 듀티를 사용한다. P와 자동 FF를 선택한 PI는 [기존 기준표](../../shared/ground_pi.def)의 목표별 기본 듀티에 속도 오차 보정을 더한다. 기준은 300·400·500 CPS에서 6.8349·7.9098·9.0%다. 0부터 각 점 사이를 선형 보간하고 500 CPS 이상에서는 기본 듀티 9%를 유지한다. 목표와 방향을 보정한 측정 속도의 차이가 오차다. 표본 창은 100~120 ms이며 출력 전 시간을 포함한 첫 불완전한 창을 제어에 쓰지 않는다. 기동 종료 후 표본 대기 중에는 기동과 유지 상한 중 작은 값만 허용한다. 유효한 속도가 없거나 방향이 반대면 종료한다.
- PI는 좌우 적분을 따로 계산하고 출력이 포화되는 방향으로 누적하지 않는다. 수동 적분 한계는 −감소폭~+증가폭이다. 자동 적분 하한은 −1%p, 상한은 목표 400에서 +1.2%p, 나머지 목표에서 +1%p다. 최종값은 축별 유지 상한을 넘지 않는다. P·PI에서 상한을 90%로 정해도 항상 90%를 명령하는 것은 아니다. 기존 전진 기준표를 후진·공중·카펫에 재사용하는 판단은 임시이며 실물 게인 동정은 남아 있다.
- 기존 300 ms STM32 명령 유효시간 외에도 더 짧은 브라우저·UART·표본 조건이 있다. 브라우저는 150 ms 응답 대기, 200 ms 상태 단절 시 종료를 요청한다. STM32는 20 ms 이상 미적용 대기를 종료한다. 한 회차의 순번은 4,096개로 한정하고 끝 번호는 DISARM에 남긴다. 종료 입력 뒤 1.2초 내 증거가 없으면 정지 미확인이다.
- 브라우저의 종료 문구는 ESP32에서 본 사유다. STM32 내부의 시간·피드백·센서 등 정확한 차단 사유는 USB TRK183 행의 reason으로 확인한다. 현재 무선판에서는 같은 내용을 시험별 JSON의 `stm_result.gd_reason`에서도 확인할 수 있다. 앞 시험의 결과가 진행 중 출력을 덮지 않도록 PC 모니터는 현재 실행 상태를 먼저 보여 준다.

## 초기 통합판 검증과 당시 다음 작업

PC 기준은 두 상태 기계와 실제 브라우저 코드를 연결한 검사에서 좌우 명령의 부호 및 크기가 모의 CCR과 맞고, 잘못된 설정은 거부되며, 통신 단절·S0·전압 이상 뒤 출력이 0이고, 정지 증거가 없을 때 성공을 표시하지 않는 것이다. 설정 손상·방향 전환·90.1% 초과·기동과 유지 분리·다음 세션도 포함한다.

- 목표 변경판의 PC 검사 127건과 [PI 설정창 추가 후 검사 189건](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_panel_idle/README.md)이 각각 통과했다. 아래 명령은 최초 시험과 정지 기한 변경 당시의 구성이다.
- [통합판 72건](test_track183.py), 기존 수동·지면 348건, 공중·PC 모니터 159건 통과. 아래는 03_Firmware에서 실행한 PC 검사 묶음이다.
- 사용자 빌드 후 두 산출물과 ESP32가 제공하는 실제 화면을 대조했다. TRK183·MATCH와 저전압·비상정지 상태의 준비 잠금을 확인했다. 오른쪽 단독 후진은 시간 제한으로 끝났다. 화면의 `new_offer`만으로는 종료 원인을 판정할 수 없어 STM32 USB의 `reason=time`과 대조했다. 공중 동시 구동은 두 회차 모두 왼쪽 순변위 제한(`distance`)으로 끝났다. 이후 PC에서 좌우 속도 0을 확인했지만 화면은 ‘정지 미확인’이었다. 이후 무선판에서 지면 PWM과 PI를 기록했다. PI 설정창 설치 후에는 500 CPS를 목표로 한 우회전 1회까지 대조했다.
- TRK183의 ESP32는 [DISARM 전송 시점부터](../../esp32_wifi_link/main/bench/bench_trial.inc#L419-L445) 회신 300 ms, 첫 유효 정지 표본 1,000 ms를 기한으로 삼는다. 첫 표본이 있으면 100 ms 뒤의 같은 누계를 확인하기 위해 총 1,100 ms까지 허용한다. 기한에 도달하면 미확인이다. [함수별 변경과 PC 재생 결과](stop_window.md)에 경계 조건을 기록했다.
- 로컬 옵션은 두 프로젝트에서 TMR_AIR182_ENABLED=1을 TMR_TRACK183_ENABLED=1로 교체했다. 다른 로컬 설정은 유지했다. STM32는 motor_output.c까지 동일한 옵션으로 다시 컴파일해야 한다. 기존 설정 복원 방법은 아래 마지막 두 블록의 기존 코드다.

```sh
python3 -m pytest -q -p no:cacheprovider tests/track_183/test_track183.py
python3 -m pytest -q -p no:cacheprovider tests/manual_181/test_manual.py tests/ground_pi_179/pivot_cases.py tests/ground_ramp_180/ramp_cases.py
python3 -m pytest -q -p no:cacheprovider tests/air_drive_c48/test_c48.py ../04_PC_Serial_Control/tests/test_monitor_c46.py
```

K1 상태 두 줄 고정은 공중 동시 구동 때 ESP32가 제공한 HTML 27,864바이트와 빌드 파일을 대조해 설치를 확인했다.

## 코드 대조 방법

아래 49개 블록은 통합판을 처음 도입했을 때의 코드다. 이후 변경은 [정지 기한](stop_window.md) → [무선 기록](wireless.md) → [속도 목표](speed_target_8000.md) 순으로 확인한다.

기준은 4af29c01이다. 두 빌드 옵션은 작업 직전의 로컬 파일이 기준이다. 아래에는 23개 파일의 49개 변경 블록을 담았다. 같은 파일에서는 원래 행이 밀리지 않게 아래쪽부터 싣는다. 기존 코드와 교체 코드를 각각 펼칠 수 있다. 새 파일은 기존 동작의 분기 위치와 새 전체 본문을 함께 제공한다.


## 파일별 변경 찾아보기

[공통 air48.h](#file1) · [공통 motor_limits.h](#file2) · [공통 track183.h](#file3) · [공통 link44.h](#file4) · [STM32 uart_mvp_protocol.c](#file5) · [STM32 ground179.inc](#file6) · [STM32 track183.inc](#file7) · [STM32 air48.inc](#file8) · [ESP32 wifi_control_executor.h](#file9) · [ESP32 bench_plan.h](#file10) · [ESP32 bench_ws_parser.inc](#file11) · [ESP32 bench_owner.inc](#file12) · [ESP32 link44.inc](#file13) · [ESP32 bench_web.inc](#file14) · [ESP32 wifi_link_main.c](#file15) · [ESP32 duty_page.inc](#file16) · [ESP32 k1_panel.inc](#file17) · [ESP32 track183.inc](#file18) · [PC monitor_c46.py](#file19) · [PC monitor_c46.html](#file20) · [PC stm32_intellisense.py](#file21) · [STM32 .cproject](#file22) · [ESP32 CMakeLists.txt](#file23)

<a id="file1"></a>

## 1. 공통 · air48.h

### 1.1　TMR_PAIR_NAME · TMR_EXCHANGE

[air48.h 기존 58~63행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/shared/air48.h#L58-L63) · [air48.h 반영 후 62~74행](../../../03_Firmware/shared/air48.h#L62-L74)

<details>
<summary>기존 코드</summary>

```c

#if TMR_MANUAL_ENABLED
#define TMR_PAIR_DRIVE "true"
#if TMR_AIR182_ENABLED
#define TMR_PAIR_NAME "AIR182"
#define TMR_EXCHANGE "AR1"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　기동 페어와 선택·유지 명령 이름을 정의한다.

**연결**　기동 시 S41, UART의 SEL과 ECHO, 웹의 RUN과 HOLD가 같은 빌드를 가리킨다.

**변경**　TRK183과 TX1을 사용한다. 이전 AIR182 탭에서 온 단독 역회전 명령이 새 시험을 시작하는 일을 막는다.

**교체 범위**　기존 58~63행만 교체하고 앞뒤는 유지한다. [air48.h 반영 후 62~74행](../../../03_Firmware/shared/air48.h#L62-L74)

```c

#if TMR_TRACK183_ENABLED
#include "track183.h"
#define TMR_PAIR_DRIVE "true"
#define TMR_PAIR_NAME "TRK183"
#define TMR_EXCHANGE "TX1"
#define TMR_SELECT "BV,TX1_RUN"
#define TMR_HOLD "BV,TX1_HOLD"
#elif TMR_MANUAL_ENABLED
#define TMR_PAIR_DRIVE "true"
#if TMR_AIR182_ENABLED
#define TMR_PAIR_NAME "AIR182"
#define TMR_EXCHANGE "AR1"
```

</details>

### 1.2　빌드 선택 · TMR_TRACK183_ENABLED

[air48.h 기존 24~43행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/shared/air48.h#L24-L43) · [air48.h 반영 후 24~47행](../../../03_Firmware/shared/air48.h#L24-L47)

<details>
<summary>기존 코드</summary>

```c
#ifndef TMR_AIR182_ENABLED
#define TMR_AIR182_ENABLED 0
#endif
#if (TMR_AIR182_ENABLED != 0 && TMR_AIR182_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED != 0 && TMR_GROUND179_ENABLED != 1) || \
    (TMR_GROUND180_ENABLED != 0 && TMR_GROUND180_ENABLED != 1) || \
    (TMR_GROUND181_ENABLED != 0 && TMR_GROUND181_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED + TMR_GROUND180_ENABLED + TMR_GROUND181_ENABLED + \
     TMR_AIR48_ENABLED + TMR_AIR182_ENABLED > 1)
#error "Select at most one drive profile"
#endif
#define TMR_PIVOT_ENABLED (TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED)

/* AIR182 shares the command/feedback loop, never the pivot output pair. */
#define TMR_MANUAL_ENABLED (TMR_GROUND181_ENABLED || TMR_AIR182_ENABLED)
#define TMR_AXIS_CONTROL_ENABLED (TMR_PIVOT_ENABLED || TMR_AIR182_ENABLED)
#define TMR_DRIVE_LINK_ENABLED (TMR_AIR48_ENABLED || TMR_AXIS_CONTROL_ENABLED)

#if TMR_AXIS_CONTROL_ENABLED
enum { G179_START = 120, G179_CAP = 100, G179_GOAL = 400,
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　구동 프로필 중 하나를 선택한다.

**연결**　두 보드가 컴파일 옵션을 읽고 수동 명령 수명과 좌우 축 감시를 함께 선택한다.

**변경**　기존 조합은 우회전이나 오른쪽 후진으로 방향을 고정했다. 통합판은 별도 식별자를 부여하고 구형 프로필과 동시 선택 시 컴파일 오류를 낸다.

**교체 범위**　기존 24~43행만 교체하고 앞뒤는 유지한다. [air48.h 반영 후 24~47행](../../../03_Firmware/shared/air48.h#L24-L47)

```c
#ifndef TMR_AIR182_ENABLED
#define TMR_AIR182_ENABLED 0
#endif
#ifndef TMR_TRACK183_ENABLED
#define TMR_TRACK183_ENABLED 0
#endif
#if (TMR_TRACK183_ENABLED != 0 && TMR_TRACK183_ENABLED != 1) || \
    (TMR_AIR182_ENABLED != 0 && TMR_AIR182_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED != 0 && TMR_GROUND179_ENABLED != 1) || \
    (TMR_GROUND180_ENABLED != 0 && TMR_GROUND180_ENABLED != 1) || \
    (TMR_GROUND181_ENABLED != 0 && TMR_GROUND181_ENABLED != 1) || \
    (TMR_GROUND179_ENABLED + TMR_GROUND180_ENABLED + TMR_GROUND181_ENABLED + \
     TMR_AIR48_ENABLED + TMR_AIR182_ENABLED + TMR_TRACK183_ENABLED > 1)
#error "Select at most one drive profile"
#endif
#define TMR_PIVOT_ENABLED (TMR_GROUND179_ENABLED || TMR_GROUND180_ENABLED || TMR_GROUND181_ENABLED)

/* AIR182 shares the command/feedback loop, never the pivot output pair. */
#define TMR_MANUAL_ENABLED (TMR_TRACK183_ENABLED || TMR_GROUND181_ENABLED || TMR_AIR182_ENABLED)
#define TMR_AXIS_CONTROL_ENABLED (TMR_TRACK183_ENABLED || TMR_PIVOT_ENABLED || TMR_AIR182_ENABLED)
#define TMR_DRIVE_LINK_ENABLED (TMR_AIR48_ENABLED || TMR_AXIS_CONTROL_ENABLED)

#if TMR_AXIS_CONTROL_ENABLED
enum { G179_START = 120, G179_CAP = 100, G179_GOAL = 400,
```

</details>

<a id="file2"></a>

## 2. 공통 · motor_limits.h

### 2.1　MOTOR_OUTPUT_MAX_DUTY_PERMILLE

[motor_limits.h 기존 3~6행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/shared/motor_limits.h#L3-L6) · [motor_limits.h 반영 후 3~10행](../../../03_Firmware/shared/motor_limits.h#L3-L10)

<details>
<summary>기존 코드</summary>

```c

/* Absolute motor driver limit, shared with the pivot launch selector. */
#define MOTOR_OUTPUT_MAX_DUTY_PERMILLE 200

```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　최하단 모터 출력의 절댓값을 제한한다.

**연결**　STM32 motor_output_set_raw와 공통 계획 검사가 같은 상수를 쓴다.

**변경**　기존 200‰ 제한을 모든 빌드에 일괄 확대하면 구형 시험까지 달라진다. TRK183 옵션이 1일 때만 900‰를 허용한다.

**교체 범위**　기존 3~6행만 교체하고 앞뒤는 유지한다. [motor_limits.h 반영 후 3~10행](../../../03_Firmware/shared/motor_limits.h#L3-L10)

```c

/* Absolute motor driver limit, shared with the pivot launch selector. */
#if defined(TMR_TRACK183_ENABLED) && TMR_TRACK183_ENABLED == 1
#define MOTOR_OUTPUT_MAX_DUTY_PERMILLE 900
#else
#define MOTOR_OUTPUT_MAX_DUTY_PERMILLE 200
#endif

```

</details>

<a id="file3"></a>

## 3. 공통 · track183.h

### 3.1　track183_plan_t · trk_crc · trk_num · trk_decode · trk_start_valid · trk_tag · trk_tag_valid · trk_change_ok

기존 파일 없음 · [track183.h 반영 후 1~107행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L1-L107)

<details>
<summary>기존 코드</summary>

신규 파일이다. 위의 연결 지점이 기존 동작을 보여 준다.

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　계획의 숫자 표현과 허용 범위를 두 보드에서 동일하게 해석한다.

**연결**　웹의 encode가 보낸 38자를 ESP32와 STM32가 각각 해석한다. 태그는 선택과 최초 유지 요청을 연결하고 후속 요청은 처음 28자를 직접 비교한다.

**변경**　단일 정수 퍼센트로는 0.1%p와 좌우 독립 설정을 표현할 수 없다. 고정 폭 정수, CRC, 수치 범위, 정지 축 0, 기동과 유지 조건, 한 단계 조절을 분리해 검사한다. CRC는 전송 오류 검출용이다.

**교체 범위**　새 파일 전체를 추가한다. [track183.h 반영 후 1~107행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L1-L107)

```c
#ifndef TMR_TRACK183_H
#define TMR_TRACK183_H
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdio.h>
#include "motor_limits.h"

/* One exact decimal representation on WebSocket and UART. The session tag
 * binds the first command. Only the last two targets may change while held.
 * T, surface, mode, L/R direction, launch L/R, boost ms, cap L/R, Kp/Ki,
 * time s, targets L/R, CRC16. No separators inside the action. */
enum { TRK_PREFIX = 28, TRK_BODY = 34, TRK_LEN = 38, TRK_MAX = 900 };
_Static_assert(MOTOR_OUTPUT_MAX_DUTY_PERMILLE == TRK_MAX, "TRK183 cap");
typedef struct {
    char text[TRK_LEN + 1];
    char mode;
    int sign[2];
    unsigned launch[2], boost_ms, cap[2], kp, ki, seconds, goal[2];
} track183_plan_t;

static inline unsigned trk_crc(const char *s, unsigned n)
{
    unsigned v = 0xffff;
    for (unsigned i = 0; i < n; ++i) {
        v ^= (unsigned char)s[i] << 8;
        for (unsigned b = 0; b < 8; ++b)
            v = ((v << 1) ^ ((v & 0x8000) ? 0x1021 : 0)) & 0xffff;
    }
    return v;
}

static inline unsigned trk_num(const char *p)
{
    return 100U*(p[0]-'0') + 10U*(p[1]-'0') + (p[2]-'0');
}

static inline bool trk_decode(const char *s, size_t n, track183_plan_t *out)
{
    if (n != TRK_LEN || s[0] != 'T' || (s[1] != 'A' && s[1] != 'G') ||
        (s[2] != 'U' && s[2] != 'P' && s[2] != 'I')) return false;
    for (unsigned i=5; i<TRK_BODY; ++i)
        if (s[i] < '0' || s[i] > '9') return false;
    char crc[5];
    snprintf(crc, sizeof crc, "%04X", trk_crc(s, TRK_BODY));
    if (memcmp(s+TRK_BODY, crc, 4)) return false;
    track183_plan_t t = {.mode=s[2], .boost_ms=trk_num(s+11), .kp=trk_num(s+20),
        .ki=trk_num(s+23), .seconds=10U*(s[26]-'0')+(s[27]-'0')};
    if (t.seconds > 60 || t.boost_ms > 500 || t.kp > 300 || t.ki > 500 ||
        (t.mode != 'I' && t.ki) || (t.mode == 'U' && t.kp) ||
        (t.mode != 'U' && t.boost_ms < 100)) return false;
    for (unsigned i=0; i<2; ++i) {
        char d=s[3+i];
        if (d!='X' && d!='F' && d!='R') return false;
        t.sign[i] = d=='X' ? 0 : d=='F' ? 1 : -1;
        t.launch[i]=trk_num(s+5+i*3);
        t.cap[i]=trk_num(s+14+i*3);
        t.goal[i]=trk_num(s+28+i*3);
        if (!t.sign[i]) {
            if (t.launch[i] || t.goal[i] || t.cap[i]) return false;
            continue;
        }
        if (!t.cap[i] || t.cap[i]>TRK_MAX || t.launch[i]>TRK_MAX ||
            (!!t.boost_ms != !!t.launch[i])) return false;
        if (t.mode=='U') {
            if (t.goal[i]>t.cap[i]) return false;
        } else if (t.goal[i]!=300 && t.goal[i]!=400 && t.goal[i]!=500) return false;
    }
    if (!t.goal[0] && !t.goal[1]) return false;
    memcpy(t.text, s, n);
    *out = t;
    return true;
}

/* A disabled channel is encoded X. Zero is also allowed as a live PWM
 * target, but never as an initial target with a nonzero launch. */
static inline bool trk_start_valid(const track183_plan_t *p)
{
    return !p->boost_ms || ((!p->sign[0] || p->goal[0]) && (!p->sign[1] || p->goal[1]));
}

static inline void trk_tag(const track183_plan_t *t, char tag[15])
{
    snprintf(tag,15,"T183%.4sV1%.4s",t->text+1,t->text+TRK_BODY);
}

static inline bool trk_tag_valid(const char *tag)
{
    return strlen(tag)==14 && !memcmp(tag,"T183",4) &&
        (tag[4]=='A'||tag[4]=='G') && (tag[5]=='U'||tag[5]=='P'||tag[5]=='I') &&
        (tag[6]=='F'||tag[6]=='R'||tag[6]=='X') && (tag[7]=='F'||tag[7]=='R'||tag[7]=='X') &&
        (tag[6]!='X'||tag[7]!='X') && !memcmp(tag+8,"V1",2) &&
        strspn(tag+10,"0123456789ABCDEF")==4;
}

static inline bool trk_change_ok(const track183_plan_t *a, const track183_plan_t *b)
{
    if (memcmp(a->text,b->text,TRK_PREFIX)) return false;
    for (unsigned i=0;i<2;++i) {
        const int delta=(int)b->goal[i]-(int)a->goal[i];
        int magnitude=delta<0?-delta:delta;
        if (a->mode=='U' ? (magnitude!=0 && magnitude!=1 && magnitude!=5 &&
                             magnitude!=10 && magnitude!=50) : magnitude>100) return false;
    }
    return true;
}
#endif
```

</details>

<a id="file4"></a>

## 4. 공통 · link44.h

### 4.1　LINK44_SIZE · LINK44_ACTION_MAX · link44_tag

[link44.h 기존 10~30행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/shared/link44.h#L10-L30) · [link44.h 반영 후 10~37행](../../../03_Firmware/shared/link44.h#L10-L37)

<details>
<summary>기존 코드</summary>

```c
/* DS1 is an output-inhibited line protocol. Never pass a label to motor dispatch.
 * Only these two C-43 vectors are identifiers, never PWM setpoints. */
enum { LINK44_SIZE = 96, LINK44_LEASE = 300, LINK44_SPAN = 4096,
       /* Reserve base + 4095 for DISARM. */
       LINK44_COUNT = TMR_MANUAL_ENABLED ? LINK44_SPAN - 1 :
                      (TMR_DRIVE_LINK_ENABLED ? 96 : 45) };
typedef struct {
    uint32_t esp, stm, session, base, offer;
    char tag[15];
} link44_id_t;

static inline bool link44_tag(const char *tag)
{
#if TMR_AXIS_CONTROL_ENABLED
    return !strcmp(tag, TMR_AXIS_TAG);
#else
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
#endif
}

static inline int link44_format(const char *action, char *out, size_t size, const link44_id_t *id,
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　UART 한 줄의 크기와 허용 식별자를 정한다.

**연결**　link44_format과 air48_match가 같은 포맷으로 요청과 회신을 대조한다.

**변경**　새 38자 동작과 ECHO 전체를 담도록 128바이트를 쓰고 선택 태그를 해석한다. 기존 모드는 96바이트와 원래 태그 검사를 유지한다.

**교체 범위**　기존 10~30행만 교체하고 앞뒤는 유지한다. [link44.h 반영 후 10~37행](../../../03_Firmware/shared/link44.h#L10-L37)

```c
/* DS1 is an output-inhibited line protocol. Never pass a label to motor dispatch.
 * Only these two C-43 vectors are identifiers, never PWM setpoints. */
#if TMR_TRACK183_ENABLED
#define LINK44_ACTION_MAX TRK_LEN
#else
#define LINK44_ACTION_MAX 5U
#endif
enum { LINK44_SIZE = TMR_TRACK183_ENABLED ? 128 : 96, LINK44_LEASE = 300, LINK44_SPAN = 4096,
       /* Reserve base + 4095 for DISARM. */
       LINK44_COUNT = TMR_MANUAL_ENABLED ? LINK44_SPAN - 1 :
                      (TMR_DRIVE_LINK_ENABLED ? 96 : 45) };
typedef struct {
    uint32_t esp, stm, session, base, offer;
    char tag[15];
} link44_id_t;

static inline bool link44_tag(const char *tag)
{
#if TMR_TRACK183_ENABLED
    return trk_tag_valid(tag);
#elif TMR_AXIS_CONTROL_ENABLED
    return !strcmp(tag, TMR_AXIS_TAG);
#else
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
#endif
}

static inline int link44_format(const char *action, char *out, size_t size, const link44_id_t *id,
```

</details>

<a id="file5"></a>

## 5. STM32 · uart_mvp_protocol.c

### 5.1　handle_line

[uart_mvp_protocol.c 기존 2347~2354행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2347-L2354) · [uart_mvp_protocol.c 반영 후 2347~2354행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2347-L2354)

<details>
<summary>기존 코드</summary>

```c
#if TMR_K1_RUNTIME_ENABLED
#if TMR_SENSOR_LINK_BENCH_ENABLED
    const char *comma = memchr(line, ',', line_len);
    if (comma && (size_t)(comma - line) <= 5U &&
        line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, "," TMR_EXCHANGE ",", 5)) {
        link44_request(line, line_len, HAL_GetTick());
        return;
    }
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　수신한 한 줄을 해당 명령 처리기로 분기한다.

**연결**　UART 수집기가 전달하고 link44_request에서 길이와 내용을 재검사한다.

**변경**　기존 5자 한도는 TX1의 계획 전체를 가로막는다. 모드에 맞는 최대 길이만 사용하고 쉼표 다음 식별자 일치를 계속 요구한다.

**교체 범위**　기존 2347~2354행만 교체하고 앞뒤는 유지한다. [uart_mvp_protocol.c 반영 후 2347~2354행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2347-L2354)

```c
#if TMR_K1_RUNTIME_ENABLED
#if TMR_SENSOR_LINK_BENCH_ENABLED
    const char *comma = memchr(line, ',', line_len);
    if (comma && (size_t)(comma - line) <= LINK44_ACTION_MAX &&
        line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, "," TMR_EXCHANGE ",", 5)) {
        link44_request(line, line_len, HAL_GetTick());
        return;
    }
```

</details>

<a id="file6"></a>

## 6. STM32 · ground179.inc

### 6.1　g179_observe · 출력 계산

[ground179.inc 기존 169~177행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L169-L177) · [ground179.inc 반영 후 176~189행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L176-L189)

<details>
<summary>기존 코드</summary>

```c
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
#endif
    if (pending_irq) return NULL;
#if TMR_GROUND180_ENABLED
    if (run) {
        const char *fault = g180_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND179_ENABLED
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　표본 검사를 통과한 축의 다음 설정을 계산한다.

**연결**　DMA 경계 대기가 끝난 뒤 trk_update를 호출하고 오류 이름을 상위로 반환한다.

**변경**　공통 시간·속도 검사를 유지하며 수동 저속에 따른 종료와 PI의 피드백 상실을 서로 구분한다.

**교체 범위**　기존 169~177행만 교체하고 앞뒤는 유지한다. [ground179.inc 반영 후 176~189행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L176-L189)

```c
    if (pos[0] >= pos[1] + G179_SKEW || pos[1] >= pos[0] + G179_SKEW) return "skew";
#endif
    if (pending_irq) return NULL;
#if TMR_TRACK183_ENABLED
    if (run) {
        const char *failure=trk_update(now,window,dt);
        if (failure) return failure;
    }
#elif TMR_GROUND180_ENABLED
    if (run) {
        const char *fault = g180_observe(e.sample_ms, now);
        if (fault) return fault;
    }
#elif TMR_GROUND179_ENABLED
```

</details>

### 6.2　g179_observe · 정지 축

[ground179.inc 기존 125~130행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L125-L130) · [ground179.inc 반영 후 127~137행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L127-L137)

<details>
<summary>기존 코드</summary>

```c
#endif
#if TMR_AIR182_ENABLED
    /* With the chassis lifted, the unpowered left track must stay still. */
    if (raw[0] != origin[0] || cps[0]) return "idle_moved";
#endif
    if (pending_irq) {
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　현재 위치를 명령 시작점과 대조한다.

**연결**　air48_guard가 엔코더를 전달하고 실패 이유는 air48_trip으로 연결된다.

**변경**　AIR182는 왼쪽만 비활성이었다. 공중에서는 X로 설정한 축의 움직임을 감시한다. 지면에서 끌리는 축은 기록하며 양쪽 절대 속도와 변위 제한은 유지한다.

**교체 범위**　기존 125~130행만 교체하고 앞뒤는 유지한다. [ground179.inc 반영 후 127~137행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L127-L137)

```c
#endif
#if TMR_TRACK183_ENABLED
    if (run && trk.plan.text[1]=='A') {
        for (unsigned i=0;i<2;++i)
            if (!trk.plan.sign[i] && (raw[i]!=origin[i] || cps[i])) return "idle_moved";
    }
#elif TMR_AIR182_ENABLED
    /* With the chassis lifted, the unpowered left track must stay still. */
    if (raw[0] != origin[0] || cps[0]) return "idle_moved";
#endif
    if (pending_irq) {
```

</details>

### 6.3　통합 제어 함수 포함

[ground179.inc 기존 29~34행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L29-L34) · [ground179.inc 반영 후 29~36행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L29-L36)

<details>
<summary>기존 코드</summary>

```c

#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#elif TMR_MANUAL_ENABLED
_Static_assert(G181_MAX * 10 <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE, "manual PWM cap");

```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　축 상태가 선언된 뒤 활성 제어 코드를 선택한다.

**연결**　uart_mvp_protocol.c가 air48.inc와 이 파일을 차례로 포함한다.

**변경**　새 코드가 기존 GD4의 고정 방향 산술과 함께 컴파일되지 않도록 전용 분기를 둔다.

**교체 범위**　기존 29~34행만 교체하고 앞뒤는 유지한다. [ground179.inc 반영 후 29~36행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L29-L36)

```c

#if TMR_GROUND180_ENABLED
#include "ground180.inc"
#elif TMR_TRACK183_ENABLED
#include "track183.inc"
#elif TMR_MANUAL_ENABLED
_Static_assert(G181_MAX * 10 <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE, "manual PWM cap");

```

</details>

<a id="file7"></a>

## 7. STM32 · track183.inc

### 7.1　trk_write · trk_keep · trk_initial · trk_regulate · trk_update · trk_write_ok · trk_log

기존 파일 없음 · [track183.inc 반영 후 1~130행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L1-L130)

<details>
<summary>기존 코드</summary>

신규 파일이다. 위의 연결 지점이 기존 동작을 보여 준다.

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　시험별 상태와 두 축의 제어, 출력 검증, 종료 기록을 관리한다.

**연결**　link44_request가 유지 요청을 받아 trk_keep로 확인한다. g179_observe에서 계산하고 air48_start에서 출력하며 air48_log가 종료를 가져간다.

**변경**　기존 우회전은 좌우가 묶이고 부호가 고정됐다. 좌우 부호와 크기를 분리하고 방향 핀은 ZERO부터 고정한다. PWM은 목표를 직접 쓰고 P와 PI는 속도 부호를 보정해 축별로 계산한다. 적분은 포화 방향으로 더 쌓지 않는다. 종료 시 원인과 양쪽 최종 출력을 보존한다.

**교체 범위**　새 파일 전체를 추가한다. [track183.inc 반영 후 1~130행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L1-L130)

```c
/* TX1 runs inside the guarded UART task. Only air48_start may apply PWM. */
static struct {
    track183_plan_t plan;
    bool configured, tracking;
    int integral[2];
} trk;

static unsigned trk_abs(int x) { return (unsigned)(x<0 ? -x : x); }

/* The SEL tag encodes both directions before ZERO. Keep those DIR pins
 * unchanged through live zero crossings so the other track never drops. */
static HAL_StatusTypeDef trk_write(int l, int r)
{
    return motor_output_set_raw(trk_abs(l),dry44.id.tag[6]=='R' ? GPIO_PIN_SET : GPIO_PIN_RESET,
                                trk_abs(r),dry44.id.tag[7]=='F' ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

/* KEEP includes the full configuration. Match its session and validate both
 * axes before accepting either. No queued relative steps, no hot reversal. */
static bool trk_keep(const char *line, size_t len, unsigned index)
{
    track183_plan_t p;
    if (len < TRK_LEN || !trk_decode(line, TRK_LEN, &p) ||
        !air48_match(p.text,line,len,&dry44.id,index,dry44.stamp,false)) return false;
    if (!trk.configured) {
        char tag[15];
        trk_tag(&p,tag);
        if (!trk_start_valid(&p) || air48.phase!=A48_REST || strcmp(tag,dry44.id.tag)) return false;
        trk.configured=true;
    } else if (strcmp(p.text,trk.plan.text)) {
        if (air48.phase!=A48_RUN || !trk.tracking || g179.pending ||
            !trk_change_ok(&trk.plan,&p)) return false;
    }
    trk.plan=p;
    return true;
}

static int trk_initial(unsigned i)
{
    const track183_plan_t *p=&trk.plan;
    return p->sign[i]*(int)(p->boost_ms ? p->launch[i] : p->goal[i]);
}

/* Same fixed-point units as g179_pi. Compute from a complete speed window,
 * without integrating at rest or against an output limit. */
static int trk_regulate(unsigned i, int cps, unsigned dt)
{
    const track183_plan_t *p=&trk.plan;
    const int err=(int)p->goal[i]-cps;
    const int ff=ground_base_milli((int)p->goal[i]);
    const int cap=(int)p->cap[i]*1000000;
    const int base=(ff+(int)p->kp*err)*1000;
    if (p->mode=='I') {
        int sum=trk.integral[i]+(int)p->ki*err*(int)dt;
        const int high=p->goal[i]==400 ? 12000000 : 10000000;
        if (sum>high) sum=high;
        if (sum< -10000000) sum= -10000000;
        if (!((err>0 && base+sum>=cap) || (err<0 && base+sum<500000)))
            trk.integral[i]=sum;
    }
    const int command=base+trk.integral[i];
    if (command<500000) return 0;
    return command>=cap ? (int)p->cap[i] : (command+500000)/1000000;
}

static const char *trk_update(uint32_t now, bool window, uint32_t dt)
{
    const track183_plan_t *p=&trk.plan;
    const uint32_t age=now-air48.on;
    if (p->seconds && age>=1000U*p->seconds) return "time";
    if (g179.pending) {
        if (now-g179.pending_ms>=20U) return "apply_late";
        return NULL;
    }
    if (age<p->boost_ms) return NULL;
    int next[2]={0,0};
    bool ready=true;
    if (p->mode=='U') {
        for (unsigned i=0;i<2;++i) next[i]=p->sign[i]*(int)p->goal[i];
    } else if (!window || age<dt) {
        /* Never integrate a partial window. The steady-state cap applies
         * from the end of boost even when the next window is not due yet. */
        if (trk.tracking) return NULL;
        if (age>=p->boost_ms+120U) return "speed_age";
        for (unsigned i=0;i<2;++i) {
            unsigned pm=p->cap[i]<p->launch[i] ? p->cap[i] : p->launch[i];
            next[i]=p->sign[i]*(int)pm;
        }
        ready=false;
    } else {
        for (unsigned i=0;i<2;++i) {
            if (!p->sign[i]) continue;
            int cps=(i ? s_right_cps : s_left_cps)*p->sign[i];
            if (cps<=0) return "feedback";
            int pm=trk_regulate(i,cps,dt);
            if (!pm) return "pi_low";
            next[i]=p->sign[i]*pm;
        }
    }
    trk.tracking=ready;
    for (unsigned i=0;i<2;++i) {
        g179.axis[i].next=next[i];
        if (next[i]!=g179.axis[i].applied) g179.pending=true;
    }
    if (g179.pending) g179.pending_ms=now;
    return NULL;
}

static bool trk_write_ok(int left, int right)
{
    const int pm[]={left,right};
    if (!trk.configured || (!left && !right)) return false;
    for (unsigned i=0;i<2;++i) {
        if (pm[i] && pm[i]*trk.plan.sign[i]<=0) return false;
        if (trk_abs(pm[i])>(trk.tracking ? trk.plan.cap[i] :
                trk.plan.boost_ms ? trk.plan.launch[i] : trk.plan.cap[i])) return false;
    }
    return true;
}

static int trk_log(char *dst, unsigned size)
{
    return snprintf(dst,size,
        "TRK183,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "changes=%u,l=%d,r=%d,dl=%ld,dr=%ld\r\n",
        (unsigned long)dry44.id.base,air48.end_phase,(unsigned long)air48.on,
        (unsigned long)air48.off,(unsigned long)air48.end_ms,air48.reason,
        g179.updates,g179.axis[0].applied,g179.axis[1].applied,
        (long)g179.axis[0].progress,-(long)g179.axis[1].progress);
}
```

</details>

<a id="file8"></a>

## 8. STM32 · air48.inc

### 8.1　link44_request · ZERO

[air48.inc 기존 544~553행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L544-L553) · [air48.inc 반영 후 593~604행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L593-L604)

<details>
<summary>기존 코드</summary>

```c
    } else if (index == 2U) {
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) goto reject;
#if TMR_AXIS_CONTROL_ENABLED
        /* Left forward and right reverse both use RESET. Settle at zero. */
        motor_output_stop_all();
        if (!air48_pwm(0, 0)) goto reject;
#else
        if (motor_output_set_signed(0, 0) != HAL_OK) goto reject;
#endif
        air48.phase = A48_ZERO;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　전기적 출력이 0일 때 방향을 준비한다.

**연결**　ARM 표본을 대조한 뒤 ZERO에서 trk_write를 호출한다.

**변경**　모든 방향이 RESET 두 개로 표현되지는 않는다. 좌측 후진과 우측 전진은 SET으로 두고 두 CCR이 0인지 확인한다.

**교체 범위**　기존 544~553행만 교체하고 앞뒤는 유지한다. [air48.inc 반영 후 593~604행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L593-L604)

```c
    } else if (index == 2U) {
        if (!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) goto reject;
#if TMR_TRACK183_ENABLED
        if (trk_write(0,0)!=HAL_OK || !air48_pwm(0,0)) goto reject;
#elif TMR_AXIS_CONTROL_ENABLED
        /* Left forward and right reverse both use RESET. Settle at zero. */
        motor_output_stop_all();
        if (!air48_pwm(0, 0)) goto reject;
#else
        if (motor_output_set_signed(0, 0) != HAL_OK) goto reject;
#endif
        air48.phase = A48_ZERO;
```

</details>

### 8.2　link44_request · 요청과 시험 상태

[air48.inc 기존 495~522행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L495-L522) · [air48.inc 반영 후 529~571행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L529-L571)

<details>
<summary>기존 코드</summary>

```c
        if (why) {
            air67_decline(line, len, rx, now, why);
            goto reject;
        }
        dry44.id = id;
        dry44.stamp = m->ms;
    } else if (dry44.pending || air48.phase == A48_DONE) goto reject;
    unsigned index = dry44.index;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE) goto reject;
    const char *action = NULL;
#if TMR_MANUAL_ENABLED
    if (index >= 4U) {
        if (!g181_keep(line, len, index)) goto reject;
        action = g179.reply;
    } else if (!link44_match(line, len, &dry44.id, index, dry44.stamp, false)) goto reject;
#else
    const bool confirm = air48.offered && !air48.confirmed;
    if (!air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false))
        goto reject;
#endif
    if (!index) {
        dry44.bound_esp = dry44.id.esp;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
#if TMR_AXIS_CONTROL_ENABLED
        memset(&g179, 0, sizeof g179);
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　요청의 다음 순번과 동작을 확인하고 세션별 상태를 준비한다.

**연결**　최초 선택에서 trk와 순번을 초기화한다. 이후 trk_keep가 검사한 동작만 ECHO로 돌려준다.

**변경**　이전 목표, 적분, 시간, 순번이 새 시험에 남지 않도록 한다. 선택 태그와 불일치하는 최초 유지 요청은 출력 전에 거부한다.

**교체 범위**　기존 495~522행만 교체하고 앞뒤는 유지한다. [air48.inc 반영 후 529~571행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L529-L571)

```c
        if (why) {
            air67_decline(line, len, rx, now, why);
            goto reject;
        }
#if TMR_TRACK183_ENABLED
        dry44.index=0;
#endif
        dry44.id = id;
        dry44.stamp = m->ms;
    } else if (dry44.pending || air48.phase == A48_DONE) goto reject;
    unsigned index = dry44.index;
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE) goto reject;
    const char *action = NULL;
#if TMR_MANUAL_ENABLED
    if (index >= 4U) {
#if TMR_TRACK183_ENABLED
        if (!trk_keep(line,len,index)) goto reject;
        action=trk.plan.text;
#else
        if (!g181_keep(line, len, index)) goto reject;
        action = g179.reply;
#endif
    } else if (!link44_match(line, len, &dry44.id, index, dry44.stamp, false)) goto reject;
#else
    const bool confirm = air48.offered && !air48.confirmed;
    if (!air48_match(confirm ? "REST" : NULL, line, len, &dry44.id, index, dry44.stamp, false))
        goto reject;
#endif
    if (!index) {
#if TMR_TRACK183_ENABLED
        memset(&trk,0,sizeof trk);
        air48.on=air48.off=0;
        dry44.last_session=dry44.id.session;
        dry44.last_offer=dry44.id.offer;
        dry44.last_seq=dry44.id.base+LINK44_SPAN-1U;
#endif
        dry44.bound_esp = dry44.id.esp;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
#if TMR_AXIS_CONTROL_ENABLED
        memset(&g179, 0, sizeof g179);
```

</details>

### 8.3　link44_request · 재선택

[air48.inc 기존 473~485행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L473-L485) · [air48.inc 반영 후 499~519행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L499-L519)

<details>
<summary>기존 코드</summary>

```c
    if (initial) {
        link44_id_t id = {.esp=m->esp, .stm=m->stm, .offer=m->round};
        if (dry44.pending) why = "pending";
        else if (dry44.bound_esp) why = "bound";
        else if (len != 85U || memcmp(line, "SEL," TMR_EXCHANGE ",", 8)) goto reject;
        else if (pair41.pending) why = "pair_pending";
        else if (!m->esp || !m->round) why = "no_pair";
        else if (now - m->ms >= SENSOR41_WAIT) why = "expired";
        else if (!link44_hex(line + 26, &id.session) ||
                 !link44_hex(line + 35, &id.base)) goto reject;
        else if (id.base <= s_last_seq) why = "sequence";
        else {
            memcpy(id.tag, line + 53, 14);
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　새 선택의 세션, 기동 번호와 순번을 검증한다.

**연결**　ESP32가 새 웹 세션에서 보낸 SEL과 직전 DISARM 번호를 비교한다.

**변경**　기존에는 한 번 사용하면 계속 bound가 됐다. 같은 ESP 기동, 이전 종료 번호와 일치, 직전 로그 소비, 더 큰 세션·공지·명령 번호를 모두 요구한다.

**교체 범위**　기존 473~485행만 교체하고 앞뒤는 유지한다. [air48.inc 반영 후 499~519행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L499-L519)

```c
    if (initial) {
        link44_id_t id = {.esp=m->esp, .stm=m->stm, .offer=m->round};
        if (dry44.pending) why = "pending";
#if TMR_TRACK183_ENABLED
        else if (dry44.bound_esp && (dry44.bound_esp!=m->esp ||
                 s_last_seq!=dry44.last_seq || air48.log_pending)) why="bound";
#else
        else if (dry44.bound_esp) why = "bound";
#endif
        else if (len != 85U || memcmp(line, "SEL," TMR_EXCHANGE ",", 8)) goto reject;
        else if (pair41.pending) why = "pair_pending";
        else if (!m->esp || !m->round) why = "no_pair";
        else if (now - m->ms >= SENSOR41_WAIT) why = "expired";
        else if (!link44_hex(line + 26, &id.session) ||
                 !link44_hex(line + 35, &id.base)) goto reject;
#if TMR_TRACK183_ENABLED
        else if (id.session<=dry44.last_session || id.offer<=dry44.last_offer) why="order";
#endif
        else if (id.base <= s_last_seq) why = "sequence";
        else {
            memcpy(id.tag, line + 53, 14);
```

</details>

### 8.4　air48_start · 최초 출력

[air48.inc 기존 421~442행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L421-L442) · [air48.inc 반영 후 438~468행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L438-L468)

<details>
<summary>기존 코드</summary>

```c
#if TMR_AXIS_CONTROL_ENABLED
    g179.window = air48.left_ms;
    const int l = TMR_AIR182_ENABLED ? 0 : G179_START, r = -G179_START;
    g179.axis[0].applied = l;
    g179.axis[1].applied = -r;
#else
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    const int l = left ? pm : 0, r = left ? 0 : pm;
#endif
#if TMR_GROUND180_ENABLED
    g180_begin(now);
#endif
    air48.on = now;
    air48.phase = A48_RUN;
    air48.baseline = air48.prev;
    if (motor_output_set_signed(l, r) != HAL_OK ||
        ring_buffer_available(&s_rx_rb)) {
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　정지 관찰을 마친 뒤 첫 출력을 적용한다.

**연결**　trk_initial이 축별 값을 선택하고 trk_write_ok가 검증한다.

**변경**　기존 기동값 한 쌍을 계획에 따라 선택한다. 기동 시간 0인 PWM은 유지값으로 시작한다. TIMER와 대조할 상태에도 실제 부호를 저장한다.

**교체 범위**　기존 421~442행만 교체하고 앞뒤는 유지한다. [air48.inc 반영 후 438~468행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L438-L468)

```c
#if TMR_AXIS_CONTROL_ENABLED
    g179.window = air48.left_ms;
#if TMR_TRACK183_ENABLED
    const int l = trk_initial(0), r = trk_initial(1);
    if (!trk_write_ok(l,r)) { air48_trip("track_start"); return; }
#else
    const int l = TMR_AIR182_ENABLED ? 0 : G179_START, r = -G179_START;
#endif
    g179.axis[0].applied = l;
    g179.axis[1].applied = TMR_TRACK183_ENABLED ? r : -r;
#else
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    const int l = left ? pm : 0, r = left ? 0 : pm;
#endif
#if TMR_GROUND180_ENABLED
    g180_begin(now);
#endif
    air48.on = now;
    air48.phase = A48_RUN;
    air48.baseline = air48.prev;
#if TMR_TRACK183_ENABLED
    const HAL_StatusTypeDef started=trk_write(l,r);
#else
    const HAL_StatusTypeDef started=motor_output_set_signed(l,r);
#endif
    if (started != HAL_OK || ring_buffer_available(&s_rx_rb)) {
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
```

</details>

### 8.5　air48_start · 유지 출력 쓰기

[air48.inc 기존 369~380행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L369-L380) · [air48.inc 반영 후 384~397행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L384-L397)

<details>
<summary>기존 코드</summary>

```c
#if TMR_GROUND180_ENABLED
        /* Preserve the two DIR levels established for the pivot. Signed
         * right zero would select forward and interrupt both channels. */
        HAL_StatusTypeDef status = motor_output_set_raw((uint16_t)l, GPIO_PIN_RESET,
                                                        (uint16_t)r, GPIO_PIN_RESET);
#else
        HAL_StatusTypeDef status = motor_output_set_signed(l, -r);
#endif
        if (status != HAL_OK || ring_buffer_available(&s_rx_rb)) {
            air48_trip("write");
            return;
        }
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　검사된 두 출력값을 타이머에 적용한다.

**연결**　trk_write가 motor_output_set_raw로 크기와 고정된 두 방향을 전달한다.

**변경**　후진 축을 0%로 내릴 때 signed 함수는 DIR을 바꾸며 양쪽 PWM을 잠시 차단한다. 선택 당시 DIR을 유지해 다른 축의 출력을 보존한다.

**교체 범위**　기존 369~380행만 교체하고 앞뒤는 유지한다. [air48.inc 반영 후 384~397행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L384-L397)

```c
#if TMR_GROUND180_ENABLED
        /* Preserve the two DIR levels established for the pivot. Signed
         * right zero would select forward and interrupt both channels. */
        HAL_StatusTypeDef status = motor_output_set_raw((uint16_t)l, GPIO_PIN_RESET,
                                                        (uint16_t)r, GPIO_PIN_RESET);
#elif TMR_TRACK183_ENABLED
        HAL_StatusTypeDef status = trk_write(l,r);
#else
        HAL_StatusTypeDef status = motor_output_set_signed(l, -r);
#endif
        if (status != HAL_OK || ring_buffer_available(&s_rx_rb)) {
            air48_trip("write");
            return;
        }
```

</details>

### 8.6　air48_start · 갱신 직전

[air48.inc 기존 343~353행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L343-L353) · [air48.inc 반영 후 352~368행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L352-L368)

<details>
<summary>기존 코드</summary>

```c
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_MANUAL_ENABLED
        const int change = r - g179.axis[1].applied;
        if (at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            l != manual_left_pm(r) || r < G181_MIN * 10 || r > G181_MAX * 10 ||
            (change != 10 && change != -10)) {
            air48_trip("manual_write");
            return;
        }
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　다음 듀티를 하드웨어에 쓰기 직전에 다시 검사한다.

**연결**　g179.pending이 참일 때 최신 명령, 센서 시각과 trk_write_ok를 확인한다.

**변경**　좌우 독립 제어에는 단일 1%p 차이 검사가 맞지 않는다. 변경 폭은 수신 시 검사하고 쓰기 직전에는 지연·방향·출력 한도를 확인한다.

**교체 범위**　기존 343~353행만 교체하고 앞뒤는 유지한다. [air48.inc 반영 후 352~368행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L352-L368)

```c
        if (s_line_len || ring_buffer_available(&s_rx_rb)) return;
        int l = g179.axis[0].next, r = g179.axis[1].next;
        const uint32_t at = HAL_GetTick();
#if TMR_TRACK183_ENABLED
        if (at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            at - g179.pending_ms >= 20U || !trk_write_ok(l,r)) {
            air48_trip("track_write");
            return;
        }
#elif TMR_MANUAL_ENABLED
        const int change = r - g179.axis[1].applied;
        if (at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||
            l != manual_left_pm(r) || r < G181_MIN * 10 || r > G181_MAX * 10 ||
            (change != 10 && change != -10)) {
            air48_trip("manual_write");
            return;
        }
```

</details>

### 8.7　air48_guard

[air48.inc 기존 180~191행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L180-L191) · [air48.inc 반영 후 182~200행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L182-L200)

<details>
<summary>기존 코드</summary>

```c
    const bool run = active && air48.phase == A48_RUN;
    const int l = run ? g179.axis[0].applied : 0;
#if TMR_AIR182_ENABLED
    if (l) return "output";
#endif
    const int r = run ? -g179.axis[1].applied : 0;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm((unsigned)l, (unsigned)-r)) return "output";
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    return g179_observe(e, now, pending);
#else
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　계획된 출력과 소프트웨어 출력 및 타이머 비교값을 확인한다.

**연결**　서비스 루프에서 motor_output_get_applied와 air48_pwm을 호출한 뒤 엔코더 검사로 넘어간다.

**변경**　오른쪽을 항상 음수로 해석하던 계산을 바꾼다. 출력은 부호까지, CCR은 절댓값 기준으로 두 축 모두 일치해야 한다.

**교체 범위**　기존 180~191행만 교체하고 앞뒤는 유지한다. [air48.inc 반영 후 182~200행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L182-L200)

```c
    const bool run = active && air48.phase == A48_RUN;
    const int l = run ? g179.axis[0].applied : 0;
#if TMR_AIR182_ENABLED
    if (l) return "output";
#endif
#if TMR_TRACK183_ENABLED
    const int r = run ? g179.axis[1].applied : 0;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm(trk_abs(l),trk_abs(r))) return "output";
#else
    const int r = run ? -g179.axis[1].applied : 0;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm((unsigned)l, (unsigned)-r)) return "output";
#endif
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    return g179_observe(e, now, pending);
#else
```

</details>

### 8.8　air48_log

[air48.inc 기존 63~72행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L63-L72) · [air48.inc 반영 후 63~74행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L63-L74)

<details>
<summary>기존 코드</summary>

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
#if TMR_MANUAL_ENABLED
    return g181_log(dst, size);
#elif TMR_GROUND180_ENABLED
    return g180_log(dst, size);
#elif TMR_GROUND179_ENABLED
    return snprintf(dst, size,
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　대기 중인 진단 기록 한 줄을 꺼낸다.

**연결**　main.c에서 USB 송신 버퍼를 전달한다.

**변경**　기존 단일 듀티 로그는 독립 방향과 크기를 담지 못한다. TRK183에서는 trk_log가 두 부호를 모두 남긴다.

**교체 범위**　기존 63~72행만 교체하고 앞뒤는 유지한다. [air48.inc 반영 후 63~74행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L63-L74)

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
#if TMR_TRACK183_ENABLED
    return trk_log(dst, size);
#elif TMR_MANUAL_ENABLED
    return g181_log(dst, size);
#elif TMR_GROUND180_ENABLED
    return g180_log(dst, size);
#elif TMR_GROUND179_ENABLED
    return snprintf(dst, size,
```

</details>

<a id="file9"></a>

## 9. ESP32 · wifi_control_executor.h

### 9.1　WIFI_CONTROL_UART_FRAME_SIZE

[wifi_control_executor.h 기존 5~10행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_control_executor.h#L5-L10) · [wifi_control_executor.h 반영 후 5~14행](../../../03_Firmware/esp32_wifi_link/main/wifi_control_executor.h#L5-L14)

<details>
<summary>기존 코드</summary>

```c
#include "wifi_control_ticket.h"

#define WIFI_CONTROL_UART_FRAME_SIZE 96U
/* ASCII CAN + LF: discard the pending STM line before a new stop command. */
#define WIFI_CONTROL_UART_CANCEL "\x18\n"

```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　UART 전송에 필요한 공간을 정한다.

**연결**　ESP32 송신 버퍼와 link44.inc 크기 검사가 사용한다.

**변경**　긴 TX1 회신을 수용하도록 통합판만 128바이트로 둔다.

**교체 범위**　기존 5~10행만 교체하고 앞뒤는 유지한다. [wifi_control_executor.h 반영 후 5~14행](../../../03_Firmware/esp32_wifi_link/main/wifi_control_executor.h#L5-L14)

```c
#include "wifi_control_ticket.h"

#if defined(TMR_TRACK183_ENABLED) && TMR_TRACK183_ENABLED
#define WIFI_CONTROL_UART_FRAME_SIZE 128U
#else
#define WIFI_CONTROL_UART_FRAME_SIZE 96U
#endif
/* ASCII CAN + LF: discard the pending STM line before a new stop command. */
#define WIFI_CONTROL_UART_CANCEL "\x18\n"

```

</details>

<a id="file10"></a>

## 10. ESP32 · bench_plan.h

### 10.1　dp_plan_t

[bench_plan.h 기존 18~28행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_plan.h#L18-L28) · [bench_plan.h 반영 후 19~32행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_plan.h#L19-L32)

<details>
<summary>기존 코드</summary>

```c
typedef struct {
    dp_mode_t mode;
    dp_target_t target;
    int direction;
    uint16_t low, high, step; /* 1 = 0.1 percentage point */
    ground_profile_t ground;
    char ctl;
    unsigned track_pair;
    motor_bench_t air;
} dp_plan_t;

```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　요청에 속한 제어 설정을 보관한다.

**연결**　파서가 구성하고 preview_owner와 UART 송신기가 읽는다.

**변경**　고정 시험의 air 태그만으로 좌우 목표와 게인을 보관할 수 없어 새 빌드에만 계획 전체를 추가한다.

**교체 범위**　기존 18~28행만 교체하고 앞뒤는 유지한다. [bench_plan.h 반영 후 19~32행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_plan.h#L19-L32)

```c
typedef struct {
    dp_mode_t mode;
    dp_target_t target;
    int direction;
    uint16_t low, high, step; /* 1 = 0.1 percentage point */
    ground_profile_t ground;
    char ctl;
    unsigned track_pair;
    motor_bench_t air;
#if TMR_TRACK183_ENABLED
    track183_plan_t track;
#endif
} dp_plan_t;

```

</details>

### 10.2　공통 계획 타입 의존성

[bench_plan.h 기존 1~7행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_plan.h#L1-L7) · [bench_plan.h 반영 후 1~8행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_plan.h#L1-L8)

<details>
<summary>기존 코드</summary>

```c
#ifndef TMR_BENCH_PLAN_H
#define TMR_BENCH_PLAN_H

#include "../../../shared/ground_pi.h"
#include "../../../shared/motor_bench.h"
#include "../../../shared/speed_modes.h"

```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　계획 선언이 참조할 모드와 타입을 제공한다.

**연결**　ESP32의 dp_plan_t에서 공통 track183_plan_t가 필요하다.

**변경**　다른 헤더의 포함 순서에 의존하지 않도록 air48.h를 먼저 읽는다.

**교체 범위**　기존 1~7행만 교체하고 앞뒤는 유지한다. [bench_plan.h 반영 후 1~8행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_plan.h#L1-L8)

```c
#ifndef TMR_BENCH_PLAN_H
#define TMR_BENCH_PLAN_H

#include "../../../shared/air48.h"
#include "../../../shared/ground_pi.h"
#include "../../../shared/motor_bench.h"
#include "../../../shared/speed_modes.h"

```

</details>

<a id="file11"></a>

## 11. ESP32 · bench_ws_parser.inc

### 11.1　parse_bench_ws_message · HOLD

[bench_ws_parser.inc 기존 114~123행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L114-L123) · [bench_ws_parser.inc 반영 후 122~137행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L122-L137)

<details>
<summary>기존 코드</summary>

```c
    } else if (!take_u32_field(&cursor, ",sel=", &msg.selection) || !msg.selection) {
        return false;
    }
#if TMR_MANUAL_ENABLED
    if (msg.op == PV_HOLD && (!take_u32_field(&cursor, ",pct=", &msg.pct) ||
        msg.pct < G181_MIN || msg.pct > G181_MAX)) return false;
#endif
    if (*cursor) return false;
    *out = msg;
    return true;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　유지 요청에서 계획을 읽는다.

**연결**　선택 번호와 유효한 티켓을 받은 뒤 공통 계획 검사로 넘긴다.

**변경**　증감 명령이 누락될 때 값이 엇갈리지 않도록 매번 절대 목표를 전달한다.

**교체 범위**　기존 114~123행만 교체하고 앞뒤는 유지한다. [bench_ws_parser.inc 반영 후 122~137행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L122-L137)

```c
    } else if (!take_u32_field(&cursor, ",sel=", &msg.selection) || !msg.selection) {
        return false;
    }
#if TMR_TRACK183_ENABLED
    if (msg.op == PV_HOLD) {
        if (!take_literal(&cursor,",v=") ||
            !trk_decode(cursor,strlen(cursor),&msg.plan.track)) return false;
        cursor+=TRK_LEN;
    }
#elif TMR_MANUAL_ENABLED
    if (msg.op == PV_HOLD && (!take_u32_field(&cursor, ",pct=", &msg.pct) ||
        msg.pct < G181_MIN || msg.pct > G181_MAX)) return false;
#endif
    if (*cursor) return false;
    *out = msg;
    return true;
```

</details>

### 11.2　parse_bench_ws_message · RUN

[bench_ws_parser.inc 기존 91~105행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L91-L105) · [bench_ws_parser.inc 반영 후 91~113행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L91-L113)

<details>
<summary>기존 코드</summary>

```c
    if (msg.op != PV_RELEASE &&
        (!take_u32_field(&cursor, ",k=", &msg.ticket) || !msg.ticket)) return false;
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
#if TMR_AXIS_CONTROL_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor, ",p=") || !link44_tag(cursor)) return false;
        msg.plan.target = TMR_AIR182_ENABLED ? DP_RIGHT : DP_BOTH;
        memcpy(msg.plan.air.tag, TMR_AXIS_TAG, sizeof TMR_AXIS_TAG);
        cursor += sizeof TMR_AXIS_TAG - 1U;
#else
        if (air || msg.op == PV_LINK) {
            if (msg.op == PV_LINK && (strncmp(cursor, ",p=", 3) || !link44_tag(cursor + 3)))
                return false;
            motor_bench_t p;
            if (!take_literal(&cursor,",p=") || strlen(cursor)!=MOTOR_BENCH_TAG_LEN ||
                !motor_bench_decode(cursor,&p)) return false;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　웹의 첫 시험 선택을 검증하고 대상 축을 정한다.

**연결**　TX1_RUN의 v를 trk_decode로 읽어 선택 태그와 DP_LEFT·RIGHT·BOTH를 만든다.

**변경**　고정 태그를 복사하던 방식으로는 방향과 게인을 전달할 수 없다. 손상된 계획이나 기동 중 0인 활성 목표를 거부한다.

**교체 범위**　기존 91~105행만 교체하고 앞뒤는 유지한다. [bench_ws_parser.inc 반영 후 91~113행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L91-L113)

```c
    if (msg.op != PV_RELEASE &&
        (!take_u32_field(&cursor, ",k=", &msg.ticket) || !msg.ticket)) return false;
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
#if TMR_TRACK183_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor,",v=") ||
            !trk_decode(cursor,strlen(cursor),&msg.plan.track)) return false;
        if (!trk_start_valid(&msg.plan.track)) return false;
        trk_tag(&msg.plan.track,msg.plan.air.tag);
        msg.plan.target = !msg.plan.track.sign[0] ? DP_RIGHT :
                          !msg.plan.track.sign[1] ? DP_LEFT : DP_BOTH;
        cursor+=TRK_LEN;
#elif TMR_AXIS_CONTROL_ENABLED
        if (msg.op != PV_LINK || !take_literal(&cursor, ",p=") || !link44_tag(cursor)) return false;
        msg.plan.target = TMR_AIR182_ENABLED ? DP_RIGHT : DP_BOTH;
        memcpy(msg.plan.air.tag, TMR_AXIS_TAG, sizeof TMR_AXIS_TAG);
        cursor += sizeof TMR_AXIS_TAG - 1U;
#else
        if (air || msg.op == PV_LINK) {
            if (msg.op == PV_LINK && (strncmp(cursor, ",p=", 3) || !link44_tag(cursor + 3)))
                return false;
            motor_bench_t p;
            if (!take_literal(&cursor,",p=") || strlen(cursor)!=MOTOR_BENCH_TAG_LEN ||
                !motor_bench_decode(cursor,&p)) return false;
```

</details>

### 11.3　pv_message_t

[bench_ws_parser.inc 기존 4~12행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L4-L12) · [bench_ws_parser.inc 반영 후 4~12행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L4-L12)

<details>
<summary>기존 코드</summary>

```c
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE, PV_LINK } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
#if TMR_MANUAL_ENABLED
    uint32_t pct;
#endif
    dp_plan_t plan;
} pv_message_t;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　웹 요청을 파싱한 결과를 정의한다.

**연결**　parse_bench_ws_message가 채우고 pv_admit_locked가 검증한다.

**변경**　구형의 단일 pct 대신 plan.track 안의 목표값을 사용한다.

**교체 범위**　기존 4~12행만 교체하고 앞뒤는 유지한다. [bench_ws_parser.inc 반영 후 4~12행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L4-L12)

```c
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE, PV_LINK } pv_op_t;
typedef struct {
    pv_op_t op;
    uint32_t boot, session, request, ticket, selection;
#if TMR_MANUAL_ENABLED && !TMR_TRACK183_ENABLED
    uint32_t pct;
#endif
    dp_plan_t plan;
} pv_message_t;
```

</details>

<a id="file12"></a>

## 12. ESP32 · bench_owner.inc

### 12.1　pv_admit_locked

[bench_owner.inc 기존 229~246행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L229-L246) · [bench_owner.inc 반영 후 231~257행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L231-L257)

<details>
<summary>기존 코드</summary>

```c
    if (msg->plan.track_pair != preview_owner.plan.track_pair) return false;
#if TMR_MANUAL_ENABLED
    /* A new click is valid only after TEL has shown the previous setting.
     * Never accumulate a sequence of increases while the operator waits. */
    if (msg->pct != preview_owner.manual_pct) {
        const int pm = (int)preview_owner.manual_pct * 10;
        if (msg->pct + 1U < preview_owner.manual_pct || msg->pct > preview_owner.manual_pct + 1U ||
            s_stm_telemetry.left_pwm != manual_left_pm(pm) || s_stm_telemetry.right_pwm != -pm ||
            !dry44_inputs_locked(wifi_control_now())) return false;
    }
#endif
    if (!preview_hold_locked(session, msg->boot, msg->session, msg->selection, msg->request))
        return false;
#if TMR_MANUAL_ENABLED
    preview_owner.manual_pct = msg->pct;
#endif
    return true;
}
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　소유 세션의 유효한 HOLD만 적용한다.

**연결**　표본과 입력 권한, 기존 계획을 비교한 뒤 preview_hold_locked가 입력 유효 시간을 갱신한다.

**변경**　이미 적용된 설정에서만 한 단계를 허용한다. 제어 방식이나 방향의 변경은 거부하고 변경 직후 다음 조절을 잠근다.

**교체 범위**　기존 229~246행만 교체하고 앞뒤는 유지한다. [bench_owner.inc 반영 후 231~257행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L231-L257)

```c
    if (msg->plan.track_pair != preview_owner.plan.track_pair) return false;
#if TMR_TRACK183_ENABLED
    const bool changed=strcmp(preview_owner.plan.track.text,msg->plan.track.text)!=0;
    if (changed && (!preview_owner.adjustable || !dry44_inputs_locked(wifi_control_now()) ||
                    !trk_change_ok(&preview_owner.plan.track,&msg->plan.track))) return false;
#elif TMR_MANUAL_ENABLED
    /* A new click is valid only after TEL has shown the previous setting.
     * Never accumulate a sequence of increases while the operator waits. */
    if (msg->pct != preview_owner.manual_pct) {
        const int pm = (int)preview_owner.manual_pct * 10;
        if (msg->pct + 1U < preview_owner.manual_pct || msg->pct > preview_owner.manual_pct + 1U ||
            s_stm_telemetry.left_pwm != manual_left_pm(pm) || s_stm_telemetry.right_pwm != -pm ||
            !dry44_inputs_locked(wifi_control_now())) return false;
    }
#endif
    if (!preview_hold_locked(session, msg->boot, msg->session, msg->selection, msg->request))
        return false;
#if TMR_TRACK183_ENABLED
    if (changed) {
        preview_owner.plan.track=msg->plan.track;
        preview_owner.adjustable=false;
    }
#elif TMR_MANUAL_ENABLED
    preview_owner.manual_pct = msg->pct;
#endif
    return true;
}
```

</details>

### 12.2　preview_queue_locked

[bench_owner.inc 기존 100~109행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L100-L109) · [bench_owner.inc 반영 후 102~111행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L102-L111)

<details>
<summary>기존 코드</summary>

```c
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.dry44 = diagnostic;
#if TMR_MANUAL_ENABLED
    preview_owner.manual_pct = G181_MIN;
#endif
    preview_owner.plan = plan;
    preview_owner.boot = boot;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　새 선택을 소유 세션에 귀속한다.

**연결**　웹 수신기에서 승인하면 UART 시험 작업이 소비한다.

**변경**　기존 수동판의 12% 초기화를 통합판에 적용하지 않는다.

**교체 범위**　기존 100~109행만 교체하고 앞뒤는 유지한다. [bench_owner.inc 반영 후 102~111행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L102-L111)

```c
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.dry44 = diagnostic;
#if TMR_MANUAL_ENABLED && !TMR_TRACK183_ENABLED
    preview_owner.manual_pct = G181_MIN;
#endif
    preview_owner.plan = plan;
    preview_owner.boot = boot;
```

</details>

### 12.3　preview_owner

[bench_owner.inc 기존 7~15행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L7-L15) · [bench_owner.inc 반영 후 7~17행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L7-L17)

<details>
<summary>기존 코드</summary>

```c
    bool used, pending, live, stop_requested, finished, retired;
    bool dry44;
    unsigned echoes;
#if TMR_MANUAL_ENABLED
    unsigned manual_pct;
#endif
    const char *loss;
} preview_owner;

```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　시험 소유 세션과 입력 가능 여부를 보관한다.

**연결**　TEL과 ECHO를 대조한 뒤 브라우저와 pv_admit_locked가 같은 상태를 참조한다.

**변경**　요청 직후 미적용 상태에서 다시 올리지 못하도록 adjustable을 따로 둔다.

**교체 범위**　기존 7~15행만 교체하고 앞뒤는 유지한다. [bench_owner.inc 반영 후 7~17행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L7-L17)

```c
    bool used, pending, live, stop_requested, finished, retired;
    bool dry44;
    unsigned echoes;
#if TMR_TRACK183_ENABLED
    bool adjustable;
#elif TMR_MANUAL_ENABLED
    unsigned manual_pct;
#endif
    const char *loss;
} preview_owner;

```

</details>

<a id="file13"></a>

## 13. ESP32 · link44.inc

### 13.1　link44_step_locked

[link44.inc 기존 569~580행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L569-L580) · [link44.inc 반영 후 623~640행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L623-L640)

<details>
<summary>기존 코드</summary>

```c
        char line[LINK44_SIZE];
#if TMR_MANUAL_ENABLED
        const char *action = NULL;
        if (dp.phase == DP_KEEP1) {
            if (!g181_action(link44.sent, preview_owner.manual_pct)) {
                cancel_bench_trial("manual_range");
                return;
            }
            action = link44.sent;
            link44.requested_pm = (int)preview_owner.manual_pct * 10;
        }
#else
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　필요한 시점에 다음 UART 프레임을 만든다.

**연결**　현재 계획을 복사한 뒤 link44_format으로 보낸다.

**변경**　SEL부터 START까지의 순서는 유지하고 KEEP에만 검증한 계획 전문을 붙인다.

**교체 범위**　기존 569~580행만 교체하고 앞뒤는 유지한다. [link44.inc 반영 후 623~640행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L623-L640)

```c
        char line[LINK44_SIZE];
#if TMR_TRACK183_ENABLED
        const char *action=NULL;
        if (dp.phase==DP_KEEP1) {
            link44.sent=preview_owner.plan.track;
            action=link44.sent.text;
        }
#elif TMR_MANUAL_ENABLED
        const char *action = NULL;
        if (dp.phase == DP_KEEP1) {
            if (!g181_action(link44.sent, preview_owner.manual_pct)) {
                cancel_bench_trial("manual_range");
                return;
            }
            action = link44.sent;
            link44.requested_pm = (int)preview_owner.manual_pct * 10;
        }
#else
```

</details>

### 13.2　link44_tel_locked

[link44.inc 기존 492~498행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L492-L498) · [link44.inc 반영 후 537~552행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L537-L552)

<details>
<summary>기존 코드</summary>

```c
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
#if TMR_MANUAL_ENABLED
        link44.previous_pm = -t->right_pwm;
#elif TMR_GROUND180_ENABLED
        if (t->left_pwm)
            link44.tel_level[0] = (unsigned)(t->left_pwm - G179_START) / G180_STEP + 1U;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　다음 조절을 허용할 표본을 판정한다.

**연결**　회신 순번, 현재 소유 계획과 TEL이 일치하면 화면의 edit가 참이 된다.

**변경**　기동 중에는 조절을 잠근다. PWM은 양쪽 적용값까지 일치해야 하며 속도 제어에서는 목표와 실제 듀티의 단위가 다르다.

**교체 범위**　기존 492~498행만 교체하고 앞뒤는 유지한다. [link44.inc 반영 후 537~552행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L537-L552)

```c
    if (t->left_pwm || t->right_pwm) {
        dp.air_motion = true;
#if TMR_TRACK183_ENABLED
        const track183_plan_t *p=&preview_owner.plan.track;
        link44.previous[0]=t->left_pwm;
        link44.previous[1]=t->right_pwm;
        preview_owner.adjustable=link44.echo_seq && t->last_seq>=link44.echo_seq &&
            !strcmp(link44.echoed.text,p->text) &&
            t->t_ms-dp.start_tick>=420U+p->boost_ms+140U &&
            (p->mode!='U' || (t->left_pwm==p->sign[0]*(int)p->goal[0] &&
                               t->right_pwm==p->sign[1]*(int)p->goal[1]));
#elif TMR_MANUAL_ENABLED
        link44.previous_pm = -t->right_pwm;
#elif TMR_GROUND180_ENABLED
        if (t->left_pwm)
            link44.tel_level[0] = (unsigned)(t->left_pwm - G179_START) / G180_STEP + 1U;
```

</details>

### 13.3　link44_reply_locked · 변경 시점

[link44.inc 기존 383~392행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L383-L392) · [link44.inc 반영 후 421~437행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L421-L437)

<details>
<summary>기존 코드</summary>

```c
#if TMR_DRIVE_LINK_ENABLED
    if (dp.phase == DP_SELECT) {
        sel67.check = (int)(tick - dp.last_ack_tick);
        memcpy(sel67.why, "accepted", sizeof "accepted");
    }
#endif
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　검증된 회신의 순번과 보드 시간을 기록한다.

**연결**　link44_tel_locked가 이후의 표본과 대조한다.

**변경**　동일한 유지 요청으로는 허용 지연 시간을 연장하지 않는다.

**교체 범위**　기존 383~392행만 교체하고 앞뒤는 유지한다. [link44.inc 반영 후 421~437행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L421-L437)

```c
#if TMR_DRIVE_LINK_ENABLED
    if (dp.phase == DP_SELECT) {
        sel67.check = (int)(tick - dp.last_ack_tick);
        memcpy(sel67.why, "accepted", sizeof "accepted");
    }
#endif
#if TMR_TRACK183_ENABLED
    if (dp.phase==DP_KEEP1 && strcmp(link44.sent.text,link44.echoed.text)) {
        link44.echoed=link44.sent;
        link44.echo_seq=dp.base+preview_owner.echoes;
        link44.echo_tick=tick;
    }
#endif
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
```

</details>

### 13.4　link44_reply_locked · 회신 대조

[link44.inc 기존 343~347행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L343-L347) · [link44.inc 반영 후 377~385행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L377-L385)

<details>
<summary>기존 코드</summary>

```c
#if TMR_MANUAL_ENABLED
    /* Validate the duty actually sent, even if a new WS HOLD arrived. */
    const char *expected = dp.phase == DP_KEEP1 ? link44.sent : NULL;
#else
#if TMR_GROUND180_ENABLED
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　전송한 동작과 회신이 같은지 대조한다.

**연결**　air48_match가 이전에 보낸 문자열을 검사한다.

**변경**　웹에서 최신 요청이 바뀌어도 실제로 UART에 보낸 계획과 비교해야 한다.

**교체 범위**　기존 343~347행만 교체하고 앞뒤는 유지한다. [link44.inc 반영 후 377~385행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L377-L385)

```c
#if TMR_MANUAL_ENABLED
    /* Validate the duty actually sent, even if a new WS HOLD arrived. */
#if TMR_TRACK183_ENABLED
    const char *expected = dp.phase == DP_KEEP1 ? link44.sent.text : NULL;
#else
    const char *expected = dp.phase == DP_KEEP1 ? link44.sent : NULL;
#endif
#else
#if TMR_GROUND180_ENABLED
```

</details>

### 13.5　link44_begin_locked

[link44.inc 기존 253~261행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L253-L261) · [link44.inc 반영 후 282~295행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L282-L295)

<details>
<summary>기존 코드</summary>

```c
    link44.level[0] = link44.level[1] = 0;
    link44.tel_level[0] = link44.tel_level[1] = 0;
    link44.tel_cut = 0;
    link44.ramp_ended = false;
    link44.split_tick = link44.zero_tick = 0;
#elif TMR_MANUAL_ENABLED
    link44.previous_pm = link44.requested_pm = G179_START;
    link44.sent[0] = 0;
#else
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　선택을 UART 시험으로 전환한다.

**연결**　소유 계획과 현재 카운트가 기준이 된다.

**변경**　기동마다 회신과 직전 적용값을 지워 이전 시험이 조절 권한을 남기지 않게 한다.

**교체 범위**　기존 253~261행만 교체하고 앞뒤는 유지한다. [link44.inc 반영 후 282~295행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L282-L295)

```c
    link44.level[0] = link44.level[1] = 0;
    link44.tel_level[0] = link44.tel_level[1] = 0;
    link44.tel_cut = 0;
    link44.ramp_ended = false;
    link44.split_tick = link44.zero_tick = 0;
#elif TMR_TRACK183_ENABLED
    link44.sent=preview_owner.plan.track;
    link44.echoed=(track183_plan_t){0};
    link44.echo_seq=link44.echo_tick=0;
    link44.previous[0]=link44.previous[1]=0;
#elif TMR_MANUAL_ENABLED
    link44.previous_pm = link44.requested_pm = G179_START;
    link44.sent[0] = 0;
#else
```

</details>

### 13.6　air48_telemetry_locked

[link44.inc 기존 119~139행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L119-L139) · [link44.inc 반영 후 123~168행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L123-L168)

<details>
<summary>기존 코드</summary>

```c
    if (!t->encoder_arm_valid) return !dp.witnessed && dp.phase <= DP_KEEP1 && still;
    if (t->encoder_arm_seq != dp.base + 1U || t->last_seq < dp.base + 1U ||
        t->last_seq > dp.base + preview_owner.echoes) return false;
    const uint32_t dt = t->t_ms - dp.start_tick;
#if TMR_MANUAL_ENABLED
    /* The first powered TEL must follow START. Later 0 CPS is a measurement.
     * Only the previous or most recently requested duty can be in flight. */
    if (!pwm) return !dp.air_motion && still;
    int32_t l, r;
    if (!g180_position(link44.left, t->left_count, &l) ||
        !g180_position(t->right_count, link44.right, &r) ||
        t->left_cps >= G179_MAX_CPS || t->left_cps <= -G179_MAX_CPS ||
        t->right_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    if (TMR_AIR182_ENABLED && (l || t->left_cps)) return false;
    if (t->right_pwm >= 0 || t->right_pwm < -G181_MAX * 10) return false;
    const int pm = -t->right_pwm;
    return dp.phase == DP_KEEP1 && dt >= 400U && dt <= INT32_MAX &&
        pm >= G181_MIN * 10 && pm <= G181_MAX * 10 && pm % 10 == 0 &&
        t->left_pwm == manual_left_pm(pm) && (pm == link44.previous_pm || pm == link44.requested_pm);
#elif TMR_GROUND180_ENABLED
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　STM32가 보고한 실제 출력과 엔코더를 검증한다.

**연결**　link44_valid_locked가 TEL과 마지막 전송 계획을 대조한다.

**변경**　고정 우회전 비교를 축별 방향·변위·속도·기동과 유지 구간별 출력 비교로 바꾼다. 수신 직후 적용이 지연되는 동안에만 이전값을 인정한다.

**교체 범위**　기존 119~139행만 교체하고 앞뒤는 유지한다. [link44.inc 반영 후 123~168행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L123-L168)

```c
    if (!t->encoder_arm_valid) return !dp.witnessed && dp.phase <= DP_KEEP1 && still;
    if (t->encoder_arm_seq != dp.base + 1U || t->last_seq < dp.base + 1U ||
        t->last_seq > dp.base + preview_owner.echoes) return false;
    const uint32_t dt = t->t_ms - dp.start_tick;
#if TMR_TRACK183_ENABLED
    if (!pwm) return !dp.air_motion && still;
    if (dp.phase!=DP_KEEP1 || dt<400U || dt>INT32_MAX) return false;
    const track183_plan_t *p=&link44.sent;
    const int out[2]={t->left_pwm,t->right_pwm};
    const int cps[2]={t->left_cps,t->right_cps};
    const int64_t count[2]={t->left_count,t->right_count};
    const int64_t origin[2]={link44.left,link44.right};
    bool launch=p->boost_ms && dt<420U+p->boost_ms+20U;
    bool previous=true, goal=true;
    for (unsigned i=0;i<2;++i) {
        int32_t displacement;
        if (!g180_position(origin[i],count[i],&displacement) ||
            cps[i]>=G179_MAX_CPS || cps[i]<=-G179_MAX_CPS ||
            (p->text[1]=='A' && !p->sign[i] && (displacement || cps[i]))) return false;
        if (out[i] && out[i]*p->sign[i]<=0) return false;
        const int magnitude=out[i]*p->sign[i];
        launch &= magnitude==(int)p->launch[i];
        previous &= out[i]==link44.previous[i] && magnitude<=(int)p->cap[i] &&
                    (!link44.echo_seq || t->last_seq<link44.echo_seq || t->t_ms-link44.echo_tick<20U ||
                     strcmp(link44.echoed.text,p->text));
        goal &= p->mode=='U' ? magnitude==(int)p->goal[i] :
                (!p->sign[i] || (magnitude>0 && magnitude<=(int)p->cap[i]));
    }
    return launch || goal || (p->mode=='U' && previous);
#elif TMR_MANUAL_ENABLED
    /* The first powered TEL must follow START. Later 0 CPS is a measurement.
     * Only the previous or most recently requested duty can be in flight. */
    if (!pwm) return !dp.air_motion && still;
    int32_t l, r;
    if (!g180_position(link44.left, t->left_count, &l) ||
        !g180_position(t->right_count, link44.right, &r) ||
        t->left_cps >= G179_MAX_CPS || t->left_cps <= -G179_MAX_CPS ||
        t->right_cps >= G179_MAX_CPS || t->right_cps <= -G179_MAX_CPS)
        return false;
    if (TMR_AIR182_ENABLED && (l || t->left_cps)) return false;
    if (t->right_pwm >= 0 || t->right_pwm < -G181_MAX * 10) return false;
    const int pm = -t->right_pwm;
    return dp.phase == DP_KEEP1 && dt >= 400U && dt <= INT32_MAX &&
        pm >= G181_MIN * 10 && pm <= G181_MAX * 10 && pm % 10 == 0 &&
        t->left_pwm == manual_left_pm(pm) && (pm == link44.previous_pm || pm == link44.requested_pm);
#elif TMR_GROUND180_ENABLED
```

</details>

### 13.7　link44

[link44.inc 기존 10~19행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L10-L19) · [link44.inc 반영 후 10~23행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L10-L23)

<details>
<summary>기존 코드</summary>

```c
#if TMR_AXIS_CONTROL_ENABLED
#if TMR_GROUND180_ENABLED
    unsigned level[2], tel_level[2], tel_cut; /* 0 neither, 1 left, 2 right */
    bool ramp_ended;
    uint32_t split_tick, zero_tick;
#elif TMR_MANUAL_ENABLED
    char sent[5];
    int previous_pm, requested_pm;
#else
    bool regulating;
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　송신과 수신의 진행 상태를 보관한다.

**연결**　웹 요청과 실제 UART 전송 및 회신이 서로 다른 시점에 발생한다.

**변경**　보낸 계획, 회신된 계획, 회신 순번과 시각, 이전 실제 출력을 분리한다.

**교체 범위**　기존 10~19행만 교체하고 앞뒤는 유지한다. [link44.inc 반영 후 10~23행](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L10-L23)

```c
#if TMR_AXIS_CONTROL_ENABLED
#if TMR_GROUND180_ENABLED
    unsigned level[2], tel_level[2], tel_cut; /* 0 neither, 1 left, 2 right */
    bool ramp_ended;
    uint32_t split_tick, zero_tick;
#elif TMR_TRACK183_ENABLED
    track183_plan_t sent, echoed;
    uint32_t echo_seq, echo_tick;
    int previous[2];
#elif TMR_MANUAL_ENABLED
    char sent[5];
    int previous_pm, requested_pm;
#else
    bool regulating;
```

</details>

<a id="file14"></a>

## 14. ESP32 · bench_web.inc

### 14.1　pv_snapshot · 실시간 적용

[bench_web.inc 기존 230~238행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L230-L238) · [bench_web.inc 반영 후 232~246행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L232-L246)

<details>
<summary>기존 코드</summary>

```c
    /* Keep the terminal proof small. Active snapshots retain exact 64-bit counts. */
    if (dry && preview_owner.live && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
            t->t_ms, t->left_count, t->right_count);
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　현재 편집 가능 여부와 계획, 측정 시각과 카운트를 공개한다.

**연결**　브라우저의 editable과 telemetry가 읽는다.

**변경**　브라우저의 요청과 ESP32의 현재 계획이 일치할 때만 새로운 조절을 받는다. 종료 표본에는 기존 정지 증거를 유지한다.

**교체 범위**　기존 230~238행만 교체하고 앞뒤는 유지한다. [bench_web.inc 반영 후 232~246행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L232-L246)

```c
    /* Keep the terminal proof small. Active snapshots retain exact 64-bit counts. */
    if (dry && preview_owner.live && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
#if TMR_TRACK183_ENABLED
            ",\"edit\":%s,\"plan\":\"%s\""
            ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
            preview_owner.adjustable ? "true" : "false",preview_owner.plan.track.text,
#else
            ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
#endif
            t->t_ms, t->left_count, t->right_count);
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
```

</details>

### 14.2　pv_snapshot · 프로필

[bench_web.inc 기존 203~211행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L203-L211) · [bench_web.inc 반영 후 203~213행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L203-L213)

<details>
<summary>기존 코드</summary>

```c
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_AIR182_ENABLED
        ",\"ar1\":true"
#elif TMR_GROUND181_ENABLED
        ",\"gd4\":true"
#elif TMR_GROUND180_ENABLED
        ",\"gd2m\":true"
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　현재 세션의 상태 JSON을 만든다.

**연결**　브라우저가 tx1 플래그를 확인한다.

**변경**　구형 탭과 통합판의 명령이 호환된다고 오해하지 않도록 프로필을 식별한다.

**교체 범위**　기존 203~211행만 교체하고 앞뒤는 유지한다. [bench_web.inc 반영 후 203~213행](../../../03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L203-L213)

```c
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
#if TMR_TRACK183_ENABLED
        ",\"tx1\":true"
#elif TMR_AIR182_ENABLED
        ",\"ar1\":true"
#elif TMR_GROUND181_ENABLED
        ",\"gd4\":true"
#elif TMR_GROUND180_ENABLED
        ",\"gd2m\":true"
```

</details>

<a id="file15"></a>

## 15. ESP32 · wifi_link_main.c

### 15.1　preview_step

[wifi_link_main.c 기존 2435~2455행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2435-L2455) · [wifi_link_main.c 반영 후 2435~2467행](../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2435-L2467)

<details>
<summary>기존 코드</summary>

```c
static void preview_step(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    /* Reopening the page clears only a fully confirmed, retired session.
     * It never selects a plan or sends ARM. Old tickets cannot transfer. */
    if (!TMR_DRIVE_LINK_ENABLED && preview_owner.finished && preview_owner.retired &&
        (dp.phase==DP_PASS || dp.phase==DP_ABORTED) && telemetry_is_stopped(&s_stm_telemetry) &&
        (preview_owner.dry44 ? dry44_inputs_locked(wifi_control_now()) :
         !strcmp(s_stm_telemetry.state,"DISARMED")) && s_stm_telemetry.encoder_valid &&
        wifi_control_now()-s_stm_telemetry.rx_ms<WIFI_CONTROL_TEL_MS) {
        uint32_t old=preview_owner.session;
        if (old<preview_owner.invalid_through) old=preview_owner.invalid_through;
        memset(&dp,0,sizeof dp);
        memset(&pv_trace, 0, sizeof pv_trace);
        memset(&pv_offers,0,sizeof pv_offers);
        memset(&preview_owner,0,sizeof preview_owner);
        preview_owner.invalid_through=old;
        pv_publish_locked();
    }
    if (preview_owner.dry44) {
        link44_step_locked();
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　종료를 확인한 시험을 정리하고 새 선택을 기다린다.

**연결**　직전 탭 종료, 동일한 STM 기동, DISARM 회신과 정지 표본, 최신 입력을 확인한다.

**변경**　구형판은 반복 시험을 위해 재기동이 필요했다. 정지가 확인된 세션만 폐기하고 새 소유권과 준비가 필요하도록 이전 세션 번호를 무효화한다.

**교체 범위**　기존 2435~2455행만 교체하고 앞뒤는 유지한다. [wifi_link_main.c 반영 후 2435~2467행](../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2435-L2467)

```c
static void preview_step(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    /* Reopening the page clears only a fully confirmed, retired session.
     * It never selects a plan or sends ARM. Old tickets cannot transfer. */
#if TMR_TRACK183_ENABLED
    const bool reusable=pv_public.proof.stage==3 && !pair41.restart &&
        pv_public.proof.stm==pair41.stm && s_stm_telemetry.last_seq==pv_public.proof.stop &&
        !strcmp(s_stm_telemetry.state,"DISARMED");
#else
    const bool reusable=!TMR_DRIVE_LINK_ENABLED;
#endif
    if (reusable && preview_owner.finished && preview_owner.retired &&
        (dp.phase==DP_PASS || dp.phase==DP_ABORTED) && telemetry_is_stopped(&s_stm_telemetry) &&
        (preview_owner.dry44 ? dry44_inputs_locked(wifi_control_now()) :
         !strcmp(s_stm_telemetry.state,"DISARMED")) && s_stm_telemetry.encoder_valid &&
        wifi_control_now()-s_stm_telemetry.rx_ms<WIFI_CONTROL_TEL_MS) {
        uint32_t old=preview_owner.session;
        if (old<preview_owner.invalid_through) old=preview_owner.invalid_through;
        memset(&dp,0,sizeof dp);
        memset(&pv_trace, 0, sizeof pv_trace);
#if TMR_TRACK183_ENABLED
        memset(&pv_public,0,sizeof pv_public);
        memset(&sel67,0,sizeof sel67);
        memset(&link44,0,sizeof link44);
#endif
        memset(&pv_offers,0,sizeof pv_offers);
        memset(&preview_owner,0,sizeof preview_owner);
        preview_owner.invalid_through=old;
        pv_publish_locked();
    }
    if (preview_owner.dry44) {
        link44_step_locked();
```

</details>

<a id="file16"></a>

## 16. ESP32 · duty_page.inc

[현재 선택기 전체](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L8) · [분리된 TMR 176 본문](../../esp32_wifi_link/main/ui/duty176.inc)　아래 반영 후 링크는 분리 전 버전이다.

### 16.1　PAGE 선택

[duty_page.inc 기존 1~5행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/duty_page.inc#L1-L5) · [duty_page.inc 반영 후 1~7행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/duty_page.inc#L1-L7)

<details>
<summary>기존 코드</summary>

```c
#include "../../../shared/motor_bench.h"
#if TMR_DRIVE_LINK_ENABLED
#include "air48.inc"
#else
static const char PAGE[] =
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　루트 페이지를 빌드 프로필에 맞춰 선택한다.

**연결**　HTTP 응답에 들어갈 정적 HTML을 한 번만 포함한다.

**변경**　기존 페이지를 계속 덮어쓰면 이전 시험을 다시 열기 어렵다. TX1 전용 파일을 추가하고 구형 프로필은 그대로 둔다.

**교체 범위**　기존 1~5행만 교체하고 앞뒤는 유지한다. [duty_page.inc 반영 후 1~7행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/duty_page.inc#L1-L7)

```c
#include "../../../shared/motor_bench.h"
#if TMR_TRACK183_ENABLED
#include "track183.inc"
#elif TMR_DRIVE_LINK_ENABLED
#include "air48.inc"
#else
static const char PAGE[] =
```

</details>

<a id="file17"></a>

## 17. ESP32 · k1_panel.inc

### 17.1　k1Panel.update · 대조 문구

[k1_panel.inc 기존 91~97행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L91-L97) · [k1_panel.inc 반영 후 95~103행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L95-L103)

<details>
<summary>기존 코드</summary>

```c
    "      }\n"
    "      const name=p.state==='MATCH'&&!match?'STALE':p.state;\n"
#if TMR_GROUND181_ENABLED
    "      link.textContent+=' · 수동 우회전 · GD4 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND180_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD2 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND179_ENABLED
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　기동 대조 결과를 표시한다.

**연결**　상태와 기동 번호를 사용자에게 보여 준다.

**변경**　기존 고정 동작명 대신 통합판과 대조 결과를 함께 표시한다.

**교체 범위**　기존 91~97행만 교체하고 앞뒤는 유지한다. [k1_panel.inc 반영 후 95~103행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L95-L103)

```c
    "      }\n"
    "      const name=p.state==='MATCH'&&!match?'STALE':p.state;\n"
#if TMR_TRACK183_ENABLED
    "      link.textContent+=' · TRK183 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND181_ENABLED
    "      link.textContent+=' · 수동 우회전 · GD4 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND180_ENABLED
    "      link.textContent+=' · 지면 우회전 · GD2 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
#elif TMR_GROUND179_ENABLED
```

</details>

### 17.2　k1Panel.update · 프로필

[k1_panel.inc 기존 64~70행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L64-L70) · [k1_panel.inc 반영 후 66~74행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L66-L74)

<details>
<summary>기존 코드</summary>

```c
    "    const p=data.pair41;\n"
    "    let wait=1000;\n"
#if TMR_GROUND181_ENABLED
    "    if(p&&p.mode==='MAN181'&&p.drive===true){\n"
#elif TMR_GROUND180_ENABLED
    "    if(p&&p.mode==='GND180'&&p.drive===true){\n"
#elif TMR_GROUND179_ENABLED
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　수신한 상태의 빌드 식별자를 확인한다.

**연결**　STM_UART와 ESP_ONLY의 pair41을 해석한다.

**변경**　TRK183과 drive가 모두 맞을 때 통합판으로 표시한다.

**교체 범위**　기존 64~70행만 교체하고 앞뒤는 유지한다. [k1_panel.inc 반영 후 66~74행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L66-L74)

```c
    "    const p=data.pair41;\n"
    "    let wait=1000;\n"
#if TMR_TRACK183_ENABLED
    "    if(p&&p.mode==='TRK183'&&p.drive===true){\n"
#elif TMR_GROUND181_ENABLED
    "    if(p&&p.mode==='MAN181'&&p.drive===true){\n"
#elif TMR_GROUND180_ENABLED
    "    if(p&&p.mode==='GND180'&&p.drive===true){\n"
#elif TMR_GROUND179_ENABLED
```

</details>

### 17.3　K1 전압 패널

[k1_panel.inc 기존 13~18행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L13-L18) · [k1_panel.inc 반영 후 13~20행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L13-L20)

<details>
<summary>기존 코드</summary>

```c
    "<div id=\"k1\" role=\"group\" aria-label=\"K1 전압 관측\">\n"
#if TMR_GROUND181_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 181</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_GROUND180_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 180</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_GROUND179_ENABLED
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　화면의 전압 영역과 식별자를 표시한다.

**연결**　통합 화면이 이 공통 조각을 포함한다.

**변경**　측정 표시와 준비 권한을 구분한다.

**교체 범위**　기존 13~18행만 교체하고 앞뒤는 유지한다. [k1_panel.inc 반영 후 13~20행](../../../03_Firmware/esp32_wifi_link/main/ui/k1_panel.inc#L13-L20)

```c
    "<div id=\"k1\" role=\"group\" aria-label=\"K1 전압 관측\">\n"
#if TMR_TRACK183_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · TRK183</strong><span>읽기 전용</span></div>\n"
#elif TMR_GROUND181_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 181</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_GROUND180_ENABLED
    "<div class=\"k-top\"><strong>K1 전압 관측 · 지면 180</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
#elif TMR_GROUND179_ENABLED
```

</details>

<a id="file18"></a>

## 18. ESP32 · track183.inc

### 18.1　PAGE · sync · readPlan · encode · candidate · start · cancel · tick · ws.onmessage

기존 파일 없음 · [track183.inc 반영 후 1~395행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L1-L394)

<details>
<summary>기존 코드</summary>

신규 파일이다. 위의 연결 지점이 기존 동작을 보여 준다.

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　설정부터 조절, 실제값 대조와 종료, JSON 내보내기까지 한 탭에서 처리한다.

**연결**　기존 K1 패널을 포함하고 웹소켓에서 ESP32와 TX1을 교환한다.

**변경**　좌우 조합과 제어법을 바꿀 때마다 소스를 수정하던 문제를 해결한다. 기존에는 기동 번호가 표시될 때 K1 상태 문구가 한 줄에서 두 줄로 늘어나 시험 설정이 밀렸다. 상태 칸을 두 줄 높이로 고정하고 그보다 긴 내용은 칸 안에서 스크롤할 수 있게 했다. 설정을 불러와도 확인란은 해제한다. 응답 지연·창 이탈·키 해제 시 유지 요청을 끊으며 정지 증거가 없으면 다음 시험을 허용하지 않는다.

**교체 범위**　새 파일 전체를 추가한다. [track183.inc 반영 후 1~395행](https://github.com/pr0ved99/TIL/blob/b34c9f2f028f5de8ef4b8836d4fb549952e95e96/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L1-L394)

```c
static const char PAGE[] =
    "<!doctype html>\n"
    "<html lang=\"ko\">\n"
    "<meta charset=\"utf-8\">\n"
    "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none';connect-src 'self';style-src 'unsafe-inline';script-src 'unsafe-inline'\">\n"
    "<title>TRK183 · 궤도 주행 시험</title>\n"
    "<style>\n"
    "*{box-sizing:border-box}body{margin:0;background:#edf1f5;color:#192f46;font:14px/1.45 system-ui,sans-serif;word-break:keep-all;font-variant-numeric:tabular-nums}\n"
    "main{max-width:1140px;margin:auto;padding:0 22px 28px}\n"
    "header,.row,footer{display:flex;align-items:center;gap:10px;justify-content:space-between;flex-wrap:wrap}\n"
    "header{padding:18px 0}h1,h2,p{margin:0}h1{font-size:24px;letter-spacing:-1px}h2{font-size:17px}b{font-weight:750}\n"
    "small,.hint,label{font-size:13px;color:#53687a}strong{color:#087568}small{display:block}\n"
    ".grid{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:16px}\n"
    "fieldset,article,aside{border-radius:14px;padding:19px;border:1px solid #d4dee6;background:white;margin:0;min-width:0}\n"
    "fieldset>*+*,article>*+*,aside>*+*{margin-top:14px}\n"
    "label{display:block;min-width:0}select,button,input{border:1px solid #bdcbd6;border-radius:7px;background:white;color:#163349;padding:9px;font:inherit;font-weight:600;min-width:0}\n"
    "label>select,label>input:not([type=checkbox]){width:100%;display:block;margin-top:4px;font-size:14px}\n"
    "button{cursor:pointer}button:hover:enabled{border-color:#007d70;background:#e6faf8;color:#004f48}\n"
    "button:disabled,fieldset:disabled button{opacity:.45;cursor:default}\n"
    ":focus-visible{outline:3px solid #4bade2;outline-offset:2px}\n"
    ".cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}\n"
    ".axes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}\n"
    ".axis{border-top:3px solid #007e70;padding-top:9px}.axis+.axis{border-color:#4264cc}\n"
    ".axis label{margin-top:9px}.axis b{font-size:16px}.quick{display:flex;gap:5px;flex-wrap:wrap}.quick button{flex:1;padding:8px 6px}\n"
    "aside{background:#132b40;color:#fff;border:none}aside small,aside label{color:#bcd0e2}\n"
    ".meter{padding:10px 12px;background:#203e58;border-radius:9px;overflow-wrap:anywhere}\n"
    ".meter b{display:block;font-size:26px;color:#5ce4cc}.meter+.meter b{color:#9db9ff}\n"
    "canvas{display:block;width:100%;height:94px}.adjust{display:flex;align-items:center;justify-content:space-between;gap:3px}\n"
    ".adjust button{width:34px;padding:5px;font-size:19px}.adjust output{font-weight:700;font-size:16px}\n"
    "article{margin-top:14px}#arm{background:#006e61;color:white;flex:1}#stop{background:#bc312a;border-color:#bc312a;color:white}\n"
    "#stop:hover:enabled{background:#a8201a;color:white}#result{font-size:17px;font-weight:700;overflow-wrap:anywhere}\n"
    "#detail{min-height:20px;color:#476176}#check{width:18px;height:18px;vertical-align:middle;accent-color:#00796b}\n"
    "footer{padding:14px 0;color:#834515}#state{border-radius:5px;background:#dee6ee;padding:5px 10px;font-weight:700}\n"
    "[hidden]{display:none!important}\n"
    "@media(max-width:800px){.grid{grid-template-columns:100%}main{padding:0 10px}.cols,.axes{gap:7px}\n"
    "fieldset,article,aside{padding:13px}select,input{padding:7px 4px}.adjust output{font-size:14px}.adjust button{width:28px}}\n"
    ".quick button{white-space:nowrap}\n"
    ":disabled:is(input,select){color:#768593;background:#eef2f6}\n"
    "aside label>select{display:inline-block;width:auto;vertical-align:middle;margin:0;padding:5px}\n"
    "#trace{background:linear-gradient(transparent 49%,#3b556a 50%,transparent 51%)}\n"
    "#k-link{height:2.8em;height:2lh;overflow:auto;scrollbar-width:thin}\n"
    "@media(min-width:801px){\n"
    "header{padding:10px 0}h1{font-size:21px}\n"
    "main #k1{display:grid;grid-template-columns:2fr 3fr;align-items:center;gap:3px 10px;padding:10px 16px;margin-bottom:12px}\n"
    "main #k1 .k-top{margin:0}main #k1 #k-link{margin:0!important}\n"
    "main #k1 .k-grid{grid-column:2;grid-row:1/3}main #k1 .k-cell b{font-size:20px}\n"
    "aside,fieldset,article{padding:14px}article{margin-top:10px}\n"
    "fieldset>*+*,article>*+*,aside>*+*{margin-top:9px}\n"
    "select,button,input{padding:7px}canvas{height:72px}.axis label{margin-top:6px}\n"
    "}\n"
    "@media(min-width:801px) and (max-height:790px){\n"
    "main{padding-bottom:6px}.axis label{margin-top:4px}fieldset>*+*,article>*+*,aside>*+*{margin-top:6px}\n"
    "header{padding:7px 0}canvas{height:54px}article,fieldset,aside{padding:10px 14px}\n"
    "#info,#preset{font-size:12px}.quick button{padding:6px 8px}\n"
    "}\n"
    "</style>\n"
    "<main>\n"
    "<header><div><strong>TMR　/　TRK183　·　TX1</strong><h1>궤도 주행 통합 시험</h1></div>\n"
    "<div class=\"row\"><span id=\"state\">수신 대기</span><button id=\"save\" disabled>JSON 저장</button><button id=\"next\" disabled>다음 시험</button></div></header>\n"
#include "k1_panel.inc"
    "<div class=\"grid\">\n"
    "<fieldset id=\"setup\">\n"
    "<div class=\"row\"><h2>시험 설정</h2><div class=\"quick\"><button id=\"store\">설정 저장</button><button id=\"load\">불러오기</button></div></div>\n"
    "<div class=\"cols\">\n"
    "<label>환경<select id=\"surface\"><option value=\"A\">공중</option><option value=\"G\">지면</option></select></label>\n"
    "<label>제어<select id=\"mode\"><option value=\"U\">PWM</option><option value=\"P\">P</option><option value=\"I\">PI</option></select></label>\n"
    "<label>시간 제한 (초)<input id=\"seconds\" type=\"number\" min=\"0\" max=\"60\" step=\"1\" value=\"0\"></label>\n"
    "</div>\n"
    "<div class=\"quick\" id=\"dirs\"><button data-dir=\"FF\">전진</button><button data-dir=\"RR\">후진</button><button data-dir=\"RF\">좌회전</button><button data-dir=\"FR\">우회전</button><button data-dir=\"XX\">선택 해제</button></div>\n"
    "<div class=\"axes\" id=\"axes\"></div>\n"
    "<div class=\"cols\">\n"
    "<label>기동 시간 (ms)<input id=\"boost\" type=\"number\" min=\"0\" max=\"500\" value=\"0\"></label>\n"
    "<label>Kp (‰/CPS)<input id=\"kp\" type=\"number\" min=\"0\" max=\".3\" step=\".001\" value=\".1\"></label>\n"
    "<label>Ki (‰/CPS/s)<input id=\"ki\" type=\"number\" min=\"0\" max=\".5\" step=\".001\" value=\".2\"></label>\n"
    "</div>\n"
    "<small id=\"info\"></small>\n"
    "<label>시험 메모<input type=\"text\" placeholder=\"바닥 재질, 부하, 관찰할 항목\" id=\"memo\" maxlength=\"80\"></label>\n"
    "<small id=\"preset\">설정은 이 브라우저에 한 세트만 저장돼.</small>\n"
    "</fieldset>\n"
    "<div>\n"
    "<aside>\n"
    "<div class=\"row\"><h2>STM32 실제 출력</h2><small id=\"feedback\">엔코더 속도 · CPS</small></div>\n"
    "<div class=\"axes\" id=\"meters\"></div>\n"
    "<canvas id=\"trace\" width=\"920\" height=\"188\" aria-label=\"최근 10초 좌우 엔코더 속도\"></canvas>\n"
    "<div class=\"row\"><small>−1,000 ~ +1,000 CPS　·　최근 10초</small><small id=\"receipt\">회신 대기</small></div>\n"
    "<div class=\"row\"><b id=\"unit\">유지 듀티 요청</b><label>조절 폭　<select id=\"step\"><option value=\"1\">0.1%p</option><option value=\"5\">0.5%p</option><option selected value=\"10\">1%p</option><option value=\"50\">5%p</option></select></label></div>\n"
    "<div class=\"axes\" id=\"adjust\"></div>\n"
    "<small>좌우 개별 ± 또는 ↑ ↓ 동시 조절 · G를 놓으면 종료</small>\n"
    "</aside>\n"
    "<article>\n"
    "<div id=\"result\" role=\"status\">준비 잠금</div>\n"
    "<div id=\"detail\"></div>\n"
    "<small style=\"color:#924619\">과전류·과열 자동 차단 없음 · 90%는 실물 미검증</small>\n"
    "<label><input id=\"check\" type=\"checkbox\" autocomplete=\"off\"> 환경·방향·방호·즉시 차단 확인</label>\n"
    "<div class=\"row\"><button id=\"arm\" disabled>준비 → G 길게 누르기</button><button id=\"stop\" disabled>종료 · Space</button></div>\n"
    "</article>\n"
    "</div>\n"
    "</div>\n"
    "<footer>속도 1,000 CPS 또는 순변위 2,100카운트 도달 시 종료　·　최대 듀티 90%</footer>\n"
    "</main>\n"
    "<script>\n"
    "'use strict';\n"
    "const el=id=>document.getElementById(id), now=()=>performance.now();\n"
    "const sides=['L','R'], names=['왼쪽','오른쪽'], axes=fn=>sides.map(fn);\n"
    "const percent=n=>(n/10).toFixed(1)+'%';\n"
    "axes((s,i)=>{\n"
    "  el('axes').insertAdjacentHTML('beforeend','<div class=\"axis\"><b>'+names[i]+'</b>'+\n"
    "    '<label>방향<select id=\"dir'+s+'\"><option value=\"X\">정지</option><option value=\"F\">전진</option><option value=\"R\">후진</option></select></label>'+\n"
    "    '<label>기동 (%)<input id=\"launch'+s+'\" type=\"number\" min=\".1\" max=\"90\" step=\".1\" value=\"12\"></label>'+\n"
    "    '<label>유지 상한 (%)<input id=\"cap'+s+'\" type=\"number\" min=\".1\" max=\"90\" step=\".1\" value=\"90\"></label>'+\n"
    "    '<label id=\"dutyRow'+s+'\">유지 (%)<input id=\"duty'+s+'\" type=\"number\" min=\"0\" max=\"90\" step=\".1\" value=\"12\"></label>'+\n"
    "    '<label id=\"speedRow'+s+'\">목표 (CPS)<select id=\"speed'+s+'\"><option>300</option><option selected>400</option><option>500</option></select></label></div>');\n"
    "  el('meters').insertAdjacentHTML('beforeend','<div class=\"meter\"><small id=\"meter'+s+'\">'+names[i]+'</small><b id=\"pm'+s+'\">—</b><span id=\"cps'+s+'\">— CPS</span><small id=\"count'+s+'\">— 카운트</small></div>');\n"
    "  el('adjust').insertAdjacentHTML('beforeend','<div class=\"adjust\"><button aria-label=\"'+names[i]+' 감소\" id=\"minus'+s+'\" disabled>−</button><output id=\"goal'+s+'\">—</output><button aria-label=\"'+names[i]+' 증가\" id=\"plus'+s+'\" disabled>+</button></div>');\n"
    "});\n"
    "const mode=()=>el('mode').value, pwm=()=>mode()==='U', dir=s=>el('dir'+s).value;\n"
    "const inputs=[...el('setup').querySelectorAll('input,select')];\n"
    "const settings=()=>Object.fromEntries(inputs.map(a=>[a.id,a.value]));\n"
    "function sync(){\n"
    "  const u=pwm(), kick=+el('boost').value>0;\n"
    "  el('boost').min=u?0:100;\n"
    "  el('kp').disabled=u;el('ki').disabled=mode()!=='I';\n"
    "  el('step').disabled=!u;\n"
    "  el('unit').textContent=u?'유지 듀티 요청':'속도 요청 · 100 CPS씩';\n"
    "  el('info').textContent='시간 0은 G 유지 방식. '+(u?'기동 시간 0은 유지 듀티로 바로 시작.':'기동 시간 100~500 ms. 속도 피드백이 없으면 종료.')+' 기동 듀티는 유지 상한과 별도야.';\n"
    "  axes(s=>{\n"
    "    const off=dir(s)==='X';\n"
    "    el('meter'+s).textContent=(s==='L'?'왼쪽':'오른쪽')+' · '+el('dir'+s).selectedOptions[0]?.textContent;\n"
    "    el('dutyRow'+s).hidden=!u;el('speedRow'+s).hidden=u;\n"
    "    el('duty'+s).disabled=off||!u;el('speed'+s).disabled=off||u;\n"
    "    el('cap'+s).disabled=off;el('launch'+s).disabled=off||!kick;\n"
    "  });\n"
    "  el('check').checked=false;\n"
    "  draw();\n"
    "}\n"
    "function crc(body){\n"
    "  let c=65535;\n"
    "  for(const ch of body){\n"
    "    c^=ch.charCodeAt(0)<<8;\n"
    "    for(let b=0;b<8;b++)c=((c<<1)^((c&32768)?4129:0))&65535;\n"
    "  }\n"
    "  return c.toString(16).toUpperCase().padStart(4,'0');\n"
    "}\n"
    "function encode(a){\n"
    "  const field=n=>String(n).padStart(3,'0');\n"
    "  const body='T'+a.surface+a.mode+a.dirs+[...a.launch,a.ms,...a.cap,a.kp,a.ki].map(field).join('')+\n"
    "    String(a.seconds).padStart(2,'0')+a.goal.map(field).join('');\n"
    "  return body+crc(body);\n"
    "}\n"
    "function readPlan(){\n"
    "  const val=(id,scale=1)=>{\n"
    "    const input=el(id),v=input.valueAsNumber;\n"
    "    if(!input.value||!Number.isFinite(v)||!input.validity.valid)throw Error('입력 범위 확인 · '+input.parentNode.firstChild.textContent);\n"
    "    return Math.round(v*scale);\n"
    "  };\n"
    "  const dirs=axes(dir).join('');\n"
    "  if(dirs==='XX')throw Error('움직일 궤도와 방향을 선택해 줘.');\n"
    "  const ms=val('boost'), cap=axes(s=>dir(s)==='X'?0:val('cap'+s,10));\n"
    "  const goal=axes((s,i)=>{\n"
    "    if(dir(s)==='X')return 0;\n"
    "    const n=pwm()?val('duty'+s,10):Number(el('speed'+s).value);\n"
    "    if(ms&&!n)throw Error(names[i]+' 유지 0%는 기동 시간을 0으로 설정해 줘.');\n"
    "    if(pwm()&&n>cap[i])throw Error(names[i]+' 유지 듀티가 상한을 넘었어.');\n"
    "    return n;\n"
    "  });\n"
    "  if(!goal.some(Boolean))throw Error('한쪽 이상에 목표값이 필요해.');\n"
    "  return {surface:el('surface').value,mode:mode(),dirs,goal,cap,ms,seconds:val('seconds'),\n"
    "    launch:axes(s=>ms&&dir(s)!=='X'?val('launch'+s,10):0),\n"
    "    kp:pwm()?0:val('kp',1000),ki:mode()==='I'?val('ki',1000):0};\n"
    "}\n"
    "el('dirs').onclick=e=>{\n"
    "  if(e.target.dataset.dir){axes((s,i)=>el('dir'+s).value=e.target.dataset.dir[i]);sync()}\n"
    "};\n"
    "el('setup').oninput=e=>{\n"
    "  if(e.target.id==='mode'&&!pwm()&&+el('boost').value<100)el('boost').value=250;\n"
    "  sync();\n"
    "};\n"
    "el('store').onclick=()=>{\n"
    "  try{readPlan();localStorage.setItem('TRK183',JSON.stringify(settings()));el('preset').textContent='설정 저장 완료'}\n"
    "  catch(e){el('preset').textContent=e.message}\n"
    "};\n"
    "el('load').onclick=()=>{\n"
    "  try{\n"
    "    const data=JSON.parse(localStorage.getItem('TRK183'));\n"
    "    if(!data)return;\n"
    "    for(const a of inputs)if(typeof data[a.id]==='string')a.value=data[a.id];\n"
    "    sync();readPlan();el('preset').textContent='설정 불러오기 완료 · 환경과 방향을 다시 확인해 줘.';\n"
    "  }catch(e){el('preset').textContent=e.message}\n"
    "};\n"
    "const arm=el('arm'), stopBtn=el('stop'), check=el('check'), result=el('result'), detail=el('detail');\n"
    "let view,at=-Infinity,epoch,plan,record,prepared=0,pressed=false,held=false,live=false,done=false;\n"
    "let ending=false,stopAt=0,q=0,awaiting=0,sentAt=0,begin=0,points=[],lastStatus;\n"
    "const positive=n=>Number.isInteger(n)&&n>0&&n<=4294967295;\n"
    "const zero=x=>[x.left,x.right,x.lc,x.rc].every(v=>v===0);\n"
    "const ws=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws');\n"
    "const note=(kind,data)=>{if(record&&!done)record.events.push({ms:Math.round(now()-begin),kind,data})};\n"
    "function ready(){\n"
    "  return view&&view.tx1===true&&view.phase==='WAIT'&&view.drive===true&&view.fresh===true&&\n"
    "    view.owner===0&&view.ticket===0&&positive(view.boot)&&positive(view.session)&&\n"
    "    zero(view)&&(positive(view.k44)||view.wait44===true)&&now()-at<150;\n"
    "}\n"
    "function editable(){\n"
    "  return live&&held&&!done&&!ending&&view.phase==='LINK'&&view.fresh&&\n"
    "    view.edit===true&&view.plan===encode(plan)&&now()-at<150;\n"
    "}\n"
    "function candidate(which,delta){\n"
    "  if(!editable())return null;\n"
    "  const step=pwm()?Number(el('step').value):100;\n"
    "  const goal=axes((s,i)=>plan.goal[i]+(plan.dirs[i]!=='X'&&(which===s||which==='both')?delta*step:0));\n"
    "  if(goal.every((v,i)=>v===plan.goal[i]))return null;\n"
    "  if(goal.some((v,i)=>plan.dirs[i]!=='X'&&(pwm()?v<0||v>plan.cap[i]:v<300||v>500)))return null;\n"
    "  return goal;\n"
    "}\n"
    "function adjust(which,delta){\n"
    "  const goal=candidate(which,delta);\n"
    "  if(goal&&!goal.some(Boolean))return cancel('zero');\n"
    "  if(goal){plan.goal=goal;note('target',{goal,value:encode(plan)});draw()}\n"
    "}\n"
    "axes(s=>{\n"
    "  el('minus'+s).onclick=e=>{if(e.isTrusted)adjust(s,-1)};\n"
    "  el('plus'+s).onclick=e=>{if(e.isTrusted)adjust(s,1)};\n"
    "});\n"
    "function draw(){\n"
    "  const idle=!prepared&&!live&&!done;\n"
    "  let valid=true;\n"
    "  if(idle){\n"
    "    try{plan=readPlan();detail.textContent=ready()?'환경과 방향을 확인한 뒤 준비를 눌러 줘.':'양쪽 전압·통신·정지 확인 대기'}\n"
    "    catch(e){valid=false;plan=null;detail.textContent=e.message}\n"
    "    result.textContent=ready()?'전압과 통신 확인됨':'준비 잠금';\n"
    "  }\n"
    "  arm.disabled=!(idle&&ready()&&valid&&check.checked&&!pressed);\n"
    "  stopBtn.disabled=done||ending||idle;\n"
    "  axes((s,i)=>{\n"
    "    el('goal'+s).textContent=plan&&plan.dirs[i]!=='X'?(plan.mode==='U'?percent(plan.goal[i]):plan.goal[i]+' CPS'):'—';\n"
    "    el('minus'+s).disabled=!candidate(s,-1);el('plus'+s).disabled=!candidate(s,1);\n"
    "  });\n"
    "  if(live&&!ending&&!done)detail.textContent=editable()?'조절 가능 · G 유지':'설정 적용 대기 · G 유지';\n"
    "}\n"
    "function telemetry(x){\n"
    "  const fresh=x&&x.fresh===true;\n"
    "  axes((s,i)=>{\n"
    "    el('pm'+s).textContent=fresh?percent(i?x.right:x.left):'—';\n"
    "    el('cps'+s).textContent=(fresh?(i?x.rc:x.lc):'—')+' CPS';\n"
    "    el('count'+s).textContent=(fresh&&x.counts?x.counts[i]:'—')+' 카운트';\n"
    "  });\n"
    "  el('receipt').textContent=fresh?'회신 '+(x.echoes||0)+'건':'갱신 대기';\n"
    "  const ts=now(),ctx=el('trace').getContext('2d');\n"
    "  if(fresh)points.push([ts,x.lc,x.rc]);\n"
    "  points=points.filter(p=>p[0]>=ts-10000);\n"
    "  ctx.clearRect(0,0,920,188);ctx.fillStyle='#33536a';\n"
    "  for(let i=0;i<=10;i++)ctx.fillRect(i*92,0,1,188);\n"
    "  ctx.fillRect(0,93,920,2);\n"
    "  if(!fresh)return;\n"
    "  ['#5ce4cc','#9db9ff'].forEach((color,i)=>{\n"
    "    ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=4;\n"
    "    points.forEach((p,n)=>ctx[n&&p[0]-points[n-1][0]<250?'lineTo':'moveTo'](920-(ts-p[0])*.092,94-p[i+1]*.09));\n"
    "    ctx.stroke();\n"
    "  });\n"
    "}\n"
    "function finish(text,confirmed=false){\n"
    "  if(done)return;\n"
    "  if(record){note('end',{text,confirmed});record.result=text;record.stopConfirmed=confirmed;el('save').disabled=false}\n"
    "  el('state').textContent=confirmed?'정지 확인':'확인 필요';\n"
    "  el('feedback').textContent='마지막 수신 값 · CPS';\n"
    "  done=true;held=false;el('setup').disabled=check.disabled=true;\n"
    "  el('next').disabled=!confirmed;\n"
    "  result.textContent=text;detail.textContent=confirmed?'정지 회신과 100 ms 간격의 정지 표본 2건 확인':'실제 정지와 전원 차단을 확인해 줘.';\n"
    "  draw();\n"
    "}\n"
    "function lost(){\n"
    "  finish(live?'연결 종료 · 정지 미확인':'연결 종료');\n"
    "  ws.close();\n"
    "}\n"
    "function send(op,suffix){\n"
    "  if(ws.readyState!==1||ws.bufferedAmount)return lost();\n"
    "  awaiting=++q;sentAt=now();\n"
    "  const frame='BV,'+op+',b='+epoch.boot+',s='+epoch.session+',q='+q+suffix;\n"
    "  try{ws.send(frame)}catch{return lost()}\n"
    "  note('request',{q,op,frame});\n"
    "}\n"
    "function cancel(why){\n"
    "  held=false;\n"
    "  if(done||ending)return;\n"
    "  if(!live){\n"
    "    if(prepared){prepared=0;el('setup').disabled=check.disabled=false;check.checked=false}\n"
    "    draw();return;\n"
    "  }\n"
    "  ending=true;stopAt=now();record.stopInput=why;note('stop',{why});draw();\n"
    "  result.textContent='종료 요청 · 정지 확인 중';detail.textContent=why;\n"
    "  send('RELEASE',',sel=1');\n"
    "}\n"
    "function start(){\n"
    "  if(!held||live||ending||done||!prepared||!ready()||!positive(view.k44)||now()-at>=20)return;\n"
    "  if(now()>=prepared||!check.checked||document.hidden||!document.hasFocus())return cancel('expired');\n"
    "  begin=now();live=true;\n"
    "  record={schema:183,mode:'TRK183',wire:'TX1',utc:new Date().toISOString(),...epoch,\n"
    "    initial:JSON.parse(JSON.stringify(plan)),settings:settings(),status:lastStatus,events:[]};\n"
    "  result.textContent='시험 요청 전송';\n"
    "  send('TX1_RUN',',k='+view.k44+',v='+encode(plan));\n"
    "}\n"
    "arm.onclick=()=>{\n"
    "  if(arm.disabled||!check.checked||!ready()||pressed||document.hidden)return;\n"
    "  plan=readPlan();epoch={boot:view.boot,session:view.session,target:plan.dirs[0]==='X'?2:plan.dirs[1]==='X'?1:0};\n"
    "  el('setup').disabled=check.disabled=true;prepared=now()+5000;\n"
    "  result.textContent='G 입력 대기 · 5초';detail.textContent='G를 누르고 있는 동안만 구동 요청';\n"
    "  draw();\n"
    "};\n"
    "check.onchange=el('step').onchange=draw;\n"
    "stopBtn.onclick=()=>cancel('button');\n"
    "window.addEventListener('keydown',e=>{\n"
    "  if(e.code==='Space'&&(prepared||live)){e.preventDefault();cancel('space');return}\n"
    "  if(!e.isTrusted||e.repeat||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey)return;\n"
    "  if(live&&(e.code==='ArrowUp'||e.code==='ArrowDown')){\n"
    "    e.preventDefault();adjust('both',e.code==='ArrowUp'?1:-1);return;\n"
    "  }\n"
    "  if(e.code!=='KeyG'||pressed)return;\n"
    "  pressed=true;\n"
    "  if(prepared&&!live&&!done&&ready()){e.preventDefault();held=true;start()}\n"
    "});\n"
    "window.addEventListener('keyup',e=>{\n"
    "  if(e.code==='KeyG'){pressed=false;if(held)cancel('keyup');draw()}\n"
    "});\n"
    "window.addEventListener('blur',()=>{pressed=false;cancel('blur')});\n"
    "document.addEventListener('visibilitychange',()=>{if(document.hidden)cancel('hidden')});\n"
    "window.addEventListener('pagehide',()=>{cancel('pagehide');ws.close()});\n"
    "function tick(){\n"
    "  if(!done&&now()-at>=200&&view){el('state').textContent='갱신 대기';telemetry(null)}\n"
    "  if(done)return;\n"
    "  if(ending){if(now()-stopAt>=1200)finish('정지 미확인');return}\n"
    "  if(live){\n"
    "    if(!held||!check.checked||document.hidden||!document.hasFocus()||\n"
    "       now()-at>=200||(awaiting&&now()-sentAt>=150))cancel('deadline');\n"
    "  }else if(prepared&&(!ready()||now()>=prepared))cancel('expired');\n"
    "  else if(!prepared&&now()-at>=150)draw();\n"
    "}\n"
    "setInterval(tick,25);\n"
    "ws.onopen=()=>ws.send('HELLO');\n"
    "ws.onerror=ws.onclose=lost;\n"
    "ws.onmessage=e=>{\n"
    "  let x;try{x=JSON.parse(e.data)}catch{return lost()}\n"
    "  if(!x||typeof x!=='object')return lost();\n"
    "  if(x.source==='STM_UART'||x.source==='ESP_ONLY'){\n"
    "    k1Panel.update(x);lastStatus=x;\n"
    "    if(live)note('status',x);\n"
    "    return;\n"
    "  }\n"
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
    "  tick();\n"
    "  if(done)return;\n"
    "  if((prepared||live)&&(x.boot!==epoch.boot||x.session!==epoch.session))return lost();\n"
    "  if(x.kind==='pv_ack'){\n"
    "    if(!live)return;\n"
    "    note('ack',x);\n"
    "    if(ending)return;\n"
    "    if(!awaiting||x.q!==awaiting||x.accepted!==true)return cancel('rejected');\n"
    "    awaiting=0;return;\n"
    "  }\n"
    "  if(x.tx1!==true||x.ar1||x.gd4||x.gd3||x.gd2||x.gd1)return lost();\n"
    "  at=now();view=x;el('state').textContent=x.phase;telemetry(x);\n"
    "  if(!live){\n"
    "    if(prepared&&!ready())return cancel('inputs');\n"
    "    draw();start();return;\n"
    "  }\n"
    "  note('state',x);\n"
    "  if(x.phase==='WAIT'&&awaiting===1)return;\n"
    "  if(x.drive!==true||x.owner!==epoch.session||x.sel!==1||x.ticket!==0||\n"
    "     x.target!==epoch.target||!Number.isInteger(x.echoes)||x.echoes<0||x.echoes>4095)return lost();\n"
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인');\n"
    "  if(x.phase==='LINK_STOP'){\n"
    "    held=false;if(!ending)stopAt=now();\n"
    "    ending=true;result.textContent='출력 종료 · 정지 확인 중';detail.textContent=x.reason;draw();return;\n"
    "  }\n"
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
    "    const p=x.proof47,u=n=>Number.isInteger(n)&&n>=0&&n<=4294967295;\n"
    "    if(!p||p.stage!==3||!positive(p.stm)||!positive(p.stop)||![p.ack,p.first,p.second].every(u)||\n"
    "       ((p.first-p.ack)>>>0)>=400||((p.second-p.first)>>>0)!==100||!zero(x))return finish('정지 미확인');\n"
    "    const why=x.reason==='released'&&record.stopInput?record.stopInput:x.reason;\n"
    "    return finish('종료 · '+why+' · 정지 확인',true);\n"
    "  }\n"
    "  if(x.phase!=='LINK'||!x.fresh)return cancel('state');\n"
    "  if(ending)return;\n"
    "  result.textContent='시험 진행 중 · G 유지';draw();\n"
    "  if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75)\n"
    "    send('TX1_HOLD',',k='+x.k44+',sel=1,v='+encode(plan));\n"
    "};\n"
    "el('save').onclick=()=>{\n"
    "  if(!done||!record)return;\n"
    "  const a=document.createElement('a');\n"
    "  a.href=URL.createObjectURL(new Blob([JSON.stringify(record)],{type:'application/json'}));\n"
    "  a.download='TMR_TRK183_'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
    "};\n"
    "el('next').onclick=()=>{if(done&&record?.stopConfirmed)location.reload()};\n"
    "sync();\n"
    "</script></html>\n";
```

</details>

<a id="file19"></a>

## 19. PC · monitor_c46.py

### 19.1　Monitor.usb

[monitor_c46.py 기존 287~293행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/04_PC_Serial_Control/tools/monitor_c46.py#L287-L293) · [monitor_c46.py 반영 후 308~321행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L308-L321)

<details>
<summary>기존 코드</summary>

```python
                    self.reset()
            elif self.adc is not None and self.adc.stopped and tag in (b"CURRENT_ADC", b"TEMP_AVG", b"K1"):
                raise ValueError("ADC stopped")
            elif tag in (b"MAN181", b"AIR182"):
                require(not self.air_end and not self.ground_end, "manual duplicate")
                self.ground_end = manual181(raw)
            elif tag == b"GND181":
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　USB 이벤트를 시험별로 분류한다.

**연결**　검증된 최종값을 모니터와 CSV에서 사용한다.

**변경**　같은 기동에서 새 4096개 순번 구간은 허용하고 중복·역순 요약은 거부한다.

**교체 범위**　기존 287~293행만 교체하고 앞뒤는 유지한다. [monitor_c46.py 반영 후 308~321행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L308-L321)

```python
                    self.reset()
            elif self.adc is not None and self.adc.stopped and tag in (b"CURRENT_ADC", b"TEMP_AVG", b"K1"):
                raise ValueError("ADC stopped")
            elif tag == b"TRK183":
                summary = track183(raw)
                prev = self.ground_end
                require(not self.air_end and (not prev or
                        (prev.get("gd_outcome") == "track183" and
                         summary["gd_base"] >= prev["gd_base"] + 4096)), "TRK183 order")
                self.ground_end = summary
            elif tag in (b"MAN181", b"AIR182"):
                require(not self.air_end and not self.ground_end, "manual duplicate")
                self.ground_end = manual181(raw)
            elif tag == b"GND181":
```

</details>

### 19.2　Monitor.status

[monitor_c46.py 기존 230~236행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/04_PC_Serial_Control/tools/monitor_c46.py#L230-L236) · [monitor_c46.py 반영 후 251~257행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L251-L257)

<details>
<summary>기존 코드</summary>

```python
                return
            k, pair = msg["k1"], msg["pair41"]
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180", "GND181", "MAN181", "AIR182"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180", "GND181", "MAN181", "AIR182") and pair["drive"] is not True:
                return
            nums = ("boot_id", "stm_age_ms", "stm_t_ms", "last_seq", "drop", "left_pwm",
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　Wi-Fi 기록의 모드와 drive 표시를 검증한다.

**연결**　상태 응답을 USB와 대조하기 전의 검사다.

**변경**　새 프로필을 추가하고 구동 프로필의 drive 조건은 유지한다.

**교체 범위**　기존 230~236행만 교체하고 앞뒤는 유지한다. [monitor_c46.py 반영 후 251~257행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L251-L257)

```python
                return
            k, pair = msg["k1"], msg["pair41"]
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180", "GND181", "MAN181", "AIR182", "TRK183"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180", "GND181", "MAN181", "AIR182", "TRK183") and pair["drive"] is not True:
                return
            nums = ("boot_id", "stm_age_ms", "stm_t_ms", "last_seq", "drop", "left_pwm",
```

</details>

### 19.3　COLUMNS · track183

[monitor_c46.py 기존 46~55행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/04_PC_Serial_Control/tools/monitor_c46.py#L46-L55) · [monitor_c46.py 반영 후 46~76행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L46-L76)

<details>
<summary>기존 코드</summary>

```python
           "j5_status j6_status j5_counts j6_counts").split() + ["gd_" + field for field in GROUND_FIELDS] + [
    "gd_step_ms", "gd_steps", "gd_hit_l_pm", "gd_hit_r_pm", "gd_windows", "gd_outcome",
    "gd_cut_on_hit", "gd_max_wait_ms", "gd_last_pm"]


def elapsed(now, old):
    return (now - old) & UINT32_MAX


def manual181(raw):
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　USB 종료 한 줄을 검증하고 CSV 열을 정한다.

**연결**　STM32의 trk_log와 Monitor.usb 사이에서 부호와 범위를 검사한다.

**변경**　오른쪽 후진 전용 양수 크기로 저장하면 방향과 한쪽 정지가 사라진다. 좌우 최종값과 순변위를 각각 보관한다.

**교체 범위**　기존 46~55행만 교체하고 앞뒤는 유지한다. [monitor_c46.py 반영 후 46~76행](../../../04_PC_Serial_Control/tools/monitor_c46.py#L46-L76)

```python
           "j5_status j6_status j5_counts j6_counts").split() + ["gd_" + field for field in GROUND_FIELDS] + [
    "gd_step_ms", "gd_steps", "gd_hit_l_pm", "gd_hit_r_pm", "gd_windows", "gd_outcome",
    "gd_cut_on_hit", "gd_max_wait_ms", "gd_last_pm", "gd_last_l_pm", "gd_last_r_pm"]


def elapsed(now, old):
    return (now - old) & UINT32_MAX


def track183(raw):
    """Signed final output and net encoder deltas, scoped by the command base."""
    m = re.fullmatch(
        rb"TRK183,base=(\d{1,10}),phase=([1-5]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
        rb"reason=([a-z_]{1,24}),changes=(\d{1,5}),l=(-?\d{1,3}),r=(-?\d{1,3}),"
        rb"dl=(-?\d{1,4}),dr=(-?\d{1,4})\r\n", raw)
    require(m, "TRK183 format")
    base, phase, on, off, end, why, changes, lpm, rpm, dl, dr = (
        v.decode() if i == 5 else int(v) for i, v in enumerate(m.groups()))
    require(0 < base <= UINT32_MAX - 4095 and max(on, off, end) <= UINT32_MAX and
            max(abs(lpm), abs(rpm)) <= 900 and max(abs(dl), abs(dr)) < 2100,
            "TRK183 range")
    if phase == 5:
        require(off == end and (lpm or rpm), "TRK183 output")
    else:
        require(not any((changes, lpm, rpm, on, off, dl, dr)), "TRK183 before PWM")
    return dict(gd_base=base, gd_phase=phase, gd_on=on, gd_off=off, gd_end=end,
                gd_reason=why, gd_updates=changes, gd_last_l_pm=lpm, gd_last_r_pm=rpm,
                gd_last_l_count=dl, gd_last_r_count=dr, gd_outcome="track183")


def manual181(raw):
```

</details>

<a id="file20"></a>

## 20. PC · monitor_c46.html

### 20.1　시험 상태 표시

[monitor_c46.html 기존 233~246행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/04_PC_Serial_Control/tools/monitor_c46.html#L233-L246) · [monitor_c46.html 반영 후 233~252행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L233-L252)

<details>
<summary>기존 코드</summary>

```html
 // Board identity and the MCU stop latch are independent. Neither grants a trial.
 const restart=net&&r.pair==="RESTART",trial=net&&["AIR182","MAN181","GND181","GND180","GND179","AIR048"].includes(r.mode);
 badge("pair",restart?"ESP32 · STM32 재기동 감지 (RESTART)":"보드 대조　"+(net?r.pair:"—"),restart?"warn":"quiet");
 const stopText=!net?"S0 · 미확인":
  r.reason==="ESTOP_ACTIVE"?"S0 잠금 신호 (ESTOP_ACTIVE)":
  r.reason==="ESTOP_LATCHED"?"S0 해제 후 STM32 잠금 유지 (ESTOP_LATCHED)":
  trial&&r.state==="DISARMED"?"STM32 대기 (DISARMED)":
  trial?"STM32 · "+r.state+" / "+r.reason:"S0 잠금 미확인";
 badge("stop",stopText,net&&r.reason!=="ESTOP_ACTIVE"&&r.state!=="DISARMED"?"warn":"quiet");
 if(trial&&(restart||r.state==="FAULT"))problems.push("구동 차단 · "+[restart?"보드 재기동 감지":"",r.state==="FAULT"?r.reason:""].filter(Boolean).join(" · "));
 if(ok&&r.gd_outcome==="air_reverse"){
   badge("drive","오른쪽 후진 종료 · "+r.gd_reason+" · 마지막 −"+r.gd_last_pm/10+"% · 후진 순변위 "+r.gd_last_r_count+"카운트",r.gd_reason==="cancel"?"quiet":"warn");
 }
 else if(net&&r.mode==="AIR182")badge("drive","공중 후진 · 좌 "+r.left_pwm_permille/10+"% / 우 "+r.right_pwm_permille/10+"%","warn");
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　좌우 현재 출력과 종료 원인을 표시한다.

**연결**　Monitor가 생성한 최신 행을 읽는다.

**변경**　다음 시험이 시작됐는데 직전 종료 기록이 현재 출력을 가리는 문제를 피한다.

**교체 범위**　기존 233~246행만 교체하고 앞뒤는 유지한다. [monitor_c46.html 반영 후 233~252행](../../../04_PC_Serial_Control/tools/monitor_c46.html#L233-L252)

```html
 // Board identity and the MCU stop latch are independent. Neither grants a trial.
 const restart=net&&r.pair==="RESTART",trial=net&&["TRK183","AIR182","MAN181","GND181","GND180","GND179","AIR048"].includes(r.mode);
 badge("pair",restart?"ESP32 · STM32 재기동 감지 (RESTART)":"보드 대조　"+(net?r.pair:"—"),restart?"warn":"quiet");
 const stopText=!net?"S0 · 미확인":
  r.reason==="ESTOP_ACTIVE"?"S0 잠금 신호 (ESTOP_ACTIVE)":
  r.reason==="ESTOP_LATCHED"?"S0 해제 후 STM32 잠금 유지 (ESTOP_LATCHED)":
  trial&&r.state==="DISARMED"?"STM32 대기 (DISARMED)":
  trial?"STM32 · "+r.state+" / "+r.reason:"S0 잠금 미확인";
 badge("stop",stopText,net&&r.reason!=="ESTOP_ACTIVE"&&r.state!=="DISARMED"?"warn":"quiet");
 if(trial&&(restart||r.state==="FAULT"))problems.push("구동 차단 · "+[restart?"보드 재기동 감지":"",r.state==="FAULT"?r.reason:""].filter(Boolean).join(" · "));
 if(net&&r.mode==="TRK183"&&(r.state==="ARMED"||r.left_pwm_permille||r.right_pwm_permille||!r.gd_outcome)){
   badge("drive","통합 시험 · 좌 "+r.left_pwm_permille/10+"% / 우 "+r.right_pwm_permille/10+"%","warn");
 }
 else if(ok&&r.gd_outcome==="track183"){
   badge("drive","직전 시험 #"+r.gd_base+" · "+r.gd_reason+" · 좌 "+r.gd_last_l_pm/10+"% / 우 "+r.gd_last_r_pm/10+"%",r.gd_reason==="cancel"?"quiet":"warn");
 }
 else if(ok&&r.gd_outcome==="air_reverse"){
   badge("drive","오른쪽 후진 종료 · "+r.gd_reason+" · 마지막 −"+r.gd_last_pm/10+"% · 후진 순변위 "+r.gd_last_r_count+"카운트",r.gd_reason==="cancel"?"quiet":"warn");
 }
 else if(net&&r.mode==="AIR182")badge("drive","공중 후진 · 좌 "+r.left_pwm_permille/10+"% / 우 "+r.right_pwm_permille/10+"%","warn");
```

</details>

<a id="file21"></a>

## 21. PC · stm32_intellisense.py

### 21.1　inc_contexts

[stm32_intellisense.py 기존 18~31행](https://github.com/pr0ved99/TIL/blob/4af29c013b4458a97778c7a538049bf23dbbaf6c/Projects/Tracked_Mobile_Robot/03_Firmware/tools/stm32_intellisense.py#L18-L31) · [stm32_intellisense.py 반영 후 18~34행](../../../03_Firmware/tools/stm32_intellisense.py#L18-L34)

<details>
<summary>기존 코드</summary>

```python

    gd2 = "-DTMR_GROUND180_ENABLED=1" in uart_args
    pivot = gd2 or "-DTMR_GROUND181_ENABLED=1" in uart_args or "-DTMR_GROUND179_ENABLED=1" in uart_args
    axes = pivot or "-DTMR_AIR182_ENABLED=1" in uart_args
    drive = axes or "-DTMR_AIR48_ENABLED=1" in uart_args
    parent = "uart_mvp_protocol.c"
    previous = ""
    for enabled, child, header, guard in (
        (drive, "air48.inc", "uart_before_air48.h",
         "#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED\n#if TMR_DRIVE_LINK_ENABLED"),
        (axes, "ground179.inc", "air48_before_ground179.h", "#if TMR_AXIS_CONTROL_ENABLED"),
        (gd2, "ground180.inc", "ground179_before_ground180.h", "#if TMR_GROUND180_ENABLED"),
    ):
        if not enabled:
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　편집기에서 .inc의 상위 선언을 함께 읽도록 한다.

**연결**　Debug 빌드로 생성한 UART 컴파일 명령에서 프로필을 확인한다.

**변경**　track183.inc가 ground179.inc 안에서 받는 선언을 전달한다. 실제 컴파일 경로는 건드리지 않는다.

**교체 범위**　기존 18~31행만 교체하고 앞뒤는 유지한다. [stm32_intellisense.py 반영 후 18~34행](../../../03_Firmware/tools/stm32_intellisense.py#L18-L34)

```python

    gd2 = "-DTMR_GROUND180_ENABLED=1" in uart_args
    pivot = gd2 or "-DTMR_GROUND181_ENABLED=1" in uart_args or "-DTMR_GROUND179_ENABLED=1" in uart_args
    track = "-DTMR_TRACK183_ENABLED=1" in uart_args
    axes = pivot or track or "-DTMR_AIR182_ENABLED=1" in uart_args
    drive = axes or "-DTMR_AIR48_ENABLED=1" in uart_args
    parent = "uart_mvp_protocol.c"
    previous = ""
    for enabled, child, header, guard in (
        (drive, "air48.inc", "uart_before_air48.h",
         "#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED\n#if TMR_DRIVE_LINK_ENABLED"),
        (axes, "ground179.inc", "air48_before_ground179.h", "#if TMR_AXIS_CONTROL_ENABLED"),
        (track, "track183.inc", "ground179_before_track183.h",
         '#if TMR_GROUND180_ENABLED\n#include "ground180.inc"\n#elif TMR_TRACK183_ENABLED') if track else
        (gd2, "ground180.inc", "ground179_before_ground180.h", "#if TMR_GROUND180_ENABLED"),
    ):
        if not enabled:
```

</details>

<a id="file22"></a>

## 22. STM32 · .cproject

### 22.1　CubeIDE Debug · 임시 옵션

.cproject 로컬 · 기존 44~45행 · [.cproject 반영 후 44~45행](../../../03_Firmware/stm32_uart_mvp/.cproject#L44-L45)

<details>
<summary>기존 코드</summary>

```xml
									<listOptionValue builtIn="false" value="TMR_AIR48_ENABLED=0"/>
									<listOptionValue builtIn="false" value="TMR_AIR182_ENABLED=1"/>
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　STM32 Debug에서 프로필을 선택한다.

**연결**　모터 하위 모듈을 포함한 모든 번역 단위에 적용한다.

**변경**　AIR182만 TRK183으로 바꾼다. Release와 다른 로컬 옵션은 유지한다.

**교체 범위**　기존 44~45행만 교체하고 앞뒤는 유지한다. [.cproject 반영 후 44~45행](../../../03_Firmware/stm32_uart_mvp/.cproject#L44-L45)

```xml
									<listOptionValue builtIn="false" value="TMR_AIR48_ENABLED=0"/>
									<listOptionValue builtIn="false" value="TMR_TRACK183_ENABLED=1"/>
```

</details>

<a id="file23"></a>

## 23. ESP32 · CMakeLists.txt

### 23.1　ESP-IDF main · 임시 옵션

CMakeLists.txt 로컬 · 기존 10~10행 · [CMakeLists.txt 반영 후 10~10행](../../../03_Firmware/esp32_wifi_link/main/CMakeLists.txt#L10-L10)

<details>
<summary>기존 코드</summary>

```cmake
target_compile_definitions(${COMPONENT_LIB} PRIVATE TMR_AIR182_ENABLED=1 TMR_AIR48_ENABLED=0)
```

</details>

<details>
<summary>변경 이유와 교체 코드</summary>

**역할**　ESP32 프로필을 선택한다.

**연결**　UART와 웹 화면을 동시에 선택한다.

**변경**　STM32와 일치하게 AIR182만 TRK183으로 바꾼다.

**교체 범위**　기존 10~10행만 교체하고 앞뒤는 유지한다. [CMakeLists.txt 반영 후 10~10행](../../../03_Firmware/esp32_wifi_link/main/CMakeLists.txt#L10-L10)

```cmake
target_compile_definitions(${COMPONENT_LIB} PRIVATE TMR_TRACK183_ENABLED=1 TMR_AIR48_ENABLED=0)
```

</details>
