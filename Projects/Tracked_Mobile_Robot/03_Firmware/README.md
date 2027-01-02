# 펌웨어 앱과 검사 안내

**1/3 마감**　[설치 후 확인 범위](../docs/verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md)　ROS 2 지면 거리 제한 변경 후 USB 단독 기동과 수동 전진 2초를 확인했다. 최종 누계는 양쪽 모두 기존 2,100카운트 미만이다. 이후 펌웨어 변경은 없다.

**1/2 마감 · [STM32 빌드와 Run](../docs/verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)**　[ROS 2 지면의 거리 제한 변경](tests/common_drive/ros_ground_travel.md)을 새 Debug ELF에서 확인했다. 사용자가 STM32 Run을 완료했다. ESP32는 1월 1일 설치판이다. 10~17차는 모두 변경 전 주행이다. 변경 후 [USB 단독 기동](../assets/logs/sensor_design/2027-01-02_dv1_ground_usb/README.md)에서 상태 응답 274건 모두 MATCH였다. 실물 구동은 미검증이다.

**1/1 오후 · [TRK183 설치 확인](../assets/logs/sensor_design/2027-01-01_drive_refactor/README.md)**　사용자가 두 보드를 빌드하고 설치했다. 두 보드 재연결 후 약 75초간 준비 잠금과 좌우 0을 확인했다. [이후 실물 10차](../assets/logs/sensor_design/2027-01-01_drive_refactor/ros2_turn_10/README.md)에서 2초 시간 종료와 정지를 확인했고 PC 반납은 미확인이다. 아래 12/31 주행 결과는 변경 전 버전의 기록이다.

**현행 코드 한 줄씩 읽기**　[우회전 목표 −500 CPS에서 오른쪽 듀티 −155‰까지](tests/common_drive/drive_pi_walkthrough.md)에서 방향 부호를 다루는 이유와 적분이 출력에 더해지는 순서를 확인한다.

**이름 찾기**　[주행 파일 5개와 함수 14개 대조표](TRK183_Drive_Names_ko.md)에서 이전 이름과 새 이름, 단위, 호출 순서를 확인할 수 있다.

**복습 시작 · [PI 우회전 한 번을 따라가는 순서](TRK183_Cleanup_Audit_ko.md)**　실제 PI는 STM32의 [track_compute_duty_permille](stm32_uart_mvp/Core/Src/track_controller.inc#L70-L99)에서 계산한다. [파일별 확인표](TRK183_File_Inventory_ko.md)에서 현재 코드와 이전 시험 전용 코드를 구분할 수 있다. 이전 듀티 시험은 [별도 파일](stm32_uart_mvp/Core/Src/duty_bench.inc)로 옮겼다. [UART 파일의 세 줄](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1074-L1076)에서 포함 조건을 볼 수 있다.

**1/1 · UART 통신 읽기**　[정상 PING과 DISARM](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1078-L1118)을 먼저 본다. [오류 시험 13개](stm32_uart_mvp/Core/Src/uart_fault_test.inc)는 TRK183에서 제외된다. [분리 근거와 검증](TRK183_Cleanup_Audit_ko.md) 8절에 설정별 동작을 정리했다.

**ESP32 화면 읽기**　[선택기 8줄](esp32_wifi_link/main/ui/duty_page.inc#L1-L8)에서 [현재 TRK183 화면](esp32_wifi_link/main/ui/track_control_page.inc), [공중·지면 시험 화면](esp32_wifi_link/main/ui/air48.inc), [이전 TMR 176 화면](esp32_wifi_link/main/ui/duty176.inc)으로 나뉜다. 전처리 조건과 8개 설정의 비교 결과는 [복습 문서](TRK183_Cleanup_Audit_ko.md) 7절에 있다.

**12/31 · [설치판과 검증 71](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　브라우저와 ROS 2가 [DV1 PI](tests/common_drive/drive_runtime.md)를 공유한다. STM32 62ba191f는 [종료 회신](tests/common_drive/drive_off_order.md)을 먼저 보낸다. ESP32는 32eed90d다. 마지막 SET 거절 관련 변경은 PC에만 적용했다.

**[TRK183 펌웨어 구조와 주행 명령 추적](TRK183_Firmware_Map_ko.md)**　`uart_mvp_protocol.c`에서 TX1 분기를 찾고, 브라우저 요청이 좌우 PWM이 되는 과정과 출력 종료 후 정지 확인을 따라간다. [PC 재현](tests/track_183/trace_tx1.py) · [DV1 수신 형식 안내](tests/common_drive/wire_rx.md)

**12/31 · [STM32 K1·자이로 전송 순서 수정](tests/common_drive/k1_priority.md)**　TRK183 주행 중 두 표본이 겹치면 표본 나이와 전송 시간을 비교한다. 응답·TEL 우선과 50 ms 표본 기한은 유지한다. 사용자 Run 후 [카펫 PI 4차](../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_04/README.md)에서 K1과 자이로 각 17건이 일치했다. 422 ms에 `apply_late`로 중단했다.

**12/31 · [DV1 목표 갱신 대기 수정](tests/common_drive/dispatch_wake.md)**　ESP32 수정본의 [설치와 준비 잠금](../assets/logs/sensor_design/2026-12-31_common_drive/dispatch_idle/README.md)을 확인했다. STM32의 200 ms 기한은 유지했다. [카펫 PI 우회전](../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_03/README.md)에서 목표 19번까지 적용했고 K1 표본 누락으로 614 ms에 중단했다.

**12/30 초기 기록 · [실물 TRK183과 DV1 개발 범위](../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[통합판](tests/track_183/README.md)에 PI 설정과 STM32 종료 표시를 설치했다. 당시 [DV1 공통 코드](tests/common_drive/wire_common.md)는 PC에서만 검사했다.

**12/29 · [검증 69](../docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　현재 두 보드의 로컬 설정은 `TMR_TRACK183_ENABLED=1`, `TMR_AIR48_ENABLED=0`이다. [TRK183 통합 화면](tests/track_183/README.md) · [속도 목표와 실측 차단](tests/track_183/speed_target_8000.md) · [설치 대조](../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/README.md). 구동 가능하며 C-78은 ADC 진단 당시의 이력이다.

## 12/28 · [센서 전용 설치판과 C-88 소스](../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)

| 구분 | 확인한 설정 |
|---|---|
| ESP32 | C-76에서 임시 구동 정의를 제거한 SENSOR로 설치했다. C-78 설치 뒤 마지막 관측은 RESTART·구동 차단이었다. |
| STM32 설치판 | [C-78](tests/adc_raw_c78/README.md) `7fd89db1`의 로컬 Debug에서 `TMR_AIR48_ENABLED=0`, `TMR_ADC_QUALITY_ENABLED=1`, `TMR_ADC_RAW_ENABLED=1`을 사용했다. |
| STM32 저장소 | [C-88](tests/adc_capture_c88/README.md) `956041df`는 `TMR_ADC_CAPTURE88_ENABLED=0`이 기본값이다. PC에서만 검사했고 보드 빌드·설치는 하지 않았다. |

구동과 ADC 진단을 동시에 켤 수 없다. 아래 공중 시험판과 운용 기록은 해당 날짜 기준이다.

## 12/27 · C-67 설치판

12/27 공중 시험은 C-67 `39e3a544` 설치판에서 진행했다. 그때 화면 제목은 C-48이었고 양쪽에 `TMR_AIR48_ENABLED=1`을 적용했다. 이후 C-76에서 센서 전용 구성으로 전환했다. [설치 대조](../assets/logs/pcb_design/2026-12-22_first_board/air_start_c67/README.md) · [검증 67](../docs/verification/67_RevA3_C69_2026-12-27_ko.md)

[C-64 정지 조건](tests/air_stop_c64/README.md)과 [C-67 첫 선택 진단](tests/air_start_c67/README.md)을 적용했다. 미기동이 재발하면 같은 기동의 JSON `start67`에서 `sent`·`tx`·`check`·`why`와 USB 최초 중단 사유를 대조한다. 아래 버전과 다음 작업은 각 날짜 당시 기준이다.

## 12/24 · 설치판 C-48과 저장소 기본값

[두 보드 설치](../assets/logs/pcb_design/2026-12-22_first_board/air_drive_c48/README.md)는 `e60d9b2f`에 `TMR_AIR48_ENABLED=1`을 양쪽에 지정했다. 임시 옵션을 제거한 소스의 기본 경로는 C-47 구동 차단이다. C-48의 90‰·5초 공중 단측 전진은 실물 구동 전이다. 전류·온도는 범위를 확인하고 기록하며 과전류·과열 자동 차단 기능은 없다.

[센서 통합](tests/sensor_link_c39/README.md) · [BNO085 INT·RST](tests/imu_c45/README.md) · [C-48 소스와 검사](tests/air_drive_c48/README.md) · [C-49b 실측과 C-49c 모의 판정](../docs/verification/65_RevA3_C49_2026-12-24_ko.md)

## 12/23 당시 설치판

- STM32 [C-29](tests/current_adc_c29/README.md) `8709c958`은 구동을 차단한다. J3·J4 평균을 K1과 같은 ADC 블록에서 읽고 `CURRENT_ADC`를 USB로 보낸다.
- ESP32 [C-25](tests/k1_voltage_c25/README.md) `0ffb0ff0`은 J7·J8 전압과 판정 사유를 표시한다. [C-31 전류](../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)는 PC에서 계산했다.
- [기동 상태와 오류 누적](tests/k1_voltage_c28/README.md)은 별도 점검으로 남겼다. 다음 후보는 J5·J6 온도 기록이다. 아래 주행 설정은 과거 시험용이다.

## 12/21 · 159 화면과 공중 좌회전 출발 보정

두 보드에 적용한 소스는 f8d9ad9c다. 공중 전용 GLL5는 왼쪽 후진만 9.5%로 출발한다. 기존 좌회전 GAA5는 양쪽 9%로 출발한다. 첫 PI 이후에는 같은 목표 속력 400 CPS와 출력 상한 10%를 쓴다. 저장된 GLL5 열 건에서 470쌍의 PWM을 재현했다.

[159 구현](../assets/logs/sensor_design/2026-12-21_sensor_link_159/README.md) · [공통 설정](shared/ground_pi.def) · [실측 10건](../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · [검증 59](../docs/verification/59_Pivot_PI_2026-12-21_ko.md)

## 12/21 당시 · SENSOR-LINK-145 · 제자리 회전 PI 반영 · 두 보드 빌드 파일 대조

[7개 파일의 함수별 교체 안내](tests/ground_pi_145/README.md) · [모의 검사와 각도 판독](../assets/logs/sensor_design/2026-12-21_sensor_link_145/README.md). 직진 PI에 좌우 방향을 따로 적용하는 코드를 반영하고 PC에서 저장본을 검사했다. STM32 실행 파일에 회전 코드가 있고 ESP32가 제공한 145 화면이 빌드 파일과 일치했다. STM32 설치판은 화면만으로 구분할 수 없다.

## 12/20 · 직진 PI 펌웨어 구조와 수정 위치

[기능별 파일·함수 안내](tests/refactor_rf26/README.md) · [속도·시간·카운트 설정](shared/ground_pi.def) · [PC 비교 결과](tests/refactor_rf26/results.txt)

RF-2~6에서 ESP32 화면과 시험 처리를 나누고, 두 보드의 제어 모드와 목표 표를 공유했다. STM32는 명령별 처리를 분리했다. PC에서 변경 전과 대조한 결과 새 실패가 없었다. 사용자가 두 보드를 빌드했고 [실행 파일과 화면을 확인했다](tests/refactor_rf26/build.json). 두 보드에 설치한 뒤 [공중·대리석·카펫 9건](../assets/logs/sensor_design/2026-12-20_sensor_link_137/README.md)에서 PWM 423쌍이 PC 계산과 일치했다.

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [소스 위치와 원본](../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md) · [실측 그래프 PDF](../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf)

104회차 전용 메뉴에서 STM32가 왼쪽 목표를 500 CPS로 두고 오른쪽 목표만 보정마다 15씩 320까지 낮춘다. ESP32는 목표와 순번을 대조한다. 105회차는 공중 전진 5초, 9% 출발, 10% 상한으로 47회 보고와 정지 확인을 마쳤다. 70회차 설명·비교 PDF와 PC 검사 결과는 당시 버전 기준이다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[두 보드 변경점](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 두 보드에 54회차 설치

사용자가 두 프로젝트를 빌드하고 두 보드에 54회차를 설치했다. ESP32 화면 21,454바이트가 빌드와 일치했다. 후진 탐색에서만 유효한 정지 표본이 1초간 이어지면 미출발을 남기고 다음 단계로 진행한다. 회전 중 정지·표본 이상·키 해제·통신 유실은 중단한다. 후진 증가 시험은 좌우 모두 −40‰에서 작은 움직임이 발생해 중단됐다. 사용자 선택에 따라 전진·후진 모두 100→40‰ 감속으로 비교했다.

[실측 비교 PDF](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 설치판

STM32와 ESP32에 공중 구동 시험을 설치했다. 선택한 궤도만 구동한다. 반대편 움직임과 응답 불일치는 중단 사유다. 100‰ 제한과 300 ms 정지 확인을 유지한다. [PC 검사](tests/README.md) · [ESP32 경로](esp32_wifi_link/README.md)

[검증 55](../docs/verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/15 마감**　저속 PAGE를 포함한 ESP-IDF v6.0.2 빌드가 통과했다. 마지막 실물 확인은 기존 곡선 키 버전이다. 새 버전은 플래시 전이다.

[21~35회차 결과와 한계](../docs/verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [PCB 수령·검수](../docs/verification/51_RevA3_First_Board_Inspection_ko.md) · [일정](../docs/plans/2026-11-27_TMR_Daily_Plan_ko.md)

### 회차별 기록

**12/15 새벽 · [SENSOR-LINK-35](../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)**　[ESP32 저속 시험 화면](../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [교체 코드](../assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt)　PC에서 정상 24개 조합과 중단·오류 45개를 확인했다. 사용자가 PAGE를 반영했고 저장본 PC 검사를 통과했다. ESP-IDF 빌드 성공, 앱 파티션 12% 여유. 플래시와 실물 시험은 남았다.

**12/14 실물 시험 당시 설정**　[STM32 설정](stm32_uart_mvp/Core/Inc/main.h#L89-L91)은 센서 시험 구동 차단 0U, 자이로 송신 1U, USB 진단 1U다. ADC 전용 시험은 0U다. ESP32 모드 3·STM UART 1에서 곡선 단축키와 C1을 같이 쓴다. [실물 범위](../docs/verification/53_Room_Map_and_WiFi_2026-12-14_ko.md) · [그림 학습](../assets/logs/sensor_design/2026-12-14_sensor_link_20/TMR_WiFi_AMCL_ko.pdf)

### 초기 무구동 시험

**12/13 당시 실행**　STM32 `TMR_SENSOR_LINK_BENCH_ENABLED=1U`, ADC 벤치 0. ESP32 `C1_INFO_BENCH_MODE=3`, `C1_COMBINED_STM_UART=1`. 무구동 상태에서 엔코더 TEL과 자이로를 공유기로 전달했다. [실물 대조](../assets/logs/sensor_design/2026-12-13_sensor_link_03/README.md) · [학습 PDF](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Sensor_Link_ko.pdf)

### 이전 시험 이력

**12/12 ESP32-S3.** C1 전용 UART2에서 받은 스캔을 공유기 STA의 HTTP로 보냈다. [ESP 벤치 설정](esp32_wifi_link/README.md)과 PC 로그를 함께 보관했다. [12/12 기록](../docs/progress/2026-12-12_progress.md)

**12/09 BNO085.** B2 리셋에서는 첫 자이로 표본이 3/3회, USB 전원 재연결에서는 0/3회 수신됐다. USB 재연결에서는 ADC 블록은 이어졌고 자이로에서 1초 타임아웃이 발생했다. [UART 원본과 재개점](../docs/progress/2026-12-09_progress.md)

**11/27 재개점.** Gazebo GATE-02와 SIM-06 세 채널 재생을 마쳤다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 12/08에 상태 B의 60.2초 연속 수신과 TIM2 중단·복구를 확인했다. [측정 기록](../docs/progress/2026-12-08_progress.md) [7채널 벤치 실측](../docs/verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [현재 인수인계](../docs/handoff/CURRENT_SESSION_CONTEXT.md) [11/24 실측과 재개점](../docs/progress/2026-11-24_progress.md)

**주행 앱 이력 · 2026-11-12.** 10/23 지상1m 거리 기록, 10/24 새 UI 플래시 사용자 보고와 통합 시연, 11/5 외부 전류·온도 관측을 연결한다. 현재 앱은 STM `stm32_uart_mvp`와 ESP `esp32_wifi_link`이며 이번 점검에서 MCU 소스·빌드/플래시는 변경하지 않았다. 이후 11월 ADC 시험 이미지는 모터 초기화 전에 7채널 ADC를 읽고 DMA 블록 평균을 USART2로 출력했다(`TMR_ADC_BENCH_ENABLED=1U`). [현재 판정](../docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md).

**10/23 전원 재설정 후 관측 이력:** 전원 재설정 후 두 보드 연결 전압5.02V, 로봇 최종 실측 중량3.25kg(사용자 보고). 새 로그153.124초/전·후진·좌우회전16개 비영 명령 구간에서 집중·버튼 유지 중 지연성 DISARM0건, TEL 최대126.3ms(비영 명령120ms), 제어 상태 최대80.1ms다. 이전 전진/좌회전 정지 근처 TEL287.9/219.2ms보다 긴 공백이 줄었지만 재부팅도 동반되어 전압 인과관계는 OPEN이다. MCU 소스/제한값·빌드/플래시 변경 없음. 전체 인수와 별개다.

## 앱 선택과 검증 이력

| 프로젝트 폴더 | 역할·진입점 | 확인한 상태 |
| --- | --- | --- |
| [stm32_uart_mvp](stm32_uart_mvp/) | [main.c](stm32_uart_mvp/Core/Src/main.c)와 [UART 프로토콜](stm32_uart_mvp/Core/Src/uart_mvp_protocol.c). 명령·timeout·출력 안전 판단 | 12/14 구동·자이로 동시 실행. 과거 주행 앱에서 지상 주행·정지·count 거리 및 10/24 시연 근거 확보. 전체 인수·ADC 구현과 별개 |
| [esp32_wifi_link](esp32_wifi_link/README.md) | [wifi_link_main.c](esp32_wifi_link/main/wifi_link_main.c). STM TEL을 WebSocket으로 전달하고 브라우저 PING/DISARM을 UART 응답과 연결 | **12/14 센서 통합·곡선 키 조종 확인**. 10/18 지상 주행·10/20 count/ARM 연동, 10/21 공중 목표 거리·거리 JSON,10/23 지상1m·10/24 새 UI 플래시/시연·11/5 외부 계측 회차. 보드 이미지 해시 확인은 별도 |
| [esp32_uart_bridge](esp32_uart_bridge/README.md) | [uart_bridge_main.c](esp32_uart_bridge/main/uart_bridge_main.c). 기존 UART bring-up·모터 시험 콘솔 | 별도 앱의9/30 M2_RUN 수동 hook1U와 default-off30 PASS/1 FAIL 이력. Wi-Fi 앱의 설정이 아님. hook 복구·해당 앱 재빌드/플래시·release는 별도 |
| [esp32_examples](esp32_examples/README.md) | Hello World·FreeRTOS·STA·HTTP·WebSocket 단계별 연습 | 각 하위 폴더가 별도 ESP-IDF 프로젝트. 예제 플래시는 ESP의 실행 앱을 바꾸며 실제 Wi-Fi/UART 연동 검증과 구분 |

과거 W5는 두 보드 USB·LiPo 미연결 시험이었다. 이후 배터리 단독 운용을 확인했고 최근 11/5 회차 종료의 전원 분리 완료를 사용자가 보고했다. [근거](../assets/logs/mvp_measurements/2026-11-05_external_current_temperature_air_run01/README.md).
UART 탈거·보드 탈거나 다음 연결 상태는 추정하지 않는다. 전원·배선·플래시 작업은 사용자가 해당 Gate 조건에 맞춰 수행한다.

## ARM/CMD 모듈과 실행 경로

다섯 제어 모듈과 main이 [CMake](esp32_wifi_link/main/CMakeLists.txt)에 등록돼 있고, 브라우저→HTTP 접수→executor→UART→ACK/TEL→브라우저 흐름이 연결돼 있다. 현재 Wi-Fi 제어는 **ZERO_ONLY=0U의 방향 입력 모드**다. 누적 count는 signed64 값의 JSON10진 문자열이며 sample/ARM 유효성·시각·seq를 같이 전달한다. STM newlib-nano 제약은 수동 int64 문자열 변환과 `%s`로 대응했다. ARM/첫zero 확인 후 현재 입력을 전달한다. [보고서38](../docs/verification/38_WiFi_Nonzero_Disconnected_Motor_Bench_Closeout_2026-10-17_ko.md) 범위의 모터 분리 검증을 마쳤다.

| 파일 | 담당하는 일 | 근거와 범위 |
| --- | --- | --- |
| [wifi_link_main.c](esp32_wifi_link/main/wifi_link_main.c) | 실제 태스크·소켓·UART·내장 PAGE 연결 | main C42의 기존 기록과 10/24 PAGE 중복 제외105 PC 검사 기록. 현재 검사 범위는 tests README를 따름 |
| [contract](esp32_wifi_link/main/wifi_control_contract.c) | 문자열·필드·범위 검사 | 저장본 PC15 이력 |
| [ticket](esp32_wifi_link/main/wifi_control_ticket.c) | 일회용 제출 기회·식별·만료 검사 | 저장본 PC12 이력 |
| [owner](esp32_wifi_link/main/wifi_control_owner.c) | 제어 연결·세대 예약/대조/해제 | 저장본 PC9 이력 |
| [state](esp32_wifi_link/main/wifi_control_state.c) | ARM→zero 확인→ACTIVE, 취소·STOPPING/BLOCKED | 저장본 PC27 이력 |
| [executor](esp32_wifi_link/main/wifi_control_executor.c) | 접수·프레임 준비·송신 결과·응답 연결 | 저장본 PC17 이력 |

10/16 STM CAN 줄 폐기와 ESP DISARM CAN+LF를 적용하고 부분 CMD/ARM 실물 폐기·복원을 확인했다. 10/17 AC-S01~08 선택 zero-only 실물 시나리오를 마감했다. [보고서37](../docs/verification/37_Zero_Only_ACS_Bench_Closeout_2026-10-17_ko.md) 참조. 현재 ESP mode0·STM 시험 switch14개0U이며 source hash와 바이너리 readback은 구분한다. 전체 세부 오류·nonzero 구동 수용은 별도다.

구현 이유와 예제는 [STM·ESP 교과서](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/README.md)에 있다. 날짜별 코드 입력 안내는 해당 당시 판본이며 최신 소스를 덮어쓰는 용도로 사용하지 않는다.

## 빌드와 검사 시작점

- STM32는 `stm32_uart_mvp`를 STM32CubeIDE로 가져온다. 현재 `.ioc`와 USER CODE를 유지하고 사용자 빌드/플래시 결과를 기록한다.
- 현재 ESP 앱은 VS Code에서 **`esp32_wifi_link` 폴더**를 프로젝트로 열고 [해당 빌드 안내](esp32_wifi_link/README.md#빌드검사)를 따른다. UART bridge나 예제 폴더에서 빌드한 결과와 구분한다.
- PC 검사는 [tests README의 종류와 선택](tests/README.md#검사-종류와-선택)을 따른다. native C에는 TCC/GCC, PAGE 검사에는 Node.js가 필요하며 의존성 부재의 SKIP은 PASS가 아니다.
- 빌드/플래시 식별값·원본 로그·화면·관측 조건은 [증거 보존 절차](../docs/verification/EVIDENCE_CAPTURE_GUIDE_ko.md)를 따른다. 개인 Wi-Fi header는 Git에서 제외한다.

## 다음 작업

[현재 인수인계](../docs/handoff/CURRENT_SESSION_CONTEXT.md)에 따라 [147회차 공중 좌회전 중단](../assets/logs/sensor_design/2026-12-21_sensor_link_147/README.md) 이후의 S0 입력을 모터 전원이 차단된 상태에서 대조한다. 첫 PI 보정 전부터 좌우 진행량 차이가 커진 원인을 확인한다. [기능과 검증 실습](../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/README.md)에서 두 UART의 역할을 먼저 확인할 수 있다.

코드/배선 변경이나 실패가 없는 완료 시험은 반복하지 않는다.
