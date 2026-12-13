# Embedded Learning Notes

**12/14**　[그림 2쪽 · 수신 지연과 AMCL](../assets/logs/sensor_design/2026-12-14_sensor_link_20/TMR_WiFi_AMCL_ko.pdf) · [원본과 재현](../assets/logs/sensor_design/2026-12-14_sensor_link_20/README.md)

첫 방 지도와 같은 기록의 AMCL 재생을 확인했다. SENSOR-LINK-21은 차체를 구동하지 않고 조종 창과 기록기의 실제 도착 시각을 동시에 확인하는 단계다.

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
