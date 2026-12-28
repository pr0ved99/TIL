# Electrical Design

**12/29 · [검증 69](../docs/verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[배터리 단독 비교](../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_carpet_12/README.md)의 E5V와 [이후 USB 인식](../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/README.md)은 서로 다른 시점이다. 현재 점퍼·전원선 연결은 실물 확인이 필요하다. 전장 설계 변경은 없다.

**12/28 · [검증 68](../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[전압 비교점](../assets/logs/pcb_design/2026-12-22_first_board/voltage_correction_check.csv), [전류 기준](../assets/logs/pcb_design/2026-12-22_first_board/current_c71/README.md), [온도 저항](../assets/logs/pcb_design/2026-12-22_first_board/temperature_c72/README.md)을 대조했다. 명목 환산식을 유지한다. 회로와 제조 자료는 그대로다.

**12/27 · [검증 67](../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　[현재 K1 후단](KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_K1_preflight.html#mount)에는 MDD10A B+가 연결돼 있다. 엔코더 플러그 교환은 차체 만능기판에서 이뤄졌다. 쉴드 제조 자료에는 변경이 없다.

**12/24 · [RevA.3 1호 센서 장착 결과](../docs/verification/65_RevA3_C49_2026-12-24_ko.md)**　J3·J4 전류, J5·J6 온도, J7·J8 전압 입력의 응답을 확인했다. [실제 전류 배선](../assets/logs/pcb_design/2026-12-22_first_board/sensor_placement_c35/installed.md)과 [무전원 검사](../assets/logs/pcb_design/2026-12-22_first_board/motor_path_c37/README.md)는 차체 쪽 변경이다. 쉴드 설계와 제조 파일은 유지했다.

**12/23 · RevA.3 1호 조립·장착**　정상 전원에서 U1 허용 신호와 U2 두 경로를 확인했다. J3·J4는 별도 부하로 직류 응답을 확인했다. 전원 차단 시 격리와 온도 입력은 미검증이다. [검증 60](../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md) · [실물 배선](KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_K1_preflight.html#mount) · [1호 전압 기록](../docs/verification/51_RevA3_First_Board_Inspection_ko.md)

**12/14 수령**　RevA.3 미실장 PCB 5장. 외관 이상 없음, 외곽 약 70 × 57 mm 관측. 1호 식별과 접점별 검사 결과는 [입고 시험표](../docs/verification/51_RevA3_First_Board_Inspection_ko.md)에서 관리한다. 설계·제조 검토와 실물 합격 판정은 구분한다.

**[12/13 Rev C 만능기판 전체 배선도](VeroRoute/exports/TMR_Perfboard_RevC_CURRENT.pdf)** · 부품면과 좌우 반전 납땜면에 JLIDAR 전원·UART 네 가닥을 반영했다. JLIDAR 4번은 JENC_1 1번과 한 가닥으로 이어지며 JDBG_UART 직결선은 없다. 3쪽에 핀별 확대도가 있다. [면별 원본 출력과 확인 범위](VeroRoute/exports/README.md)

**12/12 JLIDAR 배선 실측.** [현재 만능기판 원본과 핀표](VeroRoute/README.md) 및 [전원·UART 양면 확대도](VeroRoute/exports/TMR_Perfboard_RevC_LiDAR_Power_UART_2026-12-11.pdf)에 반영한 네 가닥으로 스캔을 수신했다. 엔코더 두 개 연결 시 JLIDAR 유지 전압은 사용자 실측 4.99 V였다. [12/12 기록](../docs/progress/2026-12-12_progress.md)

**12/09 만능기판 IMU 전원.** CN7-16에서 IMU 소켓 VCC까지 연결했고 모듈 장착 후 3.31 V를 측정했다. [IMU 전원 상세 PDF](VeroRoute/exports/TMR_Perfboard_RevC_IMU_3V3_2026-12-09.pdf) · [소켓 핀표와 VRT](VeroRoute/README.md)

**12/08 주문 완료.** RevA.3 미실장 PCB 5장을 JLCPCB에 주문했다. 입고 뒤 제조 도면으로 수량·외관·홀 위치를 대조한다. [12/08 발주 기록](../docs/progress/2026-12-08_progress.md)

**12/02 모니터 쉴드 RevA.3.** J9·J10과 C9, 동박 외곽 이격 0.50 mm를 반영한 제조 ZIP, 기본 도면 및 한 세트 구매표를 대조했다. [마감과 남은 작업](../docs/progress/2026-12-02_progress.md) · [발주 수량표](KiCAD/TMR_Monitor_Shield_RevA/RevA3_Order_BOM_2026-12-01.xlsx)

**11/28 모니터 쉴드 RevA.** 전류·온도 필터를 재배치하고 아랫면에 공통 GND 면을 적용했다. KiCad 검사에서 전체 미배선 0건, 규칙 위반 0건이다. [채널별 배선과 검사 결과 PDF](KiCAD/TMR_Monitor_Shield_RevA/exports/TMR_Monitor_Shield_RevA_routing_review.pdf)

**11/27 재개점.** Gazebo GATE-02와 SIM-06 세 채널 재생을 마쳤다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 12/08에 상태 B의 60.2초 연속 수신과 TIM2 중단·복구를 확인했다. [측정 기록](../docs/progress/2026-12-08_progress.md) [7채널 벤치 실측](../docs/verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [현재 인수인계](../docs/handoff/CURRENT_SESSION_CONTEXT.md) [11/24 실측과 재개점](../docs/progress/2026-11-24_progress.md)

**11/20 비실물 대조:** [결과46](../docs/verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md) — 부품/선재 기록과 계산·기존 시험 대조 완료. 현재 남은 설계/기록 수용과 실물 증거를 구분하며 이전 날짜의 다음 작업을 재실행하지 않는다.


**MVP 수용 기록 · 2026-11-20:** [수용 변경안 채택44 §10](../docs/verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)으로 **T005A PASS — 모터 분리·시험한 정상 전원 구성의 공급 차단/PWM 정지/무자동 재출발 기능 범위**. 수치 잔류 전압/에너지·전체 역급전 수용은 OPEN이다. 상위9 PASS·4 PARTIAL, T007 나머지 선행/정량 실측은 BLOCKED. 120fps 촬영 설정 보고를 확보했다. 수시로 바뀌는 모터 연결 상태와 다음 무전원 준비는 현재 인수인계/결정44의 최신 실물 기록을 따른다. 잔여 선행 수용과 정지 측정 준비가 남아 있다. K1 양쪽12AWG 확인으로14AWG 기반 교체/공구 구매 요구는 철회됐다. 새 회로/실물/빌드·플래시/외부 게시 없음. 아래 날짜별 판정은 당시 이력이다.

**이전 우선순위 · 2026-11-19:** [11/19~20 기존 MVP 마무리 계획](../docs/plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md). 확장 PCB는 기존 MVP 범위 밖이다. 당시 MVP 마무리를 우선했다. 현재 계측 설계와 실행 순서는 상단 재개점을 따른다.

**검토 중 · 2026-11-18:** [세부 설계부터 최종 완성까지의 계획 v0.1](../docs/plans/2026-11-18_Detailed_Design_to_Final_Completion_Plan_ko.md). 전원·전압/전류/온도·포트/하네스·CAN·ADC·오차/보호 조건부터 PCB 제작/조립/시험까지 §6~9와§13에 상세화했다. 현재 CAD/BOM/PDF는 그대로이며 부품 선정/제작 승인 전이다.

**직전 마감 · 2026-11-17:** 보호 저항의 목적은 합선 판별이 아닌 전류 제한이다. 지속 단락 정격/설치 조건을 확인하고 TCR는 오차 상한 비교로 검토 깊이를 제한한다. 보유24AWG는 실리콘 피복 연선이라는 사용자 보고를 반영했다. 내부1TB SSD 절반을 Ubuntu 듀얼부팅에 배정할 계획이며11/19 백업·점검→조건 충족 시11/20 전환을 권고한다. PCB와 가상 IMU/LiDAR·odom/TF·Nav2를 병행하고 RL은 기준선 이후 선택적으로 비교한다. 새 설치/구현·실측 완료는 아니다. [새 단계·일자별 계획](../docs/plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md) · [11/17 기록](../docs/progress/2026-11-17_progress.md) · [검증/게시](../assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래 날짜별 설명은 당시 범위다.

**이전 · 2026-11-15 마감:** B Retry01의 평균 효과와5mV 편향 잔류를 확인했고 사용자는 편향이 평균으로 제거되지 않음을 이해했다고 보고했다. C는 사용자 선택으로 실행 생략.03_15 감지선 단락의 R7 유무 비교 회로·CSV·워크북을 확보했다(공급7.266mA 대8.000A). 실제 ADC 잡음/보호/열 검증이나 제작 CAD 반영은 아니다. 다음은 J7/J8 하네스·설치 조건 → 보호 저항 정격 대조이며 새 감지선 사양은 미정이다. 수기 전체 완료는 미보고, NotebookLM 별도. [진행·근거](../docs/progress/2026-11-15_progress.md) · [배터리 ADC 제조사 근거](31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md).

**이전 · 2026-11-14 마감:** 실습 A·B의 사용자 KiCad 원본과 CSV 후처리 결과를 확보했다. B는 VADC 뒤에 가상 잡음을 더해 평균의 효과를 관찰한 학습 모델이며, 실제 RC 잡음 억제·ADC 잡음 예산 검증이 아니다. 사용자가 B의 의미가 불분명하다고 밝혀 목적을 다시 설명했으며 수기·이해 완료는 미보고다. 다음은 B의 목적·결론을 짧게 연결해 확인한 뒤 기존 C(주기성 성분·alias) → 03_15 감지선 단락 실습 → 하네스·보호 정격 검토다. B 반복 실행이나 새 HTML/FFT 실습을 자동 추가하지 않는다.  [마감·재개 근거](../docs/progress/2026-11-14_progress.md).

**이전 · 11/13 우선순위 변경:** [37-4/40-2 통합 실습](KiCAD/Simulation/04_Sampling_and_Averaging/README.md)을먼저진행한다. A-1입력설정안내단계이며단락실습/부품선정은이후다. 제작CAD와기본PDF는미변경.

**이전 · 11/13 사용자 요청:** [감지 케이블 단락 KiCad실습](KiCAD/Simulation/03_Voltage_Divider/03_15_Sense_Cable_Short_Lab_ko.md)을 부품선정 전에 추가했다. 사용자03_15구성/저장 안내 단계이며 실행/관측전이다. 제작용CAD와 기본PDF는 변경하지 않았다.

**이전 · 11/13 감지 분기 검토:** [설계30 조건표·보호 방식 비교](30_Voltage_Sense_Branch_Protection_Comparison_2026-11-13_ko.md)를 작성했다. 출발점 직렬2.2kΩ을 우선 검토값으로 제안하며 정상 전달비/지속 단락 전력을 대조했다. 다음은 감지선·커넥터·설치 조건과 부품 정격 대조다. 실제 CAD/BOM에는 추가 전이며 아래 기본 PDF는 현재 저장 회로도를 반영한다.

## 최신 회로도와 PCB 도면

| 도면 | 기본 열람 경로 | 현재 저장 회로도 범위 |
| --- | --- | --- |
| Monitor Shield | [최신 회로도 PDF](KiCAD/TMR_Monitor_Shield_RevA/exports/TMR_Monitor_Shield_RevA_schematic.pdf) | RevA.3 43부품. 전류·온도·전압 각 2채널과 J9·J10·C9 포함 |
| 기존 MVP 기능 회로 | [최신 회로도 PDF](KiCAD/Tracked_Mobile_Robot_Wiring_RevB/exports/Tracked_Mobile_Robot_Wiring_RevB_schematic.pdf) | 48부품, 11/7 부품 표기·상태 정정 반영 |

11/12 당시 11/7 갱신본을 검토 로그에만 게시하고 기본 `exports` 경로를 갱신하지 않은 누락을 수정했다. 두 PDF를 현재 `.kicad_sch`에서 다시 생성했으며 11/7 게시본과 본문·렌더링이 일치한다. 제목란의 설계 날짜는 11/7을 유지한다. 회로 변경이나 새 설계 승인이 아니다. [내보내기 확인 기록](../assets/logs/pcb_design/2026-11-12_export_sync/README.md).

쉴드의 기본 배치·배선도와 제조 파일은 RevA.3 열람 안내에서 확인한다. 11/12 내보내기 점검과 날짜별 도면은 해당 시점의 자료다. [RevA.3 도면과 검사](KiCAD/TMR_Monitor_Shield_RevA/README.md)

**이전11/13 마감·재개점:** 41-5까지 자료와 기본 exports/reports 최신화를 마감한다. 현재 필기/질문 뒤41-6 보호 경로·검증 기준으로 이어간다. 사용자 수기/이해·실측 완료는 별도다. 아래는 날짜별 당시 이력이다.

**11/12 자료 감사 후속:** 기본 Shield netlist/ERC/DRC·부품 목록/검사기와 MVP netlist/ERC도 최신 저장본으로 갱신했다. [Shield 현재 보고서](KiCAD/TMR_Monitor_Shield_RevA/reports/README.md) · [MVP 현재 보고서](KiCAD/Tracked_Mobile_Robot_Wiring_RevB/reports/README.md) · [전체 누락 점검](../assets/logs/pcb_design/2026-11-12_material_freshness_audit/README.md). 당시 PCB는 22풋프린트/미배선 상태였고 회로도 대조 21건을 당시 기록에 남겼다.

**이전 · 2026-11-12 마감:** 40-2의 블록 평균·G(f)·두 단계 alias와 40-3 온도 창 비교를 정리했다. 온도 A(1초 평균)를 비교 기준으로 유지하며 B(최근0.5초 평균/출력1Hz)는 응답 개선 대안이다. 사용자는 마지막 B안의 진폭비/alias 구분 이해를 보고했다. 자료 작성·사용자 수기·실제 구현/검증은 별도다. **다음은 포트·전원 조건표**이며 새 정현파/PWM/FFT 실습을 추가하지 않는다.

[실적·다음 작업](../docs/progress/2026-11-12_progress.md). 아래 날짜별 재개점은 당시 이력이다.

## 현재 위치 — 11/8 학습 마감

14장·37-2 사용자 관측과37-2 필기 작성을 마쳤다. 다음은 C1 근사/C2 포함 모델과 VADC 노드 전류식 복습이다. 이후37-4/40-2로 수집·필터 표를 구체화하고 포트·전원 조건표로 간다. 실제 Shield/MVP CAD는 아래11/7 마감 상태를 유지했다. [11/8 근거·다음](../docs/progress/2026-11-08_progress.md). 아래 CAD 재개 안내는 이전 이력이다.

## 현재 위치 — 11/6 Shield 연결/ERC 완료·11/7 도면 마감

Shield40부품+PWR_FLAG2개, 전압2채널/공통 연결표 대조와기존설정ERC0/0완료. MVP48부품기능도면은기록된부품명·K2실물대응·상태표를최신화했고연결/ERC0/0을보존했다.

[최신 Shield/MVP PDF·검증](../assets/logs/pcb_design/2026-11-07_cad_closeout/README.md) · [설계29 부품별 대조](29_MVP_Drawing_Identity_Reconciliation_2026-11-07_ko.md) · [제품 검토28](28_Product_Design_Noise_and_Robustness_Review_2026-11-06_ko.md).

**11/7 당시 다음은 수집·필터 표 → 포트·전원 조건표**였다. 기본 분압/TPS/TMUX/STM내장ADC 구조를 유지하고 필요한 회로 변경을 판단한 뒤기구/풋프린트/PCB로진행한다.100Hz/10개는첫DC비교용이며실제구현/모터운용확정값이아니다. ShieldPCB는기존22풋프린트/구리배선없음,정확도/전원보호/제작승인전이다.

[11/7 마감·게시](../docs/progress/2026-11-07_progress.md). 아래 날짜별 다음 작업은 당시 이력이다.

## 전류·온도 시험 설계 기준 — 2026-10-27

Notion: [전류 검증 명세](https://app.notion.com/p/406a7326f87b81649afdd1dfbc89011b) · [온도 검증 명세](https://app.notion.com/p/406a7326f87b816ba990dbd4d476a46d). 두 본문을 재조회했고 기존 학습 시작점에 연결했다.

[전류 검증 명세22](22_Current_Channel_Verification_Spec_2026-10-27_ko.md)와 [온도 검증 명세23](23_Temperature_Channel_Verification_Spec_2026-10-27_ko.md)를 작성했다. 전류 입력계4.4mV/비교 경계1.1mV, 온도 입력계1°C/비교 경계0.25°C를 시험용 기준으로 정하고 보정·독립점·기록·장비 적합성을 구체화했다. 제조사 사양의 성능 보증이나 제작 승인은 아니다. 실제 시험은 NOT_RUN이며 현재 전압 기준 경로·정밀 저항·조립/ADC 수집 구현은 준비 확인 전이다.

다음 설계 작업은 NTC 여기/ADC 기준·무전원 입력 보호의 미결을 비교한 뒤 전압2채널 분압/보호 설계로 이어가는 것이다. 학습3-1부터 반복하지 않는다. [시험표·계산·회차 양식](../assets/logs/pcb_design/2026-10-27_monitoring_verification_spec/README.md).

## 현재 비교 검토 — 2026-10-27

[유사 프로젝트의 측정 회로·시스템 비교](21_External_Project_Monitoring_Architecture_Review_2026-10-27_ko.md): Waveshare UGV01/General Driver·ODrive v3.5·VESC6.5 RevB의 공식 자료를 대조했다. 현재는 **3단계 입력 회로 상세 검토**다. 홀 센서·표면 NTC·전압 분압 방향은 타당하나 요구 채택·전압2/전원/보호 확정·한 채널 실측은 남았다. 아래10/23의 단계별 “다음”은 당시 이력이며 최신 학습/설계 재개점은 [현재 맥락](../docs/handoff/CURRENT_SESSION_CONTEXT.md)을 따른다. 새 부품 선정·CAD 변경·실측 PASS는 아니다.

## 현재 노트북 설계 — 2026-10-23

**2단계 종합 검토본:** [ADC6채널 연결·측정 기준](20_Analog_6Ch_Contract_and_Stage2_Review_2026-10-23_ko.md). PC0/1 전류·PC2/3 온도·PA4/PB0 전압의 포트/핀 순서를 모았다. 전류센서 nonratiometric·NTC VEXC/VDDA 비율·미분압 rail 보호를 구분했다. 구성 검토본 작성 완료이며 승인/실측 PASS는 아니다. 다음3단계 첫 작업은 ADC 기준·NTC 여기·무전원 보호 방식 비교/계산이다.

**CAN 연결 계약 초안:** [GPIO·커넥터 검토](19_CAN_GPIO_and_Connector_Contract_2026-10-23_ko.md). ESP GPIO4 TX/GPIO5 RX와 ESP 가까운 트랜시버 배치를 제안했다. 별도3.3V 전원·논리3선·버스3선,2/3노드 종단 전환을 기록했다. 기존 UART17/18 유지, HG 실물/전원 OFF 보호·커넥터 제품/키는 미확정. 다음은 ADC6채널 포트/기준 계약과2단계 종합 검토다.

**전원 구조 검토안:** [3.3V 공급·조립 검토](18_Expansion_3V3_Supply_Structure_and_Assembly_2026-10-23_ko.md). #2 병렬 분기→단일 LDO→센서/CAN 분배와 TO-220급을 우선 제안한다. 출력 오차 포함 발열 사례0.615W, MCP1825S는 ±2.5%로 초기±1% 탐색 조건에 미달하여 미선정. 무전원 역급전·NTC 기준·#2 전체 여유는 OPEN이다. 다음은 ESP GPIO/커넥터 계약이며 CAD/BOM은 유지한다.

**채택한 목표:** STM 센서/구동 집중 + ESP Wi-Fi–CAN 게이트웨이 + 개발용 CANable. 별도 센서 MCU 추가 없음. 두 MCU용 트랜시버와 각 노드의 전원/핀/배치를 검토한다. 최신 확장 전원은 XL4015 #2 AUX5V 병렬 분기 → 별도3.3V 생성안이다. 추가 부하235mA/연속 설계300mA·LDO 손실약0.51~0.59W 계산안을 검토하며 실제 품번·방열·#2 전체 공급 여유는 미확정이다. [전원 예산 계산](17_Expansion_Power_Budget_2026-10-23_ko.md).

**현재 단계: 2단계 [전체 블록도·인터페이스 초안](16_Expansion_PCB_System_Blocks_and_Interfaces_2026-10-23_ko.md) 검토.** [요구조건1차안](15_Expansion_PCB_Requirements_2026-10-23_ko.md)을 바탕으로 기존/신규 기판·외부 모듈의 역할, 신호/전원 흐름, ADC6개+CAN2개 논리 신호를 대조했다. 다음은 같은2단계의 전원 여유·핀 조건·커넥터 계약이다. 아래 기존 CAD는 참고 초안이며 회로·배치 단계로 건너뛰지 않는다.

[TMR Monitor Shield RevA](KiCAD/TMR_Monitor_Shield_RevA/README.md): NUCLEO 상면 확장 쉴드 검토. **현재 CAD는 전류2·온도2채널 센서 부분만 작성된 초안**이며 부품22개·미배선32개다. 전체 범위 대조에서 CAN과 K1 전단·후단 전압2채널의 누락을 확인했다. IMU는 기존 만능기판 위치·배선을 유지하며 중복 실장하지 않는다. LiDAR는 모델별 전원·데이터 연결 조건부터 정하고 PCB 포함 여부를 결정한다. 요구사항 검토 후 전체 기능의 핀·전원·커넥터 계약과 추가 회로를 검토한다. 부품 외형·소켓 높이·실물 간섭은 미확정이며 기존 MVP의 새 선행 조건이 아니다.

## 최신 보드 전원 관측 — 2026-10-23

XL4015 #1 세팅 후 두 보드 연결 상태5.02V 사용자 보고. 앞선 USB저항 부하에서 XL OUT5.00V·USB4.85~4.87V/0.93A·제공된배치도기준CC LED꺼짐을 확인했다. 정확 CC·최종무부하·각 보드입력/3.3V/순간파형은 미확인이다. 재설정 뒤 운전로그의 지연정지 미재현과 전압의 인과관계는 미확정이다. [관측/한계](../assets/logs/wifi_link/2026-10-23_power_adjusted_drive_run01/comparison_ko.md). 도면/정격 release를 뜻하지 않는다.


이 폴더는 전원·모터 드라이버·엔코더·MCU의 기능 회로를 KiCad로, 만능기판 배치·배선을 VeroRoute로 관리한다.

## 도면별 기준과 확인된 구현 — 2026-10-11

소스 도면과 날짜별 실물 관측을 구분한다. 이번 변경은 후속 기록의 상태 대조이며 새 배선·실측·설계 release가 아니다.
새 작업의 연결·전원 상태는 [현재 인수인계](../docs/handoff/CURRENT_SESSION_CONTEXT.md)를 따른다.

- Revision: `RevB-WIP`
- Status: `PULL-DOWN CHECKPOINT / ERC PASS`
- Tool: KiCad 10.0
- Scope: RevA 기능 연결에 MDD10A DIR/PWM 네 신호의 reset-safe `10 kΩ` pull-down을 반영한 단계
- Not included: PCB layout, 만능기판 실장 좌표, 실제 하네스 길이·AWG·커넥터 footprint, 제조 승인
- [현재 만능기판 도면과 핀표](VeroRoute/README.md)에는 NUCLEO CN7-16에서 IMU 소켓으로 직접 연결한 3V3 선과 JLIDAR 전원·UART 네 가닥이 표시돼 있다. 9/23 기준 엔코더 배선의 좌표·Net·19개 Flying Wire pad와 실물 검사 범위는 [report 28](../docs/verification/28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md)에 있다.
- 구현: K2 bottom-view 해석 수정 뒤 UART/CTRL/ENC/IMU 헤더 배선 완료. 새 엔코더 조정부
  저항·연결 검사와 JENC_1/2 +5.05V는 사용자 보고 PASS다. 이후 실제 엔코더 네 A/B LOW0V/HIGH 약2.86V와 손회전·좌우 정정 검사를 통과했다. [report 30](../docs/verification/30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)을 따른다.
- 전원/E-stop: conditioned PC7 전압 기능과 T004 firmware/PWM PASS. 두 버스바 및
  MDD B+=K1 87/B−=GND 연결 상태의 T005A 관측은 보존했으며 전체 판정은 PARTIAL이다.
  9/30에는 A/M1·B/M2 동력선을 연결해 각각 단독 구동했고 A 전진·DISARM/S0 정지와 A/B10%·3초 관측을 마쳤다.
  [report32](../docs/verification/32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)의 범위 PASS이며 부하·전류/열·rail-off와 정식 기계 정지 수용은 미완료다.
  이후10/2 전원/배선 점검과 사진에서는 모터가 섀시에 장착된 모습이 확인됐다. [10/2 기록](../docs/progress/2026-10-02_progress.md)과 [사진 색인](../assets/photos/wiring/README.md)을 따르며 최종 장착/절연/주행 PASS로 확대하지 않는다.

ERC `0 Errors / 0 Warnings`는 KiCad 연결 규칙 검사를 통과했다는 뜻이다. 전류 용량, 실제 배선, noise, footprint와 제조 적합성을 증명하지 않는다.

## Source And Evidence

10/22 [모터 전류·온도4채널 확장 연결안](14_Motor_Monitoring_Expansion_Interface_2026-10-22_ko.md): 기존 만능기판 유지·별도 신호 기판 방향, STM 접점/커넥터와전류 RC 계산 후보. 실물 공간·보호/전원·패키지 미확정이며 제작/배선 승인 도면이 아니다.

추가 공간 검토: [PA4·PB0 전압 측정 회로 배치와 별도 기판 방안](12_Dual_Rail_ADC_Space_Review_2026-09-30_ko.md).
최신 ENC Conditioning 도면 기준 분석이며, 기존 기판의 재배치나 ADC 회로 실장을 확정한 것은 아니다.
후속 비교: [10×15 cm 만능기판 2층 확장 가능성](13_Two_Deck_Perfboard_Expansion_Feasibility_2026-09-30_ko.md) — 기존 최상층·납땜 부품 유지, 새 하층 Advanced 확장안의 면적·안테나·높이·기계 지지 조건.
같은 문서의 [층간 연결 초안](13_Two_Deck_Perfboard_Expansion_Feasibility_2026-09-30_ko.md#기존-기판과-확장-기판의-연결-초안)은 ADC/CAN 하네스·접점·전원·분리 방법을 정리한다. 핀 순서와 실장 위치는 미확정이다.

| File | Purpose |
| --- | --- |
| [RevB-WIP checkpoint README](KiCAD/Tracked_Mobile_Robot_Wiring_RevB/README.md) | Current scope, evidence hashes and remaining safety gates |
| [RevB-WIP schematic](KiCAD/Tracked_Mobile_Robot_Wiring_RevB/Tracked_Mobile_Robot_Wiring_RevB.kicad_sch) | Current pull-down-integrated functional wiring source |
| [RevB-WIP ERC report](KiCAD/Tracked_Mobile_Robot_Wiring_RevB/reports/2026-08-12_Tracked_Mobile_Robot_Wiring_RevB_pulldown_checkpoint_erc.rpt) | 0 errors, 0 warnings; ignored checks are listed in the report |
| [RevB-WIP review PDF](KiCAD/Tracked_Mobile_Robot_Wiring_RevB/exports/2026-08-12_Tracked_Mobile_Robot_Wiring_RevB_pulldown_checkpoint.pdf) | Title/status/pull-down human-review export |
| [RevA schematic](KiCAD/Tracked_Mobile_Robot_Wiring_RevA/Tracked_Mobile_Robot_Wiring_RevA.kicad_sch) | Historical pre-pull-down functional baseline |
| [RevA ERC report](KiCAD/Tracked_Mobile_Robot_Wiring_RevA/reports/2026-07-28_Tracked_Mobile_Robot_Wiring_RevA_erc.rpt) | Historical RevA 0/0 evidence |
| [Perfboard low-current allocation plan](01_Perfboard_Low_Current_Allocation_Plan_ko.md) | R9~R12, K2/opto/control 영역과 high-current exclusion의 planning baseline; 현재 구현은 9/23 progress와 report 28 참조 |
| [RevB schematic position baseline](02_RevB_Schematic_Position_Baseline_2026-08-13_ko.md) | 2026-08-13 saved source의 48개 부품 심볼, 19개 전원 심볼, 주요 주석 좌표 기준선 |
| [RevB schematic readability reallocation plan](03_RevB_Schematic_Readability_Reallocation_Plan_ko.md) | A4 인쇄 검토 기반 유지/이동 판정, 목표 mil 좌표, 이동 순서와 netlist/ERC PASS 기준 |
| [RevB functional-layout learning/rework plan](04_RevB_Schematic_Functional_Layout_Learning_and_Rework_Plan_ko.md) | 현재 전기적 기준본 동결, 학습 후 기능 흐름 중심 재배치 범위와 재개/PASS 기준 |
| [Perfboard photo/dimension input checklist](05_Perfboard_Photo_Dimension_and_Dry_Placement_Input_Checklist_ko.md) | 실제 앞·뒷면, occupied-hole, 보유 부품 치수와 1:1 dry-placement 입력 조건 |
| [Perfboard occupancy and pull-down dry placement](06_Perfboard_Photo_Derived_Occupancy_and_Pulldown_Dry_Placement_ko.md) | `55 x 37홀` 실사 joint + Onshape 외곽 교차검토, 보수적 removal/antenna 경계와 R9~R12 무전원 배치 후보 |
| [Perfboard digital-layout workflow decision](07_Perfboard_Digital_Layout_Workflow_Decision_ko.md) | 실물 dry placement 전 1:1 component/solder-side layout와 KiCad-net-to-hole review Gate; OrcadPCB2 파일럿 PASS, local routing WIP |
| [Perfboard STM32-MDD10A routing plan](08_Perfboard_STM32_to_MDD10A_Routing_Plan_ko.md) | VeroRoute의 J5/R9~R12 local routing 상태, Wire/부품 핀 분리 규칙과 STM32 5-Net 전체 홀 좌표 경로 |
| [KiCad-VeroRoute 5-Net independent review](09_Perfboard_KiCad_to_VeroRoute_Independent_Review_2026-08-15_ko.md) | fresh KiCad 10.0.5 XML, ST UM1724 connector pin과 VeroRoute hole-coordinate 독립 대조; design cross-check PASS |
| [VeroRoute RevC checkpoint and as-built corrections](VeroRoute/README.md) | Frozen FINAL과 현재 WIP/PDF 식별값, U1/K2 component-side mapping, JESTOP as-built boundary와 evidence limits |
| [XL4015 #1 dual-board power distribution plan](11_XL4015_1_Dual_Board_Power_Distribution_Plan_2026-09-08_ko.md) | XL4015 OUT에서 직접 분기되는 NUCLEO/ESP32 개별 2P와 26 AWG 배선, dual-USB 전환 시 두 2P 제거 절차와 검증 Gate |
| [2026-09-08 progress](../docs/progress/2026-09-08_progress.md) | K2/S0 wire-open, XL4015 #1/#2 전원 경로와 conditioned sense voltage-function 결과 |
| [2026-09-08 report 25](../docs/verification/25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md) | Dual-board logic power와 actual S0-B/VO617A/PC7 LOW-HIGH/open operator-reported evidence boundary |
| [2026-09-01 progress](../docs/progress/2026-09-01_progress.md) | Historical R14/U1/K2/D2/JESTOP partial solder report와 three-path digital design-map checkpoint |
| [2026-09-05 progress](../docs/progress/2026-09-05_progress.md) | Historical 9/5 result: RevC/6P/K1 assembly, K2 polarity correction과 bounded control-only subset |
| [Remaining bench gates](../docs/plans/2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md) | 9/5 당시 검증 순서 이력; 후속 결과는 reports 25~28과 현재 작업 현황을 따름 |
| [K1/F1/main-path coordination](10_K1_F1_Main_Path_Coordination_2026-08-18_ko.md) | WHEELTEC rated/stall 회신 기반 envelope, TE K1 assembled control-only subset, 10 A ATOF/AWG 후보와 remaining load/thermal release gate |
| [2026-07-28 progress](../docs/progress/2026-07-28_progress.md) | Work log, decisions, blockers and next actions |
| [Physical E-stop RevB circuit architecture](../01_System_Architecture/25_Physical_EStop_RevB_Circuit_Architecture_ko.md) | MVP K1/S0/S2, S0-B, connector/test-point baseline; dual rail-sense is post-MVP |
| [Physical E-stop component/rating selection](../01_System_Architecture/26_Physical_EStop_Component_and_Rating_Selection_ko.md) | S0/S2/K2/opto candidates, minimum-load correction and K1/F1/main-path coordination gate |

현재 구현·증거 바로가기:

- [현재 작업 현황](../docs/handoff/CURRENT_SESSION_CONTEXT.md)
- [T004 감지·펌웨어·PWM 시험](../docs/verification/26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)
- [T005A 전력단 연결·전압·복구](../docs/verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md)
- [엔코더 영구 조정부 검사](../docs/verification/28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md)
- [단일 모터 DISARM/S0·3초 구동](../docs/verification/32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)
- [10/2 전원·배선 점검](../docs/progress/2026-10-02_progress.md) / [원본 배선 사진](../assets/photos/wiring/README.md)

## Captured Interfaces

| Area | Captured design | Status |
| --- | --- | --- |
| Main power | S1 OUT → + 버스바 → XL4015 #1/#2 IN+, K1 30, F2/6P Pin1; K1 87 → MDD B+; MDD B− → GND 버스바 | 현재 연결과 전압 관측은 report 30. Littelfuse F1 10A/F2 1A 사용자 확인; 정확한 시리즈/보호 협조와 부하 검증의 이력은 report 27 |
| Physical E-stop | MVP: `VBAT_PROTECTED -> K1 -> MOTOR_VBAT_SAFE -> MDD10A`; `F2 -> S0-A NC -> [S2 NO OR K2-HOLD-NO] -> K2`, K2 second pole -> K1 coil; 5 V S0-B/opto PC7 sense; post-MVP: PA4/PB0 rail sense | 기존 조립·무전원·control-only 결과에 report 25의 conditioned PC7 전압 기능과 report 26의 firmware/PWM PASS가 추가됨. MDD 전력단 연결 후 report 27의 T005A 전체는 PARTIAL; rail-off 수용 기준·release·실모터 미완료 |
| MDD10A logic | `PC8/DIR1`, `PB6/TIM4_CH1/PWM1`, `PC9/DIR2`, `PB7/TIM4_CH2/PWM2`, 각 signal-to-GND `10 kΩ`, common GND | Permanent perfboard continuity, power-up/NRST all-LOW, active 19 kHz six-step와 hook-0 safe restore PASS |
| Encoder TIM3 | Motor A/vehicle left/JENC_1; A to `PB4/TIM3_CH1`, B to `PB5/TIM3_CH2` | report 29: 커넥터 교환 후 독립 손회전·전진 부호·정지0 사용자 보고 PASS |
| Encoder TIM5 | Motor B/vehicle right/JENC_2; A to `PA0/TIM5_CH1`, B to `PA1/TIM5_CH2` | report 29: 커넥터 교환 후 독립 손회전·전진 부호·정지0 사용자 보고 PASS |
| Encoder conditioning | Per A/B channel: `1 kΩ series + MCU-side 15 kΩ pull-down` | 9/23 납땜·저항/연결 검사 PASS. 이후 실제 네 입력 LOW0V/HIGH 약2.86V·손회전 PASS; 전동 구동 중 잡음은 미검증 |
| Encoder/AUX supply | XL4015 #2 → `AUX_5V`: JENC_1/2 Pin4(모터 측 6P의 encoder 전원 Pin5) 및 R13/S0-B 입력; common GND | 기존 J3 5.08 V와 conditioned sense 0.06/3.27 V 기능 PASS; 9/23 엔코더 분리 상태 JENC_1/2 각각 +5.05 V PASS |
| STM32–ESP32 UART | STM32 PA9 TX to ESP32 GPIO18 RX, ESP32 GPIO17 TX to STM32 PA10 RX, common GND, 115200 8-N-1 | Board-only 및 영구 배선을 통한 T004/T005A UART 캡처·9/23 monitor 보존; 전체 통합 범위는 각 보고서 참조 |
| XL4015 #1 output | Standalone STM32/ESP32 logic 5 V: NUCLEO `E5V/GND` plus ESP32 `5V/GND` through two separate 2P branches | 2026-09-08 new 26 AWG path individual/combined voltage-function PASS; all USB removed; current/drop/temperature evidence open |

`FUNCTIONAL` connector blocks group related signals for readability. They do not assert that the corresponding MCU or driver pins form one physically contiguous header.

## Open Items Before Physical/Electrical Release

- F1 10 A/F2 1 A 선정값의 실물 식별과 최종 보호 협조; F1 ordered 287/actual 257 대조
- XL4015 #1/#2 connector/wire current, voltage-drop and temperature release evidence; retain the fixed no-USB buck-only policy
- MDD10A A=left/M1·B=right/M2와 전진 부호는 reports29/31/32에서 확인. 최종 하네스/기구 통합 후 조건이 바뀐 경우의 대조·양쪽 동시 구동/주행은 미완료
- BNO085 소켓은 빈 상태와 모듈 장착 상태 모두 3.31 V였다. I²C1으로 자이로를 수신했다. 기동 알림을 기다린 뒤 설정한 [허브 재연결 두 회차](../docs/progress/2026-12-13_progress.md)에서 첫 자이로를 확인했다. RST·INT 개별 파형은 미측정이다.
- 버스바·실제 선재/단자 접속부의 전류·전압강하·온도 적합성; 현재 연결·AWG는 report 27에 기록
- Powered-motor encoder noise and input-filter validation
- Conditioned PC7 LOW/HIGH/wire-open 기능은 report 25에서 PASS; LED-loop current, 계측 metadata와 정식 evidence package 보완
- K1/K2 pickup/drop-out and rail-decay timing, K1 load/thermal/voltage-drop, F1/F2 coordination,
  T005A rail-off 수용 기준·nominal no-auto-motion 전체 판정; rail-sense divider/protection·discrepancy는 post-MVP
- [12/13 VRT와 양면 PDF](VeroRoute/exports/README.md)의 JDBG_IMU 핀 수 차이 해소와 기판 전체 실물 대조
- K1 main terminal의 as-built 14 AWG와 `280756-4` documented AWG 12~10 범위 사이 released-harness
  coordination; actual high-current loop length와 connector/holder 정격 확인

## Revision Rule

- `RevA DRAFT`는 pull-down 반영 전 역사 baseline이다.
- `RevB-WIP` pull-down checkpoint도 manufacturing release가 아니다.
- RevC frozen VeroRoute FINAL은 historical checkpoint다. 최신 WIP/PDF의 저장본·Net 검토와
  사용자 실물 검사 결과는 report 28에 구분한다. 이 범위를 전체 전기적 release로 확대하지 않는다.
- Bench-proven and TBD items must stay visibly separated.
- A decision that affects power, safety or pin mapping must first be verified and then reflected in the schematic, progress log and project memory.
- Dated ERC reports and review exports are tracked; KiCad lock, local history and per-user session files are ignored.
