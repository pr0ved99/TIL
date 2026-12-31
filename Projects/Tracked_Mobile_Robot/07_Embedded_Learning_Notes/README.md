# Embedded Learning Notes

**1/1 · [STM32가 −500 CPS 목표를 PWM으로 바꾸는 과정](../03_Firmware/tests/common_drive/drive_pi_walkthrough.md)**　오른쪽 실측값이 −460 CPS일 때 첫 두 구간의 듀티와 적분을 계산해 본다. 예전 함수명은 [이름 대조표](../03_Firmware/TRK183_Drive_Names_ko.md)에서 찾을 수 있다.

**12/31 · [주행 코드 읽기](../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[공통 PI 흐름](../03_Firmware/tests/common_drive/drive_runtime.md)과 [종료 회신 순서](../03_Firmware/tests/common_drive/drive_off_order.md)로 PWM 종료와 엔코더 정지, 제어권 반납 시점을 구분한다.

**12/30 · [통신과 제어 흐름](../docs/verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[공통화 전후](../03_Firmware/tests/common_drive/wire_common.md)를 비교하며 메시지별 판정과 공통 길이·CRC 처리의 경계를 확인한다.

**12/29 · [검증 69](../docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[PWM·엔코더·전류 실측](../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md)에서 출력 명령이 유지돼도 실제 회전이 멎는 사례와 [PI 기본 듀티 계산](../03_Firmware/tests/track_183/speed_target_8000.md)을 비교한다.

**12/28 · [검증 68](../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[100 ms 평균이 같은 두 입력](../assets/logs/pcb_design/2026-12-22_first_board/adc_budget_c75/README.md)을 비교한 뒤 [C-78 실측](../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html)과 [C-88 저장·전송 코드](../03_Firmware/tests/adc_capture_c88/README.md)를 읽는다.

**12/27 · [검증 67](../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　[출력 0 이후 작은 감소를 판정하는 코드](../03_Firmware/tests/air_stop_c64/README.md)와 [첫 선택 시한](../03_Firmware/tests/air_start_c67/README.md)을 실측과 대조한다.

**12/24 · [센서와 정지 판단](../docs/verification/65_RevA3_C49_2026-12-24_ko.md)**　[온도 입력의 저항별 변화](../assets/logs/pcb_design/2026-12-22_first_board/temperature_c33/README.md)와 [BNO085 기동 복구](../03_Firmware/tests/imu_c45/README.md)를 먼저 보고, [공중 시험 코드](../03_Firmware/tests/air_drive_c48/README.md)에서 선택 허가와 출력 조건을 구분한다.

**12/23 · 전류 센서 영점**　[검증 60](../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md)과 [두 기동의 측정 구간](../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md)을 따라가며 채널별 영점을 빼는 이유와 표시 차이·절대 정확도의 차이를 확인할 수 있다.

## 12/21 · 출발 듀티와 PI 기본 듀티 구분하기

출발 설정은 첫 속도 보정 전까지 영향을 준다. 이후에는 기본 듀티에 현재 오차와 누적 오차 보정이 더해진다. 두 구간의 진행량을 따로 비교한 실측을 먼저 읽는다.

[검증 59](../docs/verification/59_Pivot_PI_2026-12-21_ko.md) · [실측 10건](../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · [PI 계산식](../assets/logs/sensor_design/2026-12-21_sensor_link_158/model.py)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [소스 위치와 원본](../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md) · [실측 그래프 PDF](../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf)

104회차 전용 메뉴에서 STM32가 왼쪽 목표를 500 CPS로 두고 오른쪽 목표만 보정마다 15씩 320까지 낮춘다. ESP32는 목표와 순번을 대조한다. 105회차는 공중 전진 5초, 9% 출발, 10% 상한으로 47회 보고와 정지 확인을 마쳤다. 70회차 설명·비교 PDF와 PC 검사 결과는 당시 버전 기준이다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[두 보드 변경점](06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · 공중 실측과 모의 예시

실측 비교표는 8회 감속 기록에서 마지막으로 1초를 채운 값을 읽는다. 판정 그림은 가상의 후진 증가 예시다.

[실측 비교 PDF](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 출발과 유지가 다른 이유

[펌웨어 교과서 보충 실습](06_STM32_ESP32_Firmware_Textbook/README.md)에서 좌우 실측 곡선, 출발 실패, 정지 확인 기한을 살펴본다.

[검증 55](../docs/verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/15 마감**　정지에서 50으로 시작한 경우와 이미 회전 중 50으로 낮춘 경우를 비교한다. 같은 요청에서 다른 결과가 나올 수 있다.

[저속 실습](06_STM32_ESP32_Firmware_Textbook/README.md) · [21~35회차 결과와 한계](../docs/verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [PCB 수령·검수](../docs/verification/51_RevA3_First_Board_Inspection_ko.md) · [일정](../docs/plans/2026-11-27_TMR_Daily_Plan_ko.md)

### 회차별 기록

**12/15 새벽 · [SENSOR-LINK-35](../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)**　[ESP32 저속 시험 화면](../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [교체 코드](../assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt)　PC에서 정상 24개 조합과 중단·오류 45개를 확인했다. 사용자가 PAGE를 반영했고 저장본 PC 검사를 통과했다. ESP-IDF 빌드 성공, 앱 파티션 12% 여유. 플래시와 실물 시험은 남았다.

**12/15 새벽 · [SENSOR-LINK-34](../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md)**　[모의 화면](../assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.png)　정지 출발·출력 하향의 정상 24개 조합과 예외 29개를 PC에서 검증했다. 이 모형을 바탕으로 35회차 조종 화면을 설계했다.

**12/14 밤 · [SENSOR-LINK-33](../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)**　[출발과 회전 유지 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png)　5%에서 정지 후 출발한 근거가 부족하다. 기존 직진 입력의 좌우 출력을 양방향 100단계씩 계산했다. 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-32](../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)**　[궤도와 차체 속도 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_32/compare.html)　전진 100 mm/s 요청에서 엔코더 81.5, LiDAR 80.9 mm/s가 중앙값이었다. 회전 중 밀림과 안쪽 궤도 카운트 정체를 구분했다. PC 후보의 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-31](../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)**　[Nav2 입력과 PWM 방향 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_31/compare.html)　PC에서 7회 주행의 이동 입력 844개를 530개 CMD로 변환하고 취소·갱신 중단·재연결을 모사했다. 일부 조합에서 궤도 목표와 PWM 부호가 반대여서 PC 후보에서 차단했다. 실물 전송은 보류한다.

**12/14 밤 · [SENSOR-LINK-30](../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)**　[취소 전후 비교](../assets/logs/sensor_design/2026-12-14_sensor_link_30/compare.html)　가상 주행 6회 중 2회에서 취소 후 전진 값이 다시 나왔다. 최종 출력을 먼저 닫아 Gazebo 쪽에서 받은 취소 후 명령 549개 모두 0을 확인했다.

**12/14 밤 · [ROOM-02 비교 화면](../assets/logs/sensor_design/2026-12-14_sensor_link_29/compare.html)**　[밀림 보정 후보](../assets/logs/sensor_design/2026-12-14_room_02_slip/README.md)로 회전 구간 SLAM과 AMCL 간 최대 차이가 18.63 → 2.80 cm로 줄었다. [29회차 Nav2 가상 주행](../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)은 별도로 3회 도착, 평균 오차 2.85 cm였다. 취소 직후 전진 명령 1건이 더 관측됐다. 실물 적용은 보류한다.

**12/14**　[그림 2쪽 · 수신 지연과 AMCL](../assets/logs/sensor_design/2026-12-14_sensor_link_20/TMR_WiFi_AMCL_ko.pdf) · [원본과 재현](../assets/logs/sensor_design/2026-12-14_sensor_link_20/README.md)

[ROOM-02 재매핑과 통신 분석](../assets/logs/sensor_design/2026-12-14_room_02/README.md)　사용자가 거울과 가림막 위치를 표시했다. 주행 중 414 ms 수신 공백을 두 경로로 보완했다. [새 지도 AMCL 재생](../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)에서 회전 중 밀림을 확인했다. [Space 해제 경로](../assets/logs/sensor_design/2026-12-14_space/README.md)를 PC에서 검증했다. 사용자 설명에 따라 Space 재시험을 생략한다.

### 이전 기록

**12/13 실습**　[센서 한 줄로 읽는 펌웨어 기능과 검증](06_STM32_ESP32_Firmware_Textbook/Sensor_Link_ko.pdf) · [오프라인 문제 풀이](06_STM32_ESP32_Firmware_Textbook/Sensor_Link_ko.html) · [노션 학습 기록](https://app.notion.com/p/434a7326f87b81afa10ec1511ea67a29)

기동 알림과 첫 측정 → 두 UART의 역할 → 7행 중 새 표본 찾기 → EKF와 지도로 이어진다. 아래 날짜별 메모는 당시의 진도다.

**11/27 재개점.** Gazebo GATE-02와 SIM-06 세 채널 재생을 마쳤다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 12/08에 상태 B의 60.2초 연속 수신과 TIM2 중단·복구를 확인했다. [측정 기록](../docs/progress/2026-12-08_progress.md) [7채널 벤치 실측](../docs/verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [현재 인수인계](../docs/handoff/CURRENT_SESSION_CONTEXT.md) [11/24 실측과 재개점](../docs/progress/2026-11-24_progress.md)

**11/17 마감 이력:** 보호 저항의 목적은 합선 판별이 아닌 전류 제한이다. 지속 단락 정격/설치 조건을 확인하고 TCR는 오차 상한 비교로 검토 깊이를 제한한다. 보유24AWG는 실리콘 피복 연선이라는 사용자 보고를 반영했다. 내부1TB SSD 절반을 Ubuntu 듀얼부팅에 배정할 계획이며11/19 백업·점검→조건 충족 시11/20 전환을 권고한다. PCB와 가상 IMU/LiDAR·odom/TF·Nav2를 병행하고 RL은 기준선 이후 선택적으로 비교한다. 새 설치/구현·실측 완료는 아니다. [새 단계·일자별 계획](../docs/plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md) · [11/17 기록](../docs/progress/2026-11-17_progress.md) · [검증/게시](../assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래 날짜별 설명은 당시 범위다.

**이전 · 2026-11-15 마감:** B Retry01의 평균 효과와5mV 편향 잔류를 확인했고 사용자는 편향이 평균으로 제거되지 않음을 이해했다고 보고했다. C는 사용자 선택으로 실행 생략.03_15 감지선 단락의 R7 유무 비교 회로·CSV·워크북을 확보했다(공급7.266mA 대8.000A). 실제 ADC 잡음/보호/열 검증이나 제작 CAD 반영은 아니다. 다음은 J7/J8 하네스·설치 조건 → 보호 저항 정격 대조이며 새 감지선 사양은 미정이다. 수기 전체 완료는 미보고, NotebookLM 별도. [진행·근거](../docs/progress/2026-11-15_progress.md) · [배터리 ADC 제조사 근거](../09_Electrical_Design/31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md).

**이전 · 2026-11-14 마감:** 실습 A·B의 사용자 KiCad 원본과 CSV 후처리 결과를 확보했다. B는 VADC 뒤에 가상 잡음을 더해 평균의 효과를 관찰한 학습 모델이며, 실제 RC 잡음 억제·ADC 잡음 예산 검증이 아니다. 사용자가 B의 의미가 불분명하다고 밝혀 목적을 다시 설명했으며 수기·이해 완료는 미보고다. 다음은 B의 목적·결론을 짧게 연결해 확인한 뒤 기존 C(주기성 성분·alias) → 03_15 감지선 단락 실습 → 하네스·보호 정격 검토다. B 반복 실행이나 새 HTML/FFT 실습을 자동 추가하지 않는다.  [마감·재개 근거](../docs/progress/2026-11-14_progress.md).

**이전 · 2026-11-13 마감:** 41-1~41-5 포트·정상조건·전원 전이·고장/오접속 설명 자료와 기본 도면·보고서/자료 최신화 누락 수정을 마감한다. 사용자 수기/이해 완료는 미보고이며 ADC 구현·실측/보호 PASS와 구분한다. 다음은41-6 보호 경로·검증 기준이다. [마감 기록](../docs/progress/2026-11-13_progress.md). 아래는 당시 이력이며 실제 게시 상태는 마감 영수증을 따른다.

[실적·다음 작업](../docs/progress/2026-11-14_progress.md). 아래 날짜별 재개점은 당시 이력이다.

**이전 · 11/8 학습 마감:** 14장 방전과37-2 입력 정착 관측을 보완했다. 사용자 위임으로 [37-2 필기·a,b 유도 보충](../assets/logs/pcb_design/2026-11-08_learning_closeout/37_2_Notion_Completed.md)을 완성했으며 이해 완료와 구분한다. 다음은 C2 제외 근사/포함 모델과VADC 전류식 하나부터 복습이다. 자료40-1의2kHz는 비교 후보이며 구현 전이다. [진행·게시](../docs/progress/2026-11-08_progress.md). 아래 날짜별 다음 작업은 당시 이력이다.

**이전 · 11/5 학습/11/6 마감:** [학습21](01_Concept_Notes/21_Voltage_ADC_Tolerance_Isolation_and_Discharge_Lab_ko.md)의37-4·38-1~3·39-1~3 자료를작성했다. 결론은±0.10V 목표/현재회로를유지하고39-2부품·보정·검증기준으로전압2채널초안을구체화하는것이다. 다음은기존쉴드CAD와계약대조·연결표작성. 자료39-3과사용자필기완료보고36-19를구분한다. 실제ADC/잡음·계수·잔차·보호는후속검증이며구현/PASS가아니다. [마감/다음재개](../docs/progress/2026-11-06_progress.md).

**10/24 모니터링 회로 복습 · 10/25 정리:** [측정 요구부터 NTC·RC·ADC 샘플링까지](01_Concept_Notes/11_Monitoring_ADC_Requirements_RC_and_Sampling_ko.md). 식의 목적·값의 출처·단위·예시·가정과 남은 판단을 16절로 정리했다. [Notion 학습 노트](https://app.notion.com/p/403a7326f87b816f8115fbe2c995f8f0)에도 같은 설명을 저장했다. 학습 문서이며 요구/부품 승인이나 실측 PASS가 아니다.

이 폴더는 Tracked Mobile Robot 프로젝트를 임베디드 시스템 학습용으로 깊게 정리하는 공간이다.

`01_System_Architecture`는 프로젝트의 공식 설계 결정과 인터페이스 계약을 담고,
이 폴더는 그 결정을 이해하기 위한 개념 노트, 보드 실습 일지, 디버깅 기록을 담는다.

## Folder Map

| Folder | Purpose |
| --- | --- |
| `01_Concept_Notes` | GPIO, Timer, UART, DMA, HAL/LL/Register 같은 개념 정리 |
| `02_STM32_Board_Practice` | NUCLEO-F446RE 기반 실습 일지와 bring-up 기록 |
| `03_ESP32_Board_Practice` | ESP32-S3 보조 컨트롤러 실습 일지 |
| `04_Interface_Protocol_Practice` | UART/CAN/telemetry protocol 설계와 검증 기록 |
| `05_Debugging_Measurement` | DMM, logic analyzer, oscilloscope, serial log 기반 측정 기록 |
| [`06_STM32_ESP32_Firmware_Textbook`](06_STM32_ESP32_Firmware_Textbook/README.md) | 기초 C부터 현재 STM·ESP 제어 코드까지 이어지는 한 권의 교과서와 PC 예제 |
| `_templates` | 새 개념 노트와 실습 일지 작성 템플릿 |

## How To Use

새 주제를 배울 때는 다음 순서로 정리한다.

1. `01_Concept_Notes`에 개념과 STM32F446RE 관점의 동작 원리를 정리한다.
2. 실제 보드에서 확인할 수 있으면 `02_STM32_Board_Practice` 또는 `03_ESP32_Board_Practice`에 실습 일지를 만든다.
3. command/telemetry frame, parser, CRC, timeout처럼 interface 성격이 강하면 `04_Interface_Protocol_Practice`에 따로 기록한다.
4. 측정값, 파형, 실패 원인, 재현 조건은 `05_Debugging_Measurement`에 남긴다.
5. 프로젝트 공식 결정으로 확정된 내용만 `01_System_Architecture`나 `PROJECT_MEMORY.md`에 반영한다.

## Learning Rule

빠르게 동작시키는 것보다 다음 질문을 닫는 것을 우선한다.

```text
왜 필요한가?
어떤 peripheral이 담당하는가?
CubeMX/HAL에서는 어떻게 설정되는가?
레지스터 관점에서는 어떤 비트가 바뀌는가?
실제 하드웨어에서는 무엇을 측정해야 하는가?
실패하면 어떤 fault 또는 recovery로 다룰 것인가?
포트폴리오나 면접에서는 어떻게 설명할 것인가?
```

## Current First Topics

처음부터 순서대로 공부하려면 **[STM32·ESP32 펌웨어 교과서](06_STM32_ESP32_Firmware_Textbook/STM32_ESP32_Firmware_Textbook_ko.md)**를 읽는다.
C·GPIO·시간·UART에서 시작해 STM 출력/상태, ESP 태스크/네트워크, ticket/owner/state/executor와 브라우저 취소까지 다룬다.
각 장의 예제·문제·해설과 별도 PC 실행 예제 5개가 있다. 실제 소스의 2026-10-13 기준이며 공식 설계·검증 문서를 대체하지 않는다.

노트북만 있는 날에는 [STM·ESP 코드 구조와 함수 지도](01_Concept_Notes/09_STM32_ESP32_Source_Structure_and_Function_Map_ko.md)로 파일·호출 관계를 먼저 파악한다.
이후 [단일 모터 시험 해설](01_Concept_Notes/08_Single_Motor_Bench_Dataflow_and_Evidence_Review_ko.md)에서 실제 소스와 로그를 연결한다.

| Topic | Note |
| --- | --- |
| GPIO alternate function | `01_Concept_Notes/01_GPIO_Alternate_Function_and_CubeMX_ko.md` |
| UART interrupt and ring buffer | `01_Concept_Notes/02_UART_Interrupt_Ring_Buffer_ko.md` |
| Timer encoder mode | `01_Concept_Notes/03_Timer_Encoder_Mode_ko.md` |
| DMA, interrupt, timer role split | `01_Concept_Notes/04_DMA_Interrupt_Timer_Comparison_ko.md` |
| HAL, LL, direct register | `01_Concept_Notes/05_HAL_LL_Direct_Register_ko.md` |
| I2C vs SPI for IMU | `01_Concept_Notes/06_I2C_SPI_IMU_Interface_Choice_ko.md` |
| CubeMX generated code boundary | `01_Concept_Notes/07_CubeMX_Generated_Code_and_User_Code_Boundary_ko.md` |
| 단일 모터 시험과 로그 이해 | [명령·출력·피드백 해설](01_Concept_Notes/08_Single_Motor_Bench_Dataflow_and_Evidence_Review_ko.md) |
| STM·ESP 파일과 함수 이해 | [코드 구조와 함수 지도](01_Concept_Notes/09_STM32_ESP32_Source_Structure_and_Function_Map_ko.md) |
