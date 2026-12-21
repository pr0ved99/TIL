# 최종 MVP까지의 전체 실행 계획

## 12/21 · 실물 목표 주행 전 진행 상태

ROOM-02의 가변 목표 재생과 카펫 직진 변위 대조, 공중 좌회전 출발 확인을 마쳤다. 우회전 기본 동작, 지면 회전, 정지 거리, 오도메트리와 실물 목표 도착 검증을 이어간다. 첫 도착 뒤 기준 주행을 기록하고 모터 정밀 보정 전후의 개선 보고서를 작성한다. 1호 PCB 검수도 남아 있다.

[검증 59](../verification/59_Pivot_PI_2026-12-21_ko.md) · [실물 Nav2 계획](../../05_ROS2_Integration/bench/nav2_first_goal/README.md) · [일자별 계획](2026-11-27_TMR_Daily_Plan_ko.md)

**12/12 당시 진행.** C1의 차체 가배치·ESP 배선·Wi-Fi 스캔과 RViz 방향 검증을 마쳤다. 다음 실물 벤치는 BNO085 냉기동과 쉴드용 제한전원 확인이다. 12/18 PCB 수령을 목표로 실제 입고에 맞춰 1호 보드 시험을 진행한다. [측정 근거](../progress/2026-12-12_progress.md) · [일자별 계획](2026-11-27_TMR_Daily_Plan_ko.md)

**11/27 재개점.** Gazebo GATE-02와 SIM-06 세 채널 재생을 마쳤다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 집에서는 상태 B의 60초 연속 수신과 TIM2 중단·재시작을 확인한다. [7채널 벤치 실측](../verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [현재 인수인계](../handoff/CURRENT_SESSION_CONTEXT.md) [11/24 실측과 재개점](../progress/2026-11-24_progress.md)

**MVP 수용 기록 · 2026-11-20:** [수용 변경안 채택44 §10](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)으로 **T005A PASS — 모터 분리·시험한 정상 전원 구성의 공급 차단/PWM 정지/무자동 재출발 기능 범위**. 수치 잔류 전압/에너지·전체 역급전 수용은 OPEN이다. 상위9 PASS·4 PARTIAL, T007 나머지 선행/정량 실측은 BLOCKED. 120fps 촬영 설정 보고를 확보했다. 수시로 바뀌는 모터 연결 상태와 다음 무전원 준비는 현재 인수인계/결정44의 최신 실물 기록을 따른다. 잔여 선행 수용과 정지 측정 준비가 남아 있다. K1 양쪽12AWG 확인으로14AWG 기반 교체/공구 구매 요구는 철회됐다. 새 회로/실물/빌드·플래시/외부 게시 없음. 아래 날짜별 판정은 당시 이력이다.

**이전 구성 정정 — 2026-11-19:** 사용자가 K1 단자·전선 추가 구매 검토를 명시적으로 재개했다. [구매 비교안 §9.6](2026-11-19_to_20_MVP_Closeout_Plan_ko.md#96-최신-사용자-요청--k1-추가-구매안-비교). 기존14AWG 유지+대체 단자와 새280756-4+12AWG를 비교하며, 제조사 소켓 표에 명시된 후자를 우선 검토한다. 새 단자 설치2개는 두 안 모두 필요하다. 반대쪽 종단·보유 공구 적합성 확인 전 주문 확정은 아니다. 기존 비정상 소음 없음 보고/REQ-MOTOR-005 범위 PASS, 상위9 PASS·4 PARTIAL, T005A PARTIAL/T007 BLOCKED 유지. 새 구매·실물·빌드/플래시 없음.

**검토 중 · 2026-11-18:** [세부 설계부터 최종 완성까지의 계획 v0.1](2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md). 기존 MVP 범위/판정은 유지한다. 전체 프로젝트 후속의 세부 설계·구현·제작·통합은 새 검토본에서 검토한다. 이 문서의 기존 MUST/제외를 자동 변경하지 않는다.

**직전 마감 · 2026-11-17:** 보호 저항의 목적은 합선 판별이 아닌 전류 제한이다. 지속 단락 정격/설치 조건을 확인하고 TCR는 오차 상한 비교로 검토 깊이를 제한한다. 보유24AWG는 실리콘 피복 연선이라는 사용자 보고를 반영했다. 내부1TB SSD 절반을 Ubuntu 듀얼부팅에 배정할 계획이며11/19 백업·점검→조건 충족 시11/20 전환을 권고한다. PCB와 가상 IMU/LiDAR·odom/TF·Nav2를 병행하고 RL은 기준선 이후 선택적으로 비교한다. 새 설치/구현·실측 완료는 아니다. [새 단계·일자별 계획](2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md) · [11/17 기록](../progress/2026-11-17_progress.md) · [검증/게시](../../assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래 날짜별 설명은 당시 범위다.

**이전 · 2026-11-15 마감:** B Retry01의 평균 효과와5mV 편향 잔류를 확인했고 사용자는 편향이 평균으로 제거되지 않음을 이해했다고 보고했다. C는 사용자 선택으로 실행 생략.03_15 감지선 단락의 R7 유무 비교 회로·CSV·워크북을 확보했다(공급7.266mA 대8.000A). 실제 ADC 잡음/보호/열 검증이나 제작 CAD 반영은 아니다. 다음은 J7/J8 하네스·설치 조건 → 보호 저항 정격 대조이며 새 감지선 사양은 미정이다. 수기 전체 완료는 미보고, NotebookLM 별도. [진행·근거](../progress/2026-11-15_progress.md) · [배터리 ADC 제조사 근거](../../09_Electrical_Design/31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md).

갱신: **2026-11-15 마감**. 기존 거리/제한 계측 및 MVP PARTIAL/OPEN은 유지한다. B Retry01 편향 잔류 이해 보고, C실행 생략,03_15 비교 결과와 제조사 근거31을 반영했다. 실제 ADC/보호/열 검증과 전체 수기 완료는 별도다.

**현재 위치:** `ST-MVP-03 / TK-MVP-03-05` 완료. run03/04 실측1002mm, 평균 추정1002.640333/1000.953333mm, 오차+0.640333/−1.046667mm. `MVP-011 / REQ-ODO-001 / T-ODO-001`은 거리/오차 기록 범위 PASS다. 정밀도·직진성 보증이나 자동1m 정지는 아니다. k=1687/19500, cap150/200‰·gain960/930 유지. [원본/판정](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md#2026-10-23-지상-1m-결과와-잔여-인수-대조).

**적용 범위:** 기존 MG540 유지. 온도 `MVP-015 / REQ-THERM-001 / T-LOAD-001 / ST-MVP-04`의 정식 장시간 열적 수용은 DEFERRED / NOT_RUN이다. 11/5 짧은 공중 외부 계측 관측은 수행했지만 이를 정식 수용으로 확대하지 않는다. 전류/ADC도 후속이며 장비 배송·열 기준을 MVP 선행으로 복원하지 않는다. 10/17 사용자 제외한 정격/도면 조사를 재개하지 않는다.

**11/15 당시 다음:** J7/J8 감지선의 출발점·길이·굵기·커넥터·절연/고정 조건 → 보호 저항 정격·온도·전압·펄스/TCR 대조. B Retry01/03_15의 확보한 실습 결과를 반복하지 않는다. C는 사용자 선택으로 실행 생략했다. [현재 계획](2026-11-04_to_15_PCB_Laptop_Work_Plan_ko.md).

실제 판정은 원본 시험 자료 → [검증표](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md) → 이 계획 순서로 확인한다. [현재 인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)와 [최신 진행 기록](../progress/2026-11-15_progress.md)이 재개점이다. 완료한 거리·단절/복구·공중5/10/15cm 및 로컬 이미지 감사를 반복하지 않으며20cm는 사용자 요청 미실시로 남긴다. 아래 날짜별 계획은 당시 이력이고 현재 수행 지시가 아니다.

## 최종 MVP 종료선

1차 종료선은 **무선 명령으로 저속 주행·정지하고 엔코더 이동량을 검증할 수 있는 궤도형 하위 플랫폼**이다. 실제 궤도 하중의 기본 동작을 포함하고, 온도 검증은 미실시 한계로 명시한다.

```text
ESP32-S3 단일 production ingress → STM32 안전 상태머신 → 좌우 모터 제어
전·후진/양방향 회전과 실제 정지, 엔코더 속도·이동량 및 1 m 오차 기록
시험한 운용 조건·미검증 한계와 요구사항-증거 연결
```

### 2026-10-19 부하 측정 범위 재판단

아래 현재 상태 열은10/23 거리 기록 마감·온도 후속 결정을 반영한다.

| 묶음 | 이번 MVP 완료 조건 | 현재 상태 |
| --- | --- | --- |
| 실제 하중의 기능 | 현재 궤도·차체 무게를 받는 지상에서 전·후진/양방향 회전·놓음/DISARM, 전용 통신 유실/timeout 정지 | 기본 주행 PASS, 10/20 공중 UART 단절·timeout 정지/복구 기능 PASS. 지상 fault-stop 정밀 거리/시간은 별도 |
| 엔코더·거리 | CPS와 누적 이동량, 1 m 실제/추정 거리 및 절대·백분율 오차 | CPS·누적 count 전달 확인,10/23 지상1m 실제/추정·오차 기록 PASS. 정밀도/직진성 보증 아님 |
| 외부 온도 관측 | GM-1312로 정해진 짧은 주행 조건의 위치별 표면 온도·상승량·이상 여부 기록 | MVP-015 / DEFERRED / NOT_RUN.10/23 후속 분리, MVP 선행 조건 아님 |
| 인수·공개 | 적용 MUST의 증거, 변경 기준점·재현 절차·demo·한계 연결 | PARTIAL |
| 정량 전류·전압 모니터링 | 회로·보정·ADC→UART→ESP→브라우저·로그 통합 | MVP-014 / DEFERRED, post-MVP |

**재판단 이유:** 원래 가치는 하위 구동 플랫폼의 주행·정지·이동량이다. 전류 측정 기능은 구매·전력 배선 변경·아날로그 회로·ADC 수집/보정·통신 계약·웹 구현을 새로 요구한다. 이를 MVP 필수로 추가하면 기본 구동 인수가 새 상태 모니터링 기능에 종속된다. 전기 부하를 수치로 검증할 필요성과 로봇 내장 계측 기능을 먼저 완성해야 한다는 요구는 구분한다. 단순히 장비가 없어서 검증 항목을 PASS로 바꾸는 결정이 아니다.

- 실제 궤도 하중에서 기본 동작·정지·반복 관측은 MVP에 남긴다. 기존 지상 회차를 사용하고 변경/미결 범위만 추가 확인한다.
- 정량 전류 비교·전력 여유·온도와 전류의 동시 분석은 후속 계측 단계다. MVP에서는 이를 검증했다고 주장하지 않는다. 외부 GM-1312 온도 기록은 후속 재개 시 ADC 작업과 독립적으로 진행한다.
- 전류·온도·전압의 정량 특성 없이 장시간 연속 운전, 출력/적재량 확대나 전체 정격 수용을 주장하지 않는다. 미확인 범위와 시험한 운용 조건을 최종 한계에 적는다.
- 후속 전류 후보는 K1→MDD B+ 분기 합계 DC 입력, 전압 후보는 S1 뒤/K1 앞 주전원이다. PC0/PA4·Pololu #5241은 후보이며 구매·설치·구현은 없다. 이 구상은 폐기하지 않고 별도 기능 단계로 보존한다.
- LiPo 셀 알람·감독하 경고 시 수동 정지 운영과 기존 안전 요구사항은 유지한다. 과거 PARTIAL을 PASS로 소급하거나 제외 합의한 재검토를 자동 재개하지 않는다.

10/23 지상1m 뒤 자동 정지 두 건의 통신 경로를 검토했고,10/24 v5.2 실제3조건 관측을 마쳤다. 정상 표본으로 원인을 닫지 않는다. 운용/재현·시연 구성안 작성 이후 현재 다음 작업은 상단의 잔여 인수 경계 판단이다. 외부 온도·전류/전압 모니터링은 후속으로 보류하며 MVP 이후 첫 IMU 기본 검증 순서를 유지한다.

## 현재 단계와 완료 범위

`G`는 프로젝트 단계, `T`는 실제 시험 ID, `P`는 세부 구현·준비 작업이다.
`PARTIAL`은 일부만 완료했다는 뜻이며, 세부 기준은 검증 매트릭스가 정본이다.

| 단계 | 현재 판정 | 완료 범위 | 남은 종료 조건 |
| --- | --- | --- | --- |
| G0 요구사항 기준선 | 기준선 작성·10/19 범위 갱신 | MVP-001~015와 요구사항·시험·증거 연결 | 10/23 온도 후속 분리·거리 기록 PASS와 남은 전체 인수 경계를 연결 |
| G1 UART·명령 안전 | 기초 시험 PASS / 전체 bridge PARTIAL | 기존 정상·오류·복구 시험, T004 reset 실제 경로, W5 PC PING/DISARM subset | 전체 bridge release의 증거 연결·잔여 시험, 일반 PC 구동 명령 전달·유실 안전 |
| G2A 전원 구성품 | CONDITIONAL PASS | fuse/switch·XL4015 전자부하·실제 두 보드 공급 | 최종 하네스 정격·부하·전압 강하·온도 |
| G2B 제작품·장착 | 도면 PASS / 실물 장착 확인 subset PASS | 도면·제조 파일 점검, 수령、10/17 사용자 섀시 가조립·전장 고정/절연 간격/접근성 확인 | 실물 식별·치수와 표의 나머지 범위 |
| G3 PWM/DIR | 모터 분리 MCU-pin 범위 PASS | PWM·방향 전환·DISARM/timeout/fault/reset | 후속 실모터 결과를 이 범위와 구분해 G5~G7에서 검증 |
| G4 드라이버·전원·기구 통합 | PARTIAL | G4A MDD 입력·G4B 로직 전원 범위 PASS, 전력단 관측 추가 | G4C 실물 fit·최종 배선과 전체 전력단/비상정지 수용 |
| G4~G5 물리 비상정지 | T004 PASS / 전체 T005A PARTIAL | 감지·latch·reset·PWM, rail DMM, A 구동 중 S0/PWM/엔코더 관측 | rail-off 수용 기준·release 항목, T-ESTOP-007 실모터 S0 정지 |
| G5 엔코더·단일 모터 | PARTIAL | 영구 조정부·손회전·A/B 정·역/timeout·DISARM·각3초 구동/정지 근거 | 단일 구동 소음 기록·T005A 공통 미결과 엔코더 전기적 수용. 기준 없는 반복 시험 없음. 전류·온도 후속 |
| G6 양쪽 구동계 | 기본 주행 PASS / 전체 PARTIAL | 공중/지상 네 방향·놓음/DISARM·양 CPS·1차 직진 trim | 10/20 공중 단절/timeout 기능 PASS. 전체 정식 수용은 별도 |
| G7 시스템 인수 | PARTIAL | 인수 기준·현재 production 경로의 기본 지상 주행/놓음/DISARM 확인 | 1m 기록 PASS·공중 timeout 기능 PASS. 전체 MUST 잔여 경계/인수 처리, 온도 후속 |
| G8 포트폴리오 공개 | PARTIAL | 로컬 README·사진/구성도·검증 문서 정리 | 10/23 1m 결과·한계/재현 경로 갱신. 최종 demo/공개 묶음·전체 인수 미완료 |

근거를 찾을 때는 다음 보고서 묶음을 사용한다.

- 전원·비상정지: [보드 전원 시험](../verification/25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md) → [T004 보고서](../verification/26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md) → [T005A 보고서](../verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md).
- 엔코더: [영구 엔코더 회로 검사](../verification/28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md) → [좌우 정정·손회전 검사](../verification/29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md) → [실제 엔코더·전력단 기록](../verification/30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md).
- 실제 회전·DIR 보정·timeout 관측: [단일 모터 시험](../verification/31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md).

현재 좌우 매핑은 **A=왼쪽/M1/JENC_1/TIM3, B=오른쪽/M2/JENC_2/TIM5**다. **10/17 전압 관측 종료 상태는 모터 전력선 4개·MDD 제어 5핀 분리, MDD B+ 복원, S0 잠금·S1 OFF·LiPo 및 보드/LA USB 분리**다. 현재 배선은 [인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)를 따른다.
9/26 손회전과 warm reset 169 TEL은 전동 구동과 다른 범위의 증거다. 이전 단발 구동 시험에서는 두 모터를 섀시에서 분리했다.

9/22의 all-hooks-0 복구 PASS·정적30/30은 당시 결과다. 별도 `esp32_uart_bridge` 소스의9/30 마지막 M2_RUN hook=1U와
정적30 PASS/1 FAIL(default-off)은 이전 모터 시험 기준선이며 해당 소스 복원은 남아 있다.
10/10에는 `esp32_wifi_link` W5를 마감했고,10/13 이후 zero-only 제어를 통합했다.10/15 기능 관측은 보고서35, 현재 전원·배치는 인수인계를 따른다. 과거 두 USB 분리 완료를 현재 전원 조건으로 재사용하지 않는다. PC 검사와 UART 전체 release 판정은 다른 범위다.

## 남은 작업과 완료 조건

아래는 남은 작업의 묶음과 선후 관계다. 이미 통과한 저항·도통·손회전·B 양방향 시험을 반복하는 목록이 아니다.
실제 전원 인가·배선 변경·빌드·플래시는 사용자가 해당 실행 계획의 조건을 확인하며 진행한다.

| 작업 묶음 | 지금 남은 일 | 완료 조건·다음 단계 |
| --- | --- | --- |
| Wi-Fi 상태·명령 통합 | W4/W5·UR-02 및 AC-S01~08 선택 zero-only 실물 시나리오 완료 | [보고서37](../verification/37_Zero_Only_ACS_Bench_Closeout_2026-10-17_ko.md)의 경계·미해결 관측 유지. NZ-01~08와10/18 실제 양 궤도 지상 수동 주행 완료. 현재 설정과 증거는10/18 기록을 사용 |
| 단일 모터 기록 마감 | [report32](../verification/32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)로 A 전진·DISARM·S0·A/B 3초 보존 완료 | 전체 T-MOTOR-003 PASS와 분리. 후속 지상 주행은10/18 실제 회차 근거를 사용 |
| 전력단·비상정지 기록 | [10/17 관측](../progress/2026-10-17_progress.md#후속-t-estop-005a-전압-관측-마감) 보존. 직전 재검토는 사용자 결정으로 현재 실행 범위에서 제외 | 사용자 요청 없이 해당 검토를 재개하거나 다음 단계의 조건으로 걸지 않음. 과거 검증 판정은 보존. G4C 장착 확인은 사용자 보고로 완료 |
| 단일 모터 수용 경계 | A DISARM/S0·A/B 3초와 지상 기능 근거를 원래 no-load 조건과 구분 | 전류·온도 후속 분리. 전체 no-load·T005A의 기존 PARTIAL 경계 보존 |
| 기구·최종 전원 통합 | 10/17 사용자 섀시 가조립·전장 고정/절연 간격/접근성, 10/20 ESP 복원·배선 경로 확인 완료. 식별·치수 등 나머지는 검사표 참조 | 완료한 장착 확인은 반복하지 않음. 전체 G2B/G4C 판정과 확인 subset을 구분 |
| 주행 운영 조건 | 셀 알람·작업자 감독·경고 시 수동 정지/종료 운영 | 알람 설정·동작/회차 적용 확인. 관측 ADC와 자동 저전압 구현은 후속 |
| 전류·전압 관측 — 후속 | PC0/PA4 후보 회로·부품·보정 기준, 수집·TEL·브라우저/로그 | REQ-MON-001~003 / T-MON-001~003는 post-MVP. 이번 인수 선행 조건 아님 |
| 외부 발열 — 후속 | 10/23 사용자 결정으로 미실측 보류 | REQ-THERM-001 / T-LOAD-001 DEFERRED / NOT_RUN. 현재 인수 선행 아님 |
| 주행·odometry 인수 | 기본 네 방향·10/20 공중 단절/복구·10/23 지상1m 거리/오차 기록 완료 | 선택 기능/거리 기록 범위. 정밀도·전체 fault/안전 인수로 확대하지 않음 |
| 최종 문서·공개 준비 | 코드/배선 기준점·원본 증거·README·demo·미완료/잔여 위험 연결 | G8 종료 조건 충족. 현재 진행 중인 문서 개편도 이 묶음의 일부 |

10/17 운영 정리: 전체 T005A 미결은 무전원 장착·설계·소프트웨어 작업의 일괄 중단 조건이 아니다. 정밀 transient/시간·ADC 진단 T006과 단일고장 확장 005B는 기존 계획대로 post-MVP다. 새 실물 측정은 닫으려는 미결 항목과 판정/종료 조건을 먼저 정하고, 준비·측정은 함께 수행 가능한 단위로 묶는다.

10/17 배터리 운영과10/19 재판단: REQ-POWER-004의 셀 알람·감독하 수동 정지는 유지한다. 관측용 PC0/PA4를 잠시 MVP 필수로 추가했던 안은 이번 재판단으로 post-MVP로 돌렸다. ADC/자동 보호의 과거 P-05 순서를 MVP 선행 조건으로 복원하지 않는다.

직전 A 전진 목표·W4/W5·UART 복구와 선택 AC-S zero-only 시험을 마감했다. [현재 인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)와 [10/17 진행 기록](../progress/2026-10-17_progress.md)을 따라 다음 Gate를 선택한다. 실제 구동 확대는 별도 선행 조건을 따른다.
해당 계획의 목표와, 전체 모터 시험에 필요한 선행 조건은 구분한다. 기존 전체 T005A가 PARTIAL인 상태에서 수행한 단발 관측은
report 31에 보존하며, 선행 Gate를 충족한 것으로 소급하지 않는다. 이후 시험 확대에도 기존 선행 조건을 적용한다.

10/7~8 W4와 이후 W5는 STM·ESP 각각 USB·LiPo 미연결로 실행했다. W5 마감 때 두 USB 분리 완료를 확인했다. 다음 재개 때 실제 장비·전원 상태를 기준으로 진행하며, 장비가 필요한 동작의 완료 여부를 문서 수정으로 바꾸지 않는다.
펌웨어 학습 코드 입력과 STM/ESP 빌드·플래시는 사용자가 수행한다.

**남은 총시간은 아직 재산정하지 않았다.** 기존 29~57시간·26~52시간·2~3주는 과거 계획이며 현재 일정 약속으로 사용하지 않는다.
다음 실제 작업 묶음의 조건과 범위를 확정한 뒤 해당 세션 시간을 추정한다.

## MVP 범위 고정

### 이번 종료선의 MUST

- 3S LiPo, fuse, main switch와 검증된 5 V 전원 경로
- STM32가 최종 motor output authority인 안전 상태머신
- ESP32-S3가 유일한 Final MVP production command ingress를 맡고 STM32 USART1로 전달하는 구조; PC control은 필요 시 ESP32를 경유하고 USART2는 bench-only
- MDD10A 좌우 PWM/DIR 출력
- boot/reset/DISARM/timeout/fault의 실제 PWM zero
- 방향 변경 전 PWM zero
- MCU와 독립된 Physical E-stop motor-energy 차단, release/power-restoration no-auto-restart와 lifted 실제 정지 evidence
- encoder A/B 입력 안전성, signed count와 speed telemetry
- lifted/no-load 단일 motor 시험
- 좌우 궤도 저속 전진, 후진과 제자리 회전
- 1 m 직진 실제 거리와 encoder 추정 거리 오차 기록
- 어댑터 플레이트 fit, 절연, 접근성과 배선 경로 검증
- README, 로그, 사진과 영상의 요구사항-증거 연결

### 이번 종료선을 막지 않는 후속 범위

- MVP-015 / REQ-THERM-001 / T-LOAD-001 외부 온도 관측·열 기준 검토: 10/23 사용자 결정으로 DEFERRED / NOT_RUN. 장비 구매는 취소하지 않으며 온도 미검증을 최종 한계로 남긴다.

- MVP-014 전류·전압 ADC와 UART/ESP/브라우저 상태 모니터링, 정량 전기 부하 분석

- BNO08x IMU 통합: MVP 직후 첫 확장. 정지 상태 통신·축·시각 검증 → 짧은 구동의 encoder/IMU 비교 → 필요 시 제어/RTOS에 통합
- closed-loop PID 속도 제어 고도화
- STM32의 FreeRTOS task architecture 전환
- CAN transceiver와 command/telemetry 통합
- HAL-to-LL migration
- ROS 2 bridge, LiDAR, SLAM과 Nav2
- PA4/PB0 이중 rail ADC plausibility, welded-contact discrepancy 자동 진단
- 자동 저전압/과전류 보호와 온보드 온도 감시
- 정밀 `t0~t3` rail-transient 분포와 확장 fault-injection campaign
- `FM-ESTOP-014`의 S2 stuck-closed/6P S2-pair short 단일고장 내성 및 `T-ESTOP-005B`
- Force-guided/safety relay, ISO 13849 PL 또는 IEC 62061/61508 SIL 적합성·인증

이 항목들은 최종 MVP가 통과된 뒤 별도 V-cycle로 진행한다.

IMU는 헤더 배선까지, CAN은 모듈 보유·PA11/PA12 예약 상태다. 동작·통신 검증을 뜻하지 않는다.
ESP-IDF에서 이미 쓰는 FreeRTOS 환경과 향후 STM32 RTOS 전환을 구분한다.

## Lightweight V-model 적용

이 프로젝트는 인증용 개발 절차를 주장하지 않는다. 대신 개인 프로젝트 규모의 경량 V-model로 요구사항, 설계와 시험의 대응을 유지한다.

```text
최종 MVP 목표·사용자 요구                 <-> G7 시스템 인수시험
  시스템 요구사항                         <-> G6 주행·안전 통합시험
    아키텍처·인터페이스 설계               <-> G4~G5 서브시스템 통합시험
      핀·회로·펌웨어·기구 상세설계         <-> G2~G3 단위·신호·치수 시험
                       구현
```

| 왼쪽 설계 단계 | 프로젝트 산출물 | 오른쪽 검증 단계 |
| --- | --- | --- |
| 목표와 사용 시나리오 | charter, `MVP-001~015` | 기본 동작·정지, 1 m, 전류/전압 관측·외부 발열, 문서 인수시험 |
| 시스템 요구사항 | UART, power, mechanical, motor, encoder, drive requirement | fault stop, drivetrain, telemetry 시험 |
| 아키텍처와 interface | controller ownership, pin map, UART, power, MDD10A contract | ESP32-USART1 production ingress, STM32-MDD10A, encoder 통합시험 |
| 상세 설계 | CubeMX pin/timer, motor-output module, CAD Rev, harness | 핀 파형, DMM, 치수와 fit 시험 |
| 구현 | firmware, wiring, fabricated plate | build/flash 뒤 실제 계측과 동작 증거 |

적용 규칙:

1. 각 `MUST` 요구사항에는 acceptance criteria와 Test ID가 있어야 한다.
2. `Build Successful`은 구현 확인이지 하드웨어 시험 통과가 아니다.
3. command 변수 zero와 실제 PWM output zero를 별도 요구사항으로 검증한다.
4. CAD 1:1 출력 PASS와 제작품 fit PASS를 구분한다.
5. 다음 Gate는 선행 Gate의 evidence가 있어야 시작한다.
6. 설계가 바뀌면 영향받는 requirement, test와 evidence를 함께 갱신한다.

## Gate 로드맵

<details>
<summary>G0~G8의 목표·세부 작업·완료 조건 펼치기</summary>

각 Gate는 목표·완료 조건을 유지하되 상태를 2026-09-29 검증 매트릭스에 맞췄다.
종료 조건의 PASS는 명시된 시험 범위에만 적용한다. 상세 측정 이력은 문서 뒤와 원본 보고서에 있다.

### G0. MVP 요구사항 기준선

목표:

- 이번 MVP의 MUST와 후속 확장을 분리한다.
- requirement, design, Test ID와 evidence 경로를 연결한다.

Exit criteria:

- `MVP-001~013`와 하위 요구사항이 verification matrix에 존재한다.
- actual PWM zero, fabricated fit처럼 기존에 혼동되던 검증 범위가 분리돼 있다.

상태:

```text
PASS — 2026-07-24 요구사항 기준선 작성. 이후 추가된 물리 E-stop MVP-013까지 현재 매트릭스에 포함
```

### G1. UART command and safety baseline

목표:

- Historical PC-first bench path와 current ESP32 production path의 증거를 구분해 STM32 parser와
  safety authority를 검증한다. Optional PC control은 `PC -> ESP32 -> STM32` 경로만 허용한다.

검증된 항목:

- periodic TEL
- PING/PONG
- ACK/ERR와 sequence
- CMD before ARM rejection
- ARM, valid CMD와 invalid range rejection
- command timeout 후 command variable zero
- DISARM과 final DISARMED state

Exit criteria:

- PC-first UART matrix가 모두 PASS다.
- ESP32 scripted safety sequence와 raw evidence가 있다.

상태:

```text
PASS — 기존 PC-first/기초 UART 시험 범위. 전체 production bridge는 matrix의 MVP-001/002에서 PARTIAL로 추적
```

### G2A. Power component baseline

목표:

- motor power 투입 전 전원 구성품과 경로를 검증한다.

완료:

- MDD10A visual/DMM hard-short check
- 3S LiPo polarity
- fuse-before-switch path
- switch OFF 0 V / ON normal voltage
- XL4015 x2 no-load 5.03 V 조정
- 약 1 A 5분과 약 1.8 A 3분 bench load 기록

Exit criteria와 현재 확인 범위:

- STM32·ESP32는 XL4015 #1, encoder·S0-B 감지는 #2로 공급하도록 분담했다.
- USB 개발 시 #1 보드용 2P 두 개 분리, standalone 시 USB 제거 규칙을 적용했다.
- 실제 보드 배선의 polarity·continuity·output voltage는 report 25 범위에서 확인했다.
- 최종 harness의 전류·전압 강하·발열과 정격 release는 별도 미완료다.

상태:

```text
CONDITIONAL PASS — 전자부하 시험과 실제 보드 공급 검사 완료. 최종 배선·부하 조건은 남음; 실제 전원 구성은 report 25와 현재 인수인계를 따름
```

### G2B. Mechanical release and fabricated fit

목표:

- electronics를 셰시에 안전하게 고정할 received PC plate를 식별하고 실물 검증한다.

Source candidate:

- 174 x 208.93379 mm
- PC 3T order intent
- RevB mixed hole pattern: 8 x diameter 3.0, 21 x diameter 3.3, 2 x diameter 30 mm
- A4 1:1 comparison PASS
- order PDF vector and scale PASS

Source-to-part identification에서 기록할 항목:

- 실제 제출 파일과 revision 또는 order artifact
- 도착품 material, thickness, outer size와 hole pattern
- 사진, 실측값과 candidate DWG/DXF 대조 결과

Exit criteria:

- 외곽, 두께, 주요 hole 지름과 center distance를 실측한다.
- 억지 가공이나 plate 휨 없이 chassis에 체결한다.
- universal PCB, XL4015 x2와 MDD10A를 무전원 가조립한다.
- USB·terminal 접근, spacer, 납땜면 절연과 cable path를 확인한다.
- 결과를 `PASS` 또는 Rev B 필요로 판정한다.

상태:

```text
FABRICATED PLATE USER-REPORTED RECEIVED
/ SOURCE IDENTITY OPEN
/ PHYSICAL FIT NOT TESTED
```

### G3. STM32 PWM/DIR signal-only verification

목표:

- MDD10A와 motor power를 연결하기 전에 STM32 자체 motor-output contract를 구현·계측한다.

정적/DMM 범위는 2026-07-26, actual PWM/direction timing은 2026-08-03, active DISARM MCU-pin first baseline은 2026-08-04에 통과했다. 2026-08-12 command-timeout, software-fault next-pulse suppression/latch와 external-reset boot를 추가로 닫아 motor-disconnected MCU-pin 범위를 완료했다.

기존 설계에서 결정한 항목:

- MDD10A M1=A/left, M2=B/right
- 첫 motor는 A/M1. B/M2도 단발 구동 관측을 완료했다.
- PWM frequency: WHEELTEC `5~20 kHz`; historical 20 kHz baseline `20.1005 kHz`, final nominal `19 kHz`
- B/M2 DIR HIGH=전진/LOW=후진을 확인했다. A/M1 정의는 LOW=전진/HIGH=후진이며 양수 실제 전진은9/30 추가 확인했다.

Bench-confirmed pin mapping:

| Function | Mapping |
| --- | --- |
| Channel 1 PWM | `PB6 / TIM4_CH1` |
| Channel 2 PWM | `PB7 / TIM4_CH2` |
| Channel 1 DIR | `PC8` |
| Channel 2 DIR | `PC9` |

완료한 구현 순서 — 변경·실패가 없으면 다시 작성하지 않음:

1. CubeMX에서 TIM4 CH1/CH2와 PC8/PC9의 충돌을 다시 확인한다.
2. boot 시 PWM 0과 safe DIR을 보장한다.
3. UART parser와 분리된 `motor_output` interface를 만든다.
4. 5~10% test duty cap을 적용한다.
5. `PWM 0 -> DIR 변경 -> PWM 재개` 순서를 구현한다.
6. DISARMED, timeout와 fault path가 실제 compare value를 0으로 만드는 함수를 공유하게 한다.

2026-08-18 checkpoint의 구현은 `PWM 0 -> 1 ms PWM-zero settle -> DIR 변경 -> 1 ms post-DIR settle -> PWM 재개` 순서다. 2026-08-03의 20.1005 kHz는 historical baseline이다. WHEELTEC 상한 margin을 위해 2026-08-18 TIM4 period를 `4420`으로 변경했고 final perfboard input에서 CH1/CH2 `19.049/19.058 kHz`, 약 10% duty와 direction 전후 약 2 ms zero interval을 확인했다. 2026-08-12 external reset pull-down 미적용 FAIL과 signal별 `10 kΩ` 적용 5 s all-LOW도 보존한다.

시험 조건:

- motor 미연결
- MDD10A main power 미연결
- 가능하면 MDD10A logic input도 분리한 STM32 핀 단독 상태에서 시작
- logic analyzer 또는 oscilloscope 우선, 없으면 LED/DMM 최소 확인

Exit criteria:

- reset 직후 좌우 PWM 0
- 채널별 저 duty와 DIR 변화 확인
- direction 전환 중 PWM zero 확인
- DISARM/timeout에서 actual pin zero 확인
- build log와 measurement evidence 저장

상태:

```text
PASS — motor-disconnected MCU-pin scope; timeout은 configured 300 ms 주변 bounded stop, fault는 expected next pulse 차단과 latch, reset은 signal별 external 10 kΩ 적용 전 구간 LOW. Driver power stage와 actual motor는 포함하지 않음
```

### G4. Driver, power and mechanical interface integration

목표:

- 각각 검증된 STM32 signal, MDD10A, 전원 경로와 기구물을 단계적으로 연결한다.

#### G4A. MDD10A logic input

- G3가 PASS한 뒤 STM32 GND와 MDD10A logic GND를 연결한다.
- PWM1/DIR1, PWM2/DIR2 mapping을 확인한다.
- motor terminal은 비운 상태로 boot, low-duty, direction, timeout/DISARM을 시험한다.
- 예상 밖 back-power, 발열 또는 boot active PWM이 보이면 즉시 중단한다.
- 2026-07~08월 routing 교정·LED·파형·shutdown·reset 시험의 상세 수치와 hash는 뒤의 이력에 보존했다.
- 최종 perfboard의 nominal 19 kHz, 약 10% duty, 방향 전후 PWM-zero와 당시 all-hooks-0 복구는 모터 분리 범위 PASS다.
- 현재 수동 시험 hook=1U와 이후 오른쪽 DIR 보정은 report 31의 별도 기준선이다. 과거 안전 이미지 hash를 현재 이미지로 간주하지 않는다.

#### G4B. Board power integration

- USB-only, buck-only와 전환 절차를 문서화한다.
- 두 전원 source가 서로 역급전하지 않는지 확인한다.
- buck terminal과 board input의 전압을 모두 측정한다.
- Report 25에서 #1의 두 보드 개별/동시 공급을 확인했다. #1/#2 OUT+ 분리와 GND 공통 조건을 유지한다.
- 전류·branch drop·온도와 최종 connector/wire release는 이 로직 전원 PASS에 포함하지 않는다.

#### G4C. Fabricated plate fit

- `02_Hardware_Validation/08_Adapter_Plate_Fit_Check.md`를 무전원 상태로 수행한다.
- fit PASS 전에는 최종 harness 길이와 module fastener를 확정하지 않는다.

Exit criteria:

- MDD10A logic test의 active safety와 timing 항목까지 PASS
- board power/back-power policy와 측정 PASS
- fabricated plate fit와 insulation PASS
- final wiring diagram 또는 사진 기반 connection map 작성

상태:

```text
PARTIAL — G4A 모터 분리 입력과 G4B 로직 전원 범위 PASS. 제작품 fit·정격/부하 검증·전체 물리 E-stop은 미완료; 전력단/단발 모터 관측은 reports 27/30/31에 추가
```

### G5. Encoder safety and first motor no-load

목표:

- STM32 입력을 보호하면서 한쪽 motor를 lifted 상태에서 처음 구동한다.

단계별 확인 항목 — 1~6의 완료 범위와 7~11의 부분 관측을 구분:

1. 사용할 motor와 encoder wire를 식별한다. `MG540-A/B`와 six-pad map은 완료했다.
2. STM32를 연결하지 않고 encoder supply와 A/B voltage를 측정한다. 15 kΩ loaded-voltage 범위는 완료했다.
3. 각 A/B에 `1 kΩ series + MCU-side 15 kΩ pull-down`을 적용한다. 임시 회로 HIGH 3.06~3.07 V와 구분해, 영구 회로/실제 엔코더의 LOW 0 V·HIGH 약 2.86 V를 report 30에 보존했다.
4. Motor power 없이 TIM3 PB4/PB5와 TIM5 PA0/PA1 dual hand-rotation count/sign을 확인한다. 두 encoder 동시 연결의 독립 count와 방향별 50회전 `1560 counts/output rev` 보정까지 완료했다.
5. 16-bit TIM3와 32-bit TIM5의 modular delta, wrap-safe 누적 count, nominal 100 ms counts/s와 signed mRPM 변환을 확인한다. Synthetic wrap/mRPM self-test, stationary와 305-row dynamic bench log까지 완료했다.
6. CPS를 production UART `TEL`의 `left_cps/right_cps`로 전달하고 ESP32 parser에서 확인한다. 독립 CW/CCW, inactive channel zero와 stop-to-zero까지 완료했다.
7. 한쪽 motor만 MDD10A에 연결하고 track/wheel을 완전히 띄운다.
8. output disabled 상태부터 확인한다.
9. 5~10% forward pulse, zero, reverse pulse를 짧게 시험한다.
10. timeout과 DISARM stop을 실제 회전 상태에서 확인한다.
11. current, heat, smell, noise와 vibration을 기록한다.

Exit criteria:

- encoder voltage가 STM32-safe로 판정된다.
- motor가 저 duty 전진·후진에 안정적으로 반응한다.
- timeout/DISARM에서 실제 motor가 정지한다.
- 과열, 과전류, 냄새와 비정상 진동이 없다.

상태:

```text
PARTIAL — 영구 조정부·실제 입력 전압·손회전과 1560 counts/rev·CPS TEL 확인. Report 31의 A/M1 ±회전·B/M2 실제 양방향/timeout 관측 추가. A 전진 방향·active DISARM·전류/열/소음/노이즈 및 전체 T005A는 남음
```

### G6. Encoder telemetry and dual drivetrain integration

목표:

- 좌우 motor와 encoder를 함께 연결해 실제 drivetrain subsystem을 완성한다.

구현·시험:

- [x] TIM3/TIM5 encoder mode, fixed interval delta·CPS와 production TEL
- [x] 현재 encoder-side A=left/M1/JENC_1/TIM3, B=right/M2/JENC_2/TIM5의 손회전 전진 부호·독립성·정지 0
- [x] B/M2 DIR 보정 후 실제 전진·후진 및 A 무동작 관측
- [x] A/M1 양수 명령의 실제 차량 전진 방향·양 CPS 부호로 powered 좌우 mapping 확인
- [x] lifted straight, backward와 rotation — 10/18 G6-01~03 선택 회차
- [x] 저속 ground straight와 rotation — 10/18 배터리 단독 통합 주행
- [x] 궤도 놓음 zero·DISARM actual stop
- [ ] 현재 궤도 구성의 UART disconnect·timeout 전용 actual-stop 회차

Exit criteria:

- 좌우 independent direction과 부호가 문서와 일치한다.
- TEL에서 실제 count/speed 변화가 관찰된다.
- 저속 전진, 후진과 제자리 회전이 가능하다.
- fault 상황에서 양쪽 track이 정지한다.

상태:

```text
기본 주행 PASS / 전체 PARTIAL — 네 방향·놓음/DISARM·10/20 공중 UART 단절/timeout·10/23 지상1m 거리 기록 확인. 전체 정식 안전 수용은 별도.
```

### G7. Final MVP system acceptance

목표:

- 처음 정의한 사용자 수준의 성공 기준을 실제 chassis에서 검증한다.

필수 시험:

1. cold boot output-zero
2. ESP32 production command ingress basic motion
3. USART2 bench path가 production motion command를 소유하거나 우회하지 않음
4. low-speed forward, backward와 in-place rotation
5. command timeout actual stop
6. DISARM actual stop
7. invalid command가 이전 safe output을 훼손하지 않음
8. UART disconnect actual stop
9. 1 m straight actual distance 대 encoder estimate
후속(10/23): `T-LOAD-001` 외부 온도는 DEFERRED / NOT_RUN, 현재 종료 조건 아님.
후속: `T-MON-001~003` 전류/전압 회로·보정·유효성·브라우저 로그는 MVP 종료를 막지 않는다.

Exit criteria:

- verification matrix의 모든 `MUST`가 `PASS`다.
- `CONDITIONAL PASS`, `PARTIAL`, `BLOCKED`와 `NOT TESTED`가 남아 있지 않다.
- 각 PASS에 log, photo, measurement table 또는 video index가 연결돼 있다.
- limitation과 residual risk가 기록돼 있다.

상태:

```text
PARTIAL — 기본 주행/놓음/DISARM·10/20 공중 유실 정지·10/23 1m 기록 완료. 외부 온도는 후속. 전체 MUST 인수와 기존 제외 범위의 처리 미완료.
```

### G8. Portfolio release

목표:

- 구현 범위와 시스템 통합 능력이 처음 보는 사람에게도 분명하게 보이게 한다.

필수 산출물:

- problem and goal
- 사용자 본인의 구현·검증 범위
- system architecture diagram
- power, UART, PWM/DIR와 encoder integration map
- requirement-to-evidence matrix
- build/run instructions
- short demo video 또는 GIF
- 계측값과 1 m result
- failure/debugging 사례
- limitations and next steps

Exit criteria:

- README만 읽어도 구조, 역할, 검증 결과와 한계를 이해할 수 있다.
- 면접에서 `문제 -> 설계 근거 -> 구현 -> 검증 -> 한계` 순서로 설명할 수 있다.

상태:

```text
PARTIAL — 로컬 README·역할/구성도·10/23 1m 결과/재현 경로·한계 연결. 최종 demo/공개 묶음·전체 인수는 미완료
```

</details>

## 사용자 직접 타이핑 학습 방식

STM32와 ESP32 firmware는 다음 사이클을 기본으로 한다.

```text
요구사항과 개념 확인
-> 논리적으로 연결된 완전한 코드 블록과 정확한 교체 범위 안내
-> 사용자가 직접 타이핑
-> 저장된 코드 검토와 설명
-> 사용자 build/flash
-> 실제 계측 또는 log 검증
-> 학습 노트와 evidence 저장
```

작업 규칙:

- 연결된 함수·상태 흐름은 한 번에 검토 가능한 완전한 블록으로 설명한다. 무관한 모듈을 함께 바꾸지 않는다.
- 저장된 실제 파일을 다시 읽어 검사하며, Codex는 사용자 요청 없이 학습 대상 펌웨어를 대신 구현하지 않는다.
- 한 단계마다 왜 필요한지, 입력·출력과 실패 조건을 설명한다.
- 사용자 작성 영역과 CubeMX generated 영역을 구분한다.
- compile 성공 뒤에도 해당 Test ID의 실제 수용 기준을 확인한다.
- 사용자 요청 없이 학습 대상 firmware를 대신 완성하지 않는다.

## 중단 기준

다음 상황에서는 기능 추가를 멈추고 전원 제거와 원인 분석을 먼저 한다.

- polarity, short 또는 ground reference가 불확실하다.
- boot/reset 중 PWM이 active다.
- DISARM/timeout에서 actual PWM 또는 motor가 멈추지 않는다.
- PWM nonzero 상태에서 DIR이 바뀐다.
- buck, MDD10A, motor, wire 또는 전자부하가 비정상적으로 뜨겁다.
- 냄새, 연기, spark, fuse trip 또는 배터리 이상이 있다.
- encoder high voltage가 STM32 input 허용 범위를 넘는다.
- plate 또는 PCB를 억지로 휘거나 hole을 넓혀야 조립된다.
- track이 예상과 다른 방향으로 급격히 움직인다.

## 최종 산출물 체크리스트

체크는 명시된 범위의 산출물이 있다는 뜻이다. 해당 요구사항 전체 PASS와 구분한다.

- [ ] 모든 MUST requirement와 Test ID의 판정 완료
- [x] PC-first UART requirements, matrix와 report
- [x] ESP32-STM32 bridge raw log와 screenshot
- [x] MDD10A unpowered inspection
- [x] fuse/switch power bring-up evidence
- [x] XL4015 x2 bench load evidence
- [x] Adapter plate Rev A release와 preflight evidence
- [ ] Adapter plate fabricated fit evidence
- [x] PWM/DIR actual pin static/DMM evidence
- [x] MDD10A logic input static/LED evidence
- [x] PWM frequency/duty와 direction deadtime instrument evidence
- [x] current logic-board power/back-power measurement
- [x] K1 downstream motor-rail DMM·back-power 관측 기록(report 27/30)
- [ ] final K1 rail-off 수용 기준·release 조건 마감
- [x] 단일 모터 단발 구동·교차시험·DIR 보정 보고서(report 31)
- [ ] REQ-MOTOR-005 전체 no-load/소음 조건의 증거. 기존 기능 subset 유지, 정량 전류·온도 후속
- [x] motor-off encoder voltage, dual count와 speed telemetry evidence
- [ ] powered encoder noise와 external speed evidence
- [x] dual drivetrain low-speed report —10/18 선택 지상 기능 범위
- [x] motor-disconnected timeout/DISARM/software-fault output-zero functional evidence
- [x] active DISARM MCU-pin first shutdown-latency baseline
- [x] motor-disconnected active timeout, software-fault next-pulse/latch와 reset-marker boot report
- [x] external-reset motor-input floating FAIL 발견과 signal별 `10 kΩ` pull-down 재시험 PASS
- [x] RevB/permanent motor-input pull-down continuity와 safe-restore report
- [x] P-04B no-CMD/accepted-CMD/timeout/direct-PC7 active-to-latched UART runtime subset
- [x] 실제 S0 감지 경로의 reset 거부 ERR+TEL 및 해제 뒤 explicit reset 성공 same-run evidence(report 26)
- [x] P-04B all-hooks-`0U` isolated STM32/ESP32 build와 artifact hash 기록
- [x] 9/22 all-hooks-`0U` 복구 빌드·플래시 사용자 보고와 no-command safe runtime(report 26/27; flash readback 아님)
- [ ] 과거 별도 esp32_uart_bridge의 M2 hook1U 복구 이력 —현재 esp32_wifi_link 정상 이미지의 선행 조건 아님
- [ ] integrated physical E-stop `T-ESTOP-001~004 + T-ESTOP-005A`와 actual motor-stop report
- [x] 1 m distance/odometry report —10/23 run03/04 실제/추정·오차 기록 범위
- [ ] 후속: MVP-014 / T-MON-001~003 전류·전압 모니터링 증거 — MVP 필수 아님
- [ ] 후속: MVP-015 / T-LOAD-001 외부 온도 —10/23 DEFERRED / NOT_RUN, MVP 선행 아님
- [x] 로컬 README의 소개·역할·사진/구성도·검증 결과 배치
- [ ] 전체 문서 정합성·최종 demo까지 포함한 portfolio release

## 최종 포트폴리오 메시지

아래는 전체 인수 후 전달할 목표 메시지다. 현재 완료 범위는 앞의 현황 표로 제한해 설명한다.

```text
STM32F446RE 기반 하위 구동 제어기를 구현하고,
UART command/telemetry protocol과 safety state machine,
ESP32 command bridge, MDD10A PWM/DIR motor output,
encoder feedback, 한정된 지상 주행·1m 거리 오차 기록,
전원·기구 통합과 fault validation을
요구사항부터 실제 증거까지 추적한 tracked mobile robot platform
```

핵심 강조점:

- STM32가 final drivetrain safety authority다.
- ESP32-S3는 Final MVP production command ingress이고 PC는 필요 시 ESP32 upstream client다. 어느 쪽도 STM32 safety를 우회할 수 없다.
- hardware bring-up을 무전원, signal-only, no-load, lifted, ground 단계로 분리했다.
- command-level zero와 physical output zero를 구분해 검증한다.
- 성공 화면뿐 아니라 계측값, fault와 residual risk를 증거로 남긴다.

## 과거 계획과 측정 이력



아래는 개편 전 문구를 당시 상태로 보존했다. 이 안의 ‘현재’, ‘다음’, ‘미실행’, 과거 좌우 배치와 시간 추정은 해당 기록 시점의 표현이다.

현재의 판정·연결·남은 일은 앞의 현황과 최신 보고서를 따른다. 과거 계획을 현재 장비의 조작 지시로 사용하지 않는다.



<details>
<summary>2026-09-05 기준선·당시 실행 순서·시간 추정</summary>

## 2026-09-05 계획 기준선 — 이력 보존

- Revision: 2026-09-05 RevC/6P/K1 assembly and motor-disconnected control-path checkpoint
- 당시 실행 위치:
  - Firmware: `P-01/ADR-015 ACCEPTED`, `P-02A~P-02C-2 COMPLETE`, `P-03 COMPLETE`, canonical
    `REQ-SAFE-004` 500 ms target acceptance COMPLETE, `P-04A COMPLETE`, `P-04B PARTIAL`; current
    host/static `29/29`. P-04B active-reset reject/released-reset success와 all-hooks-`0U` target
    reflash/no-command safe runtime은 계속 OPEN이다.
  - Physical E-stop: RevC solder와 local no-power continuity/isolation, 18 AWG 6P full
    assembly/cavity/pair truth-table/retention, K1 18 AWG coil lead와 14 AWG `30/87` main lead,
    `P6KE16CA` across `85/86` assembly가 operator-reported PASS다. TX2 bottom-view 해석으로 생긴
    K2 coil 역극성을 실제 배선에서 수정한 뒤 12.24 V motor-disconnected control-only 조건의
    S2 pickup/self-hold, K1 enable, S0 dropout과 S0 release/S1 OFF->ON no-auto-restart도 PASS했다.
  - Boundary/next: MDD10A B+와 motor는 분리·절연돼 있었다. As-built 14 AWG main lead와 TE
    `280756-4` documented AWG 12~10 범위의 편차, 남은 integrated wire-open evidence,
    `T-ESTOP-003`, `T-ESTOP-004`, formal `T-ESTOP-005A`, motor/load/voltage-drop/thermal/transient
    evidence가 OPEN이므로 전체 Physical E-stop과 Final MVP는 `PARTIAL`이다.
- 기구 제작 상태: `USER-REPORTED RECEIVED / EXACT REVISION IDENTITY AND FIT NOT TESTED`. 실제 order source, 치수·hole pattern과 chassis/module fit은 아직 증거가 없다.
- 요구사항·검증 정본: [`../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md`](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)
- 당시 진행 기록: [`../progress/2026-09-05_progress.md`](../progress/2026-09-05_progress.md)
- 당시 bench runbook: [`2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md`](2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md)
- 당시 Physical E-stop evidence: [`../verification/24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md`](../verification/24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md)

아래에는 당시 로드맵의 목표·Gate·계획 근거를 보존한다. 날짜별 progress/report는 실제 수행 결과를 기록하며, 최신 완료 상태와 재개 순서는 맨 위 표를 따른다.

## 당시 기준선 — 2026-09-05

| Workstream | 현재 상태 | 판정 근거 | 다음 행동 |
| --- | --- | --- | --- |
| Historical PC-first STM32 UART MVP | `PASS — bench baseline` | requirements, matrix, CSV, screenshots, test report | production owner로 사용하지 않고 evidence 보존 |
| ESP32-STM32 UART bridge | `PARTIAL` | ADR-015 owner/path ACCEPTED; Gate A/B와 T-BRIDGE-007/008 required runtime, P-03/REQ-SAFE-004 recovery와 P-04A applied-output TEL/ESP parser PASS. P-04B reason/command-age source/static, no-CMD/accepted-CMD/timeout/direct-PC7 active-to-latched runtime subset와 hook-0 isolated build PASS. Default-off reset closeout harness와 current ESP32 build를 준비했고 current host/static은 `29/29`. P-04B active reset reject/released reset success와 current all-hooks-`0U` target reflash/runtime, exact artifact/setup provenance, reset-net evidence와 reverse/asymmetric sign은 open | 집에서 reset harness run -> all-hooks-`0U` 복구/reflash/no-command safe runtime -> P-05 battery |
| MDD10A 무전원 검사 | `PASS` | visual/DMM hard-short inspection | logic input 전 재확인 |
| Fuse/switch power path | `PASS` | OFF 0 V, ON 12.49 V와 wiring evidence | 실제 통합 harness에서 재검증 |
| XL4015 x2 | `CONDITIONAL PASS` | 약 1 A 5분, 약 1.8 A 3분과 회복 전압 기록 | board power/back-power policy 결정 |
| Adapter plate release | `PASS` | A4 1:1 비교와 3.0 mm 수정본까지 확인 | release 기준선 보존 |
| Adapter plate order/fabrication | `USER-REPORTED RECEIVED` | 2026-08-18 order 기록과 2026-08-26 사용자 수령 확인; actual order artifact/source hash는 없음 | 도착품을 RevB source와 물리적으로 대조 |
| Adapter plate fabricated fit | `READY / NOT TESTED` | 제작품은 수령했지만 사진·실측·체결 evidence 없음 | 집 H-01에서 치수/fit/절연 확인 |
| STM32 PWM/DIR | `PASS — motor-disconnected MCU-pin scope` | waveform/direction, active DISARM 23.50 us, timeout/fault/reset과 hook-0 safe restore PASS | 기준선 보존; Physical E-stop |
| MDD10A logic input | `PASS — motor-disconnected input scope` | Permanent pull-down/5-Net, powered/no-motor, final CH1/CH2 19.049/19.058 kHz 6-step와 final all-LOW PASS | MDD10A power-stage/actual motor stop, Physical E-stop closure |
| Encoder | `PARTIAL` | conditioning, dual count/CPS/mRPM, 1560 counts/rev와 encoder-side A=right/TIM5·B=left/TIM3 forward-positive PASS | powered-noise, external tachometer/wheel-speed 검증 |
| Physical E-stop MVP | `PARTIAL` | 기존 direct-PC7 subset에 report 24의 RevC solder/local no-power PASS, 18 AWG 6P full assembly·retention·pair truth table PASS, K1 18 AWG coil/14 AWG main lead와 P6KE assembly, K2 polarity correction 후 12.24 V control-only pickup/self-hold/dropout/no-auto-restart PASS가 추가됐다. MDD10A B+/motor는 분리 상태였고 evidence는 operator-reported/session-attached 범위다 | 14 AWG-to-`280756-4` spec deviation와 remaining wire-open evidence 정리 -> `T-ESTOP-003` conditioned sense -> `T-ESTOP-004` firmware/PWM -> formal motor-disconnected `T-ESTOP-005A`; 이후 load/thermal과 motor |
| First motor no-load | `NOT TESTED` | vendor rated 1.44 A/stall 9 A 확보; actual current/thermal evidence 없음 | `T-ESTOP-001~004 + T-ESTOP-005A` PASS 뒤 실행 |
| Dual drivetrain / chassis | `NOT TESTED` | MDD10A powered channel-to-side mapping과 주행 evidence 없음 | single motor/encoder 후 실행 |

Current strict-parser UART Gate와 MCU-pin safety baseline을 보존한다. Permanent pull-down/5-Net,
board power/back-power와 final perfboard MDD10A-input 19 kHz active 6-step/safe restore까지 PASS했다.
WHEELTEC 회신으로 rated/stall current 입력을 확보하고 K1/F1/main-wire 계산을 완료했다. 2026-09-05
RevC solder와 local no-power screen, 18 AWG 6P full assembly/retention/pair truth table를
operator-reported PASS했다. K1은 18 AWG coil lead, 14 AWG `30/87` main lead와 `85/86`
`P6KE16CA`로 조립했고 coil `91~92.4 ohm`, terminal continuity/retention과 control-only
pickup/dropout을 확인했다. K2는 TX2 bottom-view/component-side 해석 오류로 생긴 coil polarity를
실물에서 수정한 뒤 nominal seal-in/dropout/no-auto-restart를 통과했다. 다만 K1 14 AWG main lead는
`280756-4`의 documented AWG 12~10 범위 밖이므로 released high-current harness 적합성이 아니다.
Conditioned sense, firmware/PWM, direct MDD10A rail, clamp/release timing, voltage-drop/thermal와 actual
motor도 미검증이다. 따라서 조립 완료와 전체 Physical E-stop PASS를 구분하고 Gate/evidence
boundary로 판단한다.

## 실행 대단원과 예상 작업시간

아래 4개 대단원은 전체 일정을 이해하기 위한 **실행·일정 관점**이다. 뒤의 `G0~G8`은
requirement와 evidence 통과 여부를 관리하는 **검증 Gate 관점**이며 서로 대체하지 않는다.
예상시간은 부품 배송 대기를 제외한 실제 설계·구현·계측·문서화 작업시간이다.

| 대단원 | 대응 Gate | 주요 소단원 | 예상 작업시간 | 완료 조건 |
| --- | --- | --- | ---: | --- |
| 1. MCU 저수준 안전 검증 마무리 | `G3`, `G4A` | command-timeout shutdown, software-fault next-pulse suppression/latch, all-hooks-`0U` restore, external-reset boot no-output | 3~5시간 | `COMPLETED` — 세 waveform scope와 safe restore PASS |
| 2. 전원·Physical E-stop | `G4B`, `T-ESTOP-001~004`, `T-ESTOP-005A` | USB/buck back-power, K1/K2/S0/S2/opto/F1 회로·배선, sense/latch/reset, motor-disconnected nominal energy-cut | 8~16시간 | power policy와 nominal motor-disconnected E-stop MVP Gate PASS |
| 3. 첫 실제 motor 구동 | `G5`, `T-ESTOP-007` | lifted single motor 5~10%, current/heat/smell/noise, MDD channel/side/direction, powered encoder noise, actual stop/no-auto-restart | 6~12시간 | 한쪽 motor와 encoder, stop path evidence PASS |
| 4. 양쪽 궤도·이동·odometry | `G6`, `G7` | dual motor mapping, 전진/후진/제자리 회전, wheel-travel scale, 1 m distance error, final fault/stop regression | 12~24시간 | 저속 drivetrain와 1 m odometry acceptance evidence PASS |

최초 합계는 **29~57시간**이었다. 대단원 1 완료 후 남은 순수 작업시간은 **26~52시간**이다.
2026-08-28 selected component 무전원 screen, P-03 scoped target runtime과 canonical
`REQ-SAFE-004` 500 ms target acceptance를 앞당겨 닫았고 2026-08-29 P-04A applied-output
telemetry도 닫았다. P-04B는 reason/command-age source/static과 target runtime subset까지 진행했지만
active reset reject/released reset success와 hook-0 target reflash/runtime restore가 남아 `PARTIAL`이다.
2026-09-05에 crimp-tool/6P first-article/full assembly와 K1/K2 control-only 조립·시험을
앞당겨 닫았다. 현재 Physical E-stop critical path는 14 AWG terminal spec deviation와 remaining
wire-open record, `T-ESTOP-003 -> T-ESTOP-004 -> formal T-ESTOP-005A`, 이후 motor/load/thermal
evidence다. 위 `26~52시간`은 2026-08-30까지의 planning range이며 2026-09-05 완료분을 뺀 새
잔여시간은 아직 재산정하지 않았다. 기존 `2~3주` 수치도 현재 일정 약속으로 사용하지 않는다.

### 대단원 간 직렬 순서 — 2026-09-05 계획 이력

```text
완료: UART Gate C + 대단원 1 timeout/fault/reset MCU-pin + P-03 300 ms target runtime/safe restore + REQ-SAFE-004 500 ms target acceptance
-> run04 safe build/flash/UART/D0~D3 all-LOW restore 완료
-> P-04A applied-output telemetry + hook-0 safe restore 완료
-> P-04B reason/age + no-CMD/timeout/direct-PC7 active-to-latched runtime subset 완료, PARTIAL
-> 완료: default-0U P-04B E-stop-reset test harness + host/static contract + current ESP32 isolated build
-> 다음 HOME/BOARDS: active reset 거부 ERR+TEL pair -> release 뒤 explicit reset 성공
-> all-hooks-0U 양 board reflash -> ARM/CMD TX 0 no-command safe runtime
-> P-04B COMPLETE 뒤 P-05 battery -> P-06 odometry
-> 병행 HOME: received plate identity/fit와 E-stop mounting/strain-relief 확인
-> 완료: RevC solder/local no-power screen + 18 AWG 6P first-article/full assembly/retention/pair truth table
-> 완료: K1 18 AWG coil/14 AWG main/P6KE assembly + K2 polarity correction + 12.24 V control-only nominal path
-> 다음 Physical E-stop: remaining integrated wire-open record -> T-ESTOP-003 conditioned PC7
-> T-ESTOP-004 conditioned firmware/PWM latch
-> 14 AWG terminal deviation 및 release coordination 정리 -> formal motor-disconnected T-ESTOP-005A direct rail
-> 대단원 3 lifted single motor
-> 대단원 4 dual drivetrain + odometry
-> low-level drivetrain MVP acceptance
```

대단원 1~4의 실제 energy-on 시험은 safety evidence 관점에서 직렬이다. 다만 부품 배송 중에는
[`2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`](2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md)의
`P-01~P-09`를 병렬로 수행한다. `T-ESTOP-005B` 단일고장 확장은 MVP 뒤 별도 V-cycle이다.

### Received PC plate identification and fit Gate

2026-08-26 사용자는 custom PC adapter plate가 이미 도착했다고 확인했다. 저장소의
`2026-08-18_adapter_plate_revB_PC3T_hole3p0_order` DWG/DXF가 실제 제조 source일 가능성은
높지만 주문 artifact·사진·실측이 없어 아직 동일성을 입증하지 않았다. 따라서 plate 부재나
주문 미제출을 blocker로 두지 않고 physical evidence만 집 `H-01`로 분리한다.

집에서 모든 전원을 분리하고 다음을 확인한다.

1. 도착 plate의 top/bottom/edge 사진과 폭·높이·두께를 기록한다.
2. RevB 후보의 `8 x diameter 3.0 + 21 x diameter 3.3 + 2 x diameter 30 mm` 패턴과 대조한다.
3. 억지 가공이나 plate 휨 없이 chassis에 체결한다.
4. universal PCB, XL4015 x2와 MDD10A를 무전원 dry fit한다.
5. USB·terminal 접근, spacer, 납땜면 절연과 cable path를 확인한다.
6. K1/K2/F1/F2는 plate/perfboard/inline bracket, S0/S1/S2는 operator panel로 분류하고
   추가 drilling 필요 여부를 결정한다.

현재 카페에서는 이 실물 결과를 추정하지 않는다. `P-04B`는 active reset 거부의
`ERR,type=ESTOP_RESET,code=ESTOP_ACTIVE` + `TEL state=FAULT,reason=ESTOP_ACTIVE` pair,
release 뒤 explicit reset 성공, all-hooks-`0U` 양 board reflash와 ARM/CMD TX 0
no-command safe runtime 순서로 닫는다.

</details>

<details>
<summary>2026-09-05 병렬 작업·예상 세션·당시 결정 목록</summary>

## 병렬 실행 계획 — 2026-09-05 이력

P-01~P-09의 scope 정본은
[`2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`](2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md)다.
2026-09-05에는 RevC/6P/K1 조립과 K2/K1 control-only subset까지 완료했다.
아래 software/document 작업과 남은 무전원 검증은 motor-energy 없이 병렬로 진행할 수 있으며,
Physical E-stop의 현재 실행 순서는
[`remaining bench gates`](2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md)를 따른다.

1. `[COMPLETED / ADR-015] P-01`: ESP32-S3 단일 production ingress, USART1 production/USART2 bench-only와 source-loss recovery 정책을 확정했다.
2. `[COMPLETE] P-02B`: test hook과 분리된 production mapper module, independent vectors/static source contract의 당시 `23/23` checkpoint와 full build를 닫았다.
3. `[PASS / HISTORICAL 24/24] P-02C-1`: provisional DIR polarity를 명시한 signed-output adapter와 fail-safe range/error 경로를 추가했다. 당시 no-caller section의 `--gc-sections` 제거는 P-02C-2에서 해소됐다.
4. `[COMPLETE / HISTORICAL 25/25] P-02C-2`: validation/ARMED/3x E-stop/mapper/상호 배타 output/success-only commit+ACK caller와 실패 시 stop/zero/ERR/return 계약을 연결했다. 당시 32-object forced build와 nonzero ELF linkage PASS이며 flash/board runtime은 pending이다.
5. `[COMPLETE — 300 ms P-03 + 500 ms REQ-SAFE-004 SCOPED TARGET RUNTIME + RUN04 SAFE RESTORE] P-03`: pre-RX timeout helper가 output/stored command zero -> `DISARMED`를 강제하고, accepted `ARM`이 default 300 ms first-CMD window를 다시 시작한다. Historical P-03 canonical `26/26`, forced 32-object build와 ELF `29268/172/2832`, motor/LiPo-disconnected 300 ms target UART/PWM recovery와 당시 all-hooks-`0U` safe restore가 PASS했다. Canonical 500 ms run03도 same-run UART/PWM acceptance를 PASS했고 run04에서 source hook `0U`, safe build/flash/UART와 D0~D3 10 s all-LOW restore를 PASS했다. Exact controlled artifact linkage, electrically captured reset timing, clean electrical cold-start와 actual motor는 범위 밖/pending이다.
6. `[P-04A COMPLETE / P-04B PARTIAL] P-04`: software-cached signed left/right applied PWM과 reason/command-age를 STM TEL 및 ESP parser/log에 연결했고 current canonical `29/29`이다. P-04B target에서는 no-CMD sentinel, accepted-CMD age reset, timeout과 direct-PC7 `ESTOP_ACTIVE -> ESTOP_LATCHED` subset을 PASS했다. Reset-rejected 식별 계약은 active 상태의 `ERR,type=ESTOP_RESET,code=ESTOP_ACTIVE`와 유지되는 `TEL state=FAULT,reason=ESTOP_ACTIVE` pair다. Default-off reset closeout harness와 current ESP32 isolated build는 PASS했지만 이 pair의 runtime과 release 뒤 `DISARMED/ESTOP_RESET` 성공은 아직 실행하지 않았다. 이어 all-hooks-`0U` 양 board reflash와 ARM/CMD TX 0 no-command safe runtime까지 확인한 뒤 P-04B를 완료한다. Battery actual source는 P-05로 분리한다.
7. `P-05`: battery ADC divider, calibration과 low-voltage policy를 설계·검증한다.
8. `P-06`: encoder count에서 wheel distance와 1 m odometry를 계산하는 경로를 구현한다.
9. `P-07`: received adapter plate identity/fit, E-stop mounting freeze와 track/fastener/strain-relief를 검증한다. 완료된 6P cavity map을 보존하고 permanent labels와 남은 wire-break/독립성 기록을 닫는다.
10. `P-08`: F1 `257`/ordered `287` identity, S1 DC rating basis와 계측표를 닫는다.
11. `P-09`: 부품별 입고검사표와 `T-ESTOP-001~004 + T-ESTOP-005A` capture sheet를 미리 만든다.

K1/S0/S2/VO617A-3/P6KE/F2의 지정된 `A-01` 무전원 screen은 report 19에 기록했다.
6P cavity/crimp/retention과 RevC/K1 조립의 완료된 subset은 report 24로 이어진다.
Power-off reentry와 K2 post-rework direct continuity 뒤 남은 `T-ESTOP-002` wire-break/독립성을
확인하고 `T-ESTOP-003~004`를 진행한다. `T-ESTOP-001~004` 전체 PASS 뒤
`T-ESTOP-005A -> lifted single motor 5~10% -> T-ESTOP-007 -> dual
drivetrain -> 1 m odometry` 순서를 지킨다. `FM-ESTOP-014`와
`T-ESTOP-005B`는 지우지 않고 post-MVP residual-risk V-cycle로 추적한다.

## 예상 작업 세션

아래 시간은 5시간 내외의 작업 세션 기준 추정이며, 계측 장비와 하드웨어 상태에 따라 달라진다.

| Session | 목표 | 예상 | 주요 산출물 |
| --- | --- | --- | --- |
| S1 | 발주 기록 + motor pin/frequency/channel 결정 + CubeMX | 2~4 h | decision record, `.ioc` change |
| S2 | safe motor-output module + STM32 pin 단독 시험 | 3~5 h | firmware, waveform/measurement |
| S3 | MDD10A logic input test | 2~4 h | checklist, wiring photo, signal evidence |
| S4 | plate fit + board power policy + encoder voltage | 2~4 h | fit record, DMM log |
| S5 | first motor no-load | 2~3 h | current/heat observation, video |
| S6 | encoder count와 speed telemetry | 3~5 h | count/sign log, TEL evidence |
| S7 | dual drivetrain 저속 시험 | 3~5 h | direction map, motion video |
| S8 | fault와 1 m acceptance | 3~5 h | fault evidence, distance table |
| S9 | 최종 matrix와 portfolio packaging | 3~5 h | README, evidence index, demo |

## Gate별 blocking decisions

### G3 전에 확정

- final PWM frequency
- MDD10A channel 1/2의 left/right mapping
- DIR level과 vehicle-forward 관계
- 첫 motor 후보

### G4~G5 전에 확정

- USB/buck 동시 연결 금지 또는 격리 방식
- fabricated plate fastener와 insulating spacer
- encoder supply와 input protection
- initial test duty와 fuse

### G7 전에 확정

- encoder counts per revolution 또는 실측 scale
- track effective travel scale
- low-voltage warning와 motor-stop threshold
- 1 m test procedure와 repeat count

### 최종 MVP 이후 결정

- CAN transceiver와 USB-CAN adapter
- FreeRTOS task period/priority
- LL migration target
- IMU owner STM32 또는 ESP32
- ROS 2 transport와 autonomy stack

</details>

<details>
<summary>2026-07~08월 MDD 입력·UART·PWM 상세 시험 이력</summary>

- 2026-07-26 battery 12.36 V, MDD10A input 12.35 V에서 powered/no-motor 6-step LED sequence를 통과했다.
- 양 채널 PWM/DIR swap을 진단·교정하고 `PB6->PWM1`, `PC8->DIR1`, `PB7->PWM2`, `PC9->DIR2`를 bench mapping으로 고정했다.
- 2026-07-29 수정된 direction-change 순서로 같은 6-step LED sequence와 final all-off를 다시 통과했다.
- 2026-07-29 임시 10%-limited UART hook으로 active timeout과 `DISARM`에서 MDD10A LED all-off를 확인했다. 당시 범위는 powered/no-motor functional scope PASS였고 actual PWM pin/waveform, fault/E-stop과 motor stop은 미검증이었다.
- 시험 뒤 UART hook을 `0U`로 복구하고 default scripted sequence 전체 all-off를 재확인했다.
- 2026-07-30 임시 dual-channel 10% button hook으로 `Error_Handler()` fault를 주입했다. MDD10A all-off, `PB6/PB7/PC8/PC9=0 V`와 reset 전 latch를 확인했다.
- 시험 뒤 `MOTOR_OUTPUT_PIN_TEST_ENABLED`와 `MOTOR_FAULT_INJECTION_TEST_ENABLED`를 모두 `0U`로 복구하고 B1 무출력을 재확인했다. Exact shutdown latency와 physical E-stop은 포함하지 않는다.
- 2026-08-03 motor-disconnected B1 six-step logic-analyzer capture에서 양 채널 `20.1005 kHz`, 약 `10.05%` PWM과 direction 전·후 PWM-zero `1 ms 이상`을 확인해 waveform/direction timing 하위 게이트를 `PASS`했다.
- 2026-08-03 safe-source checkpoint에서 temporary hook `0U`, contract `15/15`, STM32 Debug/ESP isolated build와 STM32 safe flash/no-output 회귀를 확인했다. 이후 response-gated Gate A/B runtime과 2026-08-04 active DISARM capture를 수행했다.
- 2026-08-04 active DISARM은 UART RX frame end부터 PB6/PB7 last edge까지 `23.50 us`, PWM stop부터 ACK start까지 `62.75 us`였다. MCU-pin first baseline만 PASS하며 MDD10A/motor/E-stop을 포함하지 않는다.
- 2026-08-04 safe-image UART runtime behavior는 exact startup, ARM/CMD 0과 TEL 118/118 DISARMED/zero/error 0으로 PASS했고, 이어서 wrong-ACK vector도 PASS해 `T-BRIDGE-007` required behavior를 닫았다. 당시 worktree/test image의 wrong-ACK hook `1U`는 historical controlled state다.
- 2026-08-06 T-BRIDGE-008A duplicate-required-`seq` ACK rejection/recovery subvector를 PASS했다. 시험 뒤 모든 test hook `0U`, contract `15/15`, STM32CubeIDE build/reflash와 post-READY 14.42 s/TEL 150 safe UART regression을 완료했다. 당시 safe ELF SHA-256은 `25885322BD28B19456498A37C14B87D039984A96F2E2EA30CC1764A36E086A2A`였고, trailing-comma vector 직전의 historical checkpoint로 보존한다.
- 2026-08-06~07 T-BRIDGE-008A trailing-comma ACK rejection/recovery subvector도 PASS했다. 시험 뒤 모든 test hook `0U`, contract `15/15`, controlled string 부재, safe reflash와 post-READY 15.51 s/TEL 160 safe UART regression을 완료했다. Post-Clean full build도 31개 object 전체를 재컴파일·링크해 `0 errors / 0 warnings`였고 retained safe artifact hashes를 재현했다. 당시 safe ELF SHA-256은 `3526206C7E2043634029B15B7D41F9C80B136904FCA72FB46D8CA24F4119DEE4`이며 required-`seq` uint32-overflow vector 직전의 historical checkpoint로 보존한다.
- 2026-08-07 T-BRIDGE-008A required-`seq` uint32-overflow ACK rejection/recovery subvector도 PASS했다. `seq=4294967296`을 1회 거부하고 500 ms same-seq retry 뒤 exact ACK/PONG에서만 READY가 열렸으며 post-READY TEL 140/140은 safe였다. 시험 뒤 모든 hook `0U`, contract `15/15`, protocol source 재컴파일과 ELF relink `0 errors / 0 warnings`, controlled string 부재, safe reflash와 post-READY 14.43 s/TEL 145 safe UART regression을 완료했다. 당시 safe ELF SHA-256은 `244DD5D31192591AA35866D7529FF7596D3A56CE87E0596F34BFFDBB459E5F6B`다. Physical setup provenance는 pending이었다.
- 2026-08-11 T-BRIDGE-008A partial-frame-name ACK rejection/recovery subvector도 PASS했다. `AC,...`을 unknown frame으로 1회 거부하고 500 ms same-seq retry 뒤 exact ACK/PONG에서만 READY가 열렸다. 시험 뒤 모든 hook `0U`, contract `15/15`, full build `0 errors / 0 warnings`, controlled literal 부재, safe reflash와 post-READY 약 16.27 s/TEL 164 safe UART regression을 완료했다. 당시 safe ELF SHA-256은 `3567C9266C2D46DD920C8DAD6DE29656EBBC0BA73AB35CF1D55CC9368EABF4CA`다. Physical setup provenance는 pending이었다.
- 2026-08-12 embedded CR, control byte `0x01`와 overlong startup response를 거부하고 same-seq retry 뒤 exact ACK/PONG에서만 READY가 되는 남은 T-BRIDGE-008A vectors를 PASS했다. T-BRIDGE-008B도 malformed/unknown STM32 command 8/8 거부, TEL 200/200 safe와 final matching PING/PONG recovery를 PASS했다. All-hooks-`0U`, contract `15/15` 뒤 final exact startup, READY 후 약 12.2 s와 post-READY TEL 123/123 safe를 확인했다. Safe STM32 ELF SHA-256은 `46A80919B8ECE0521CBFA0861D74446F51904F7D9967517DCDC63118EA73B98A`, safe ESP32 BIN SHA-256은 `4321B4BF2811590167EB7DCEF58CA84ABE5C0C7EEC67656E20D0EFD787A2724D`다. Exact runtime linkage와 log-embedded setup provenance는 pending이다.
- 2026-08-12 motor-disconnected timeout/fault/reset 시험을 수행했다. 300 ms timeout은 UART-calibrated frame-end-to-last-edge 약 `299.690 ms`와 이후 약 `8.939 s` no-reactivation으로 통과했다. Software fault는 marker 뒤 expected next PWM pulse가 억제되고 약 `2.052 s` latch를 유지했다. External reset의 부동 HIGH FAIL 뒤 네 signal별 `10 kΩ` pull-down을 추가해 5 s 전 구간 LOW를 확인했다. 최종 모든 hook `0U`, contract `15/15`, READY 뒤 15.4 s/TEL 155 safe UART 회귀도 통과했다. 상세 evidence boundary는 verification report 16을 따른다.
- 2026-08-18 permanent perfboard MDD10A-input에서 nominal 19 kHz 양 채널 active 6-step,
  inactive-channel LOW와 direction 전후 약 2 ms zero interval을 PASS했다. 시험 뒤 모든 hook을
  `0U`로 복구하고 contract `15/15`, B1 no-output와 final 5 s D0~D3 all-LOW를 확인했다.

</details>

<details>
<summary>2026-09-29 개편 직전의 요약·Gate 설명·학습 규칙·체크리스트</summary>

이 기록에는 최신 요약과 과거 설명이 함께 남아 있었다. 현재 안내는 위에서 정리했다.

G0의 기존 MVP-001~012 표기는 이미 매트릭스에 존재하는 물리 E-stop MVP-013을 포함하도록 바로잡았다.

작은 조각 단위의 옛 코드 안내 규칙은 프로젝트 AGENTS.md와 사용자 선호에 맞춰 연결된 완전한 블록 단위로 정리했다.

## 문서 기준

- 현재 상태 갱신: **2026-10-01**. 실제 작업 재개는 [현재 작업 현황](../handoff/CURRENT_SESSION_CONTEXT.md)과 [9/29 진행 기록](../progress/2026-09-29_progress.md)을 따른다. 다음 작업은 [A/M1 실제 전진 방향 확인](2026-09-29_Next_Session_M1_Direction_and_Bench_Closeout_ko.md)이다.
- 이 문서는 MVP 종료선과 검증 Gate를 보존하는 전체 로드맵이다. 아래 9/5 기준선·잔여시간·직렬 순서는 당시 계획 이력이며, 그 안의 `현재/OPEN/다음`을 오늘의 미완료 항목으로 해석하지 않는다.

| 분야 | 현재 확인된 범위 | 다음 작업과 근거 |
| --- | --- | --- |
| UART·E-stop 펌웨어/PWM | T004 conditioned sense/latch/reset/wire-open 및 all-hooks-0U 복구 PASS; 당시 정적 검사 30/30 | [report 26](../verification/26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)의 완료 범위를 보존 |
| 전원·물리 E-stop | 버스바 두 개, MDD B+=K1 87/B−=GND 연결; 모터 분리 T005A 관측과 복구 완료, 전체 판정 PARTIAL | [report 27](../verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md)의 rail-off 기준·부품/단자 적합성 미결 항목 정리 |
| 엔코더 영구 배선 | report 28의 납땜·저항·전원 검사 이후 실제 입력 LOW 0V/HIGH 약 2.86V와 손회전 사용자 보고 PASS. 현재 A=left/JENC_1/TIM3, B=right/JENC_2/TIM5; 교환 후 독립성·전진 부호·정지 0 PASS | [report 29](../verification/29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md)를 기준으로 M1 한 번 저듀티 구동·자동 종료 경로 준비 |
| 첫 실모터·주행 | A/M1 양·음수 회전, B/M2 DIR 보정 후 실제 양방향10%/300ms·timeout·CPS0 복귀 확인 | [report31](../verification/31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md): A 실제 전진 방향, 전류/열/부하/노이즈와 전체 E-stop·주행은 남음 |
| IMU·CAN | IMU 헤더 배선까지; CAN 모듈 보유·PA11/PA12 예약 | 통합은 후속 단계. IMU 동작과 CAN 통신 PASS로 간주하지 않음 |

9/26 좌우 정정 후의 손회전 PASS는 새 사용자 보고이며 전동 구동의 증거는 아니다.
[report 30](../verification/30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)에 warm reset169TEL과 rail·배터리 관측을 마감했다.
ESP 수동 콘솔은 사용자 입력·빌드·플래시·실제 구동까지 완료했고 현재 M2 역방향 시험1U다.
report31의 관측은 기존T005A 선행 gate를 충족했다는 소급 판정이 아니며, 전체T005A PARTIAL을 유지한다.
과거 encoder 로그는 당시 배선 조건으로 보존한다. 기본 저전압 경고/정지는 첫 주행 전에 준비한다.

Exit criteria:

- `MVP-001~012`와 하위 요구사항이 verification matrix에 존재한다.
- actual PWM zero, fabricated fit처럼 기존에 혼동되던 검증 범위가 분리돼 있다.

상태:

```text
PASS - 2026-07-24 V-model refresh
```

남은 Exit criteria:

- STM32, ESP32와 sensor의 최종 5 V 공급 분담을 정한다.
- USB와 buck 동시 연결 시 back-powering을 막는 규칙을 정한다.
- 실제 장착 harness에서 polarity, continuity와 output voltage를 다시 확인한다.

상태:

```text
CONDITIONAL PASS - signal-only firmware 작업은 진행 가능, board power 통합은 아직 금지
```

상태:

```text
PARTIAL - G3와 G4A motor-disconnected input scope, permanent 10 kΩ/5-Net, G4B board power와 final 19 kHz active/safe restore PASS. Exact artifact linkage, fabricated fit, MDD10A power stage, Physical E-stop와 actual motor pending
```

실행 순서:

1. 사용할 motor와 encoder wire를 식별한다. `MG540-A/B`와 six-pad map은 완료했다.
2. STM32를 연결하지 않고 encoder supply와 A/B voltage를 측정한다. 15 kΩ loaded-voltage 범위는 완료했다.
3. 각 A/B에 `1 kΩ series + MCU-side 15 kΩ pull-down`을 적용한다. 두 motor 모두 conditioning node HIGH 3.06~3.07 V를 확인했다.
4. Motor power 없이 TIM3 PB4/PB5와 TIM5 PA0/PA1 dual hand-rotation count/sign을 확인한다. 두 encoder 동시 연결의 독립 count와 방향별 50회전 `1560 counts/output rev` 보정까지 완료했다.
5. 16-bit TIM3와 32-bit TIM5의 modular delta, wrap-safe 누적 count, nominal 100 ms counts/s와 signed mRPM 변환을 확인한다. Synthetic wrap/mRPM self-test, stationary와 305-row dynamic bench log까지 완료했다.
6. CPS를 production UART `TEL`의 `left_cps/right_cps`로 전달하고 ESP32 parser에서 확인한다. 독립 CW/CCW, inactive channel zero와 stop-to-zero까지 완료했다.
7. 한쪽 motor만 MDD10A에 연결하고 track/wheel을 완전히 띄운다.
8. output disabled 상태부터 확인한다.
9. 5~10% forward pulse, zero, reverse pulse를 짧게 시험한다.
10. timeout과 DISARM stop을 실제 회전 상태에서 확인한다.
11. current, heat, smell, noise와 vibration을 기록한다.

Exit criteria:

- encoder voltage가 STM32-safe로 판정된다.
- motor가 저 duty 전진·후진에 안정적으로 반응한다.
- timeout/DISARM에서 실제 motor가 정지한다.
- 과열, 과전류, 냄새와 비정상 진동이 없다.

상태:

```text
PARTIAL - encoder conditioning, dual count/sign, 50-rev 1560 scale, wrap-safe CPS/mRPM, production TEL -> ESP32와 encoder-side vehicle forward-positive mapping PASS; external tachometer/wheel-speed, powered-noise와 motor no-load pending
```

구현·시험:

- TIM3와 TIM5 encoder mode 설정
- [x] encoder-side 좌우 signed count와 forward sign 확인
- fixed interval count delta와 CPS 또는 wheel speed 계산
- TEL에 left/right measurement 반영
- [x] A=right/TIM5, B=left/TIM3 encoder-side map 고정
- [ ] MDD10A powered channel 1/2와 실제 좌우 motor map 고정
- lifted straight, backward와 rotation
- 저속 ground straight와 rotation
- UART disconnect, timeout과 DISARM actual stop

Exit criteria:

- 좌우 independent direction과 부호가 문서와 일치한다.
- TEL에서 실제 count/speed 변화가 관찰된다.
- 저속 전진, 후진과 제자리 회전이 가능하다.
- fault 상황에서 양쪽 track이 정지한다.

상태:

```text
PARTIAL - production CPS TEL과 encoder-side A=right/TIM5, B=left/TIM3 forward-positive map PASS; MDD10A powered channel-to-side mapping과 drivetrain tests pending
```

상태:

```text
PLANNED
```

## 사용자 직접 타이핑 학습 방식

STM32와 ESP32 firmware는 다음 사이클을 기본으로 한다.

```text
요구사항과 개념 확인
-> 작은 코드 블록 안내
-> 사용자가 직접 타이핑
-> 저장된 코드 검토와 설명
-> build/flash
-> 실제 계측 또는 log 검증
-> 학습 노트와 evidence 저장
```

작업 규칙:

- 한 번에 큰 모듈 전체를 복사하지 않는다.
- 한 단계마다 왜 필요한지, 입력·출력과 실패 조건을 설명한다.
- 사용자 작성 영역과 CubeMX generated 영역을 구분한다.
- compile 성공 뒤에도 해당 Test ID의 실제 수용 기준을 확인한다.
- 사용자 요청 없이 학습 대상 firmware를 대신 완성하지 않는다.

## 최종 산출물 체크리스트

- [ ] 모든 MUST requirement와 Test ID의 판정 완료
- [x] PC-first UART requirements, matrix와 report
- [x] ESP32-STM32 bridge raw log와 screenshot
- [x] MDD10A unpowered inspection
- [x] fuse/switch power bring-up evidence
- [x] XL4015 x2 bench load evidence
- [x] Adapter plate Rev A release와 preflight evidence
- [ ] Adapter plate fabricated fit evidence
- [x] PWM/DIR actual pin static/DMM evidence
- [x] MDD10A logic input static/LED evidence
- [x] PWM frequency/duty와 direction deadtime instrument evidence
- [x] current logic-board power/back-power measurement
- [ ] final K1 downstream motor-rail back-power/rail-off measurement
- [ ] first motor no-load report
- [x] motor-off encoder voltage, dual count와 speed telemetry evidence
- [ ] powered encoder noise와 external speed evidence
- [ ] dual drivetrain low-speed report
- [x] motor-disconnected timeout/DISARM/software-fault output-zero functional evidence
- [x] active DISARM MCU-pin first shutdown-latency baseline
- [x] motor-disconnected active timeout, software-fault next-pulse/latch와 reset-marker boot report
- [x] external-reset motor-input floating FAIL 발견과 signal별 `10 kΩ` pull-down 재시험 PASS
- [x] RevB/permanent motor-input pull-down continuity와 safe-restore report
- [x] P-04B no-CMD/accepted-CMD/timeout/direct-PC7 active-to-latched UART runtime subset
- [ ] P-04B active reset 거부 ERR+TEL pair와 release 뒤 explicit reset 성공 same-run evidence
- [x] P-04B all-hooks-`0U` isolated STM32/ESP32 build와 artifact hash 기록
- [ ] P-04B all-hooks-`0U` 양 board reflash와 ARM/CMD TX 0 no-command safe runtime
- [ ] integrated physical E-stop `T-ESTOP-001~004 + T-ESTOP-005A`와 actual motor-stop report
- [ ] 1 m distance/odometry report
- [ ] portfolio-ready README와 short demo

</details>

## 관련 문서

- [현재 작업 현황](../handoff/CURRENT_SESSION_CONTEXT.md)
- [9/29 진행 기록](../progress/2026-09-29_progress.md)
- [하드웨어 재개 계획](2026-09-29_Next_Session_M1_Direction_and_Bench_Closeout_ko.md)

- [`2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`](2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md)
- [`../progress/2026-08-25_progress.md`](../progress/2026-08-25_progress.md)
- [`../../00_Project_Charter/01_Goal_and_Scope.md`](../../00_Project_Charter/01_Goal_and_Scope.md)
- [`../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md`](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)
- [`../../01_System_Architecture/06_MCU_Pin_Allocation_Candidate_ko.md`](../../01_System_Architecture/06_MCU_Pin_Allocation_Candidate_ko.md)
- [`../../01_System_Architecture/08_Motor_Driver_and_HBridge_Control_ko.md`](../../01_System_Architecture/08_Motor_Driver_and_HBridge_Control_ko.md)
- [`../../01_System_Architecture/09_STM32_ESP32_UART_Interface_Contract_ko.md`](../../01_System_Architecture/09_STM32_ESP32_UART_Interface_Contract_ko.md)
- [`../../01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md`](../../01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md)
- [`../../01_System_Architecture/12_Power_Distribution_and_Safety_Architecture_ko.md`](../../01_System_Architecture/12_Power_Distribution_and_Safety_Architecture_ko.md)
- [`../../01_System_Architecture/16_Control_Loop_and_State_Machine_ko.md`](../../01_System_Architecture/16_Control_Loop_and_State_Machine_ko.md)
- [`../../01_System_Architecture/17_Drivetrain_Kinematics_and_Odometry_Plan_ko.md`](../../01_System_Architecture/17_Drivetrain_Kinematics_and_Odometry_Plan_ko.md)
- [`../../01_System_Architecture/18_Fault_Model_and_Safety_Cases_ko.md`](../../01_System_Architecture/18_Fault_Model_and_Safety_Cases_ko.md)
- [`../../02_Hardware_Validation/README.md`](../../02_Hardware_Validation/README.md)
- [`../../08_Mechanical_Design/README.md`](../../08_Mechanical_Design/README.md)
