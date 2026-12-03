# 진행 기록

**12/03 RevA.3 발주 준비 완료 · 주문 전.** 시간대별 장바구니와 업체 뷰어의 147개 홀 대조를 기록했다. [12/03 마감과 발주 순서](2026-12-03_progress.md) · [예비분 포함 최종 구매표](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_DeviceMart_Cart_2026-12-03.xlsx)

**12/02** · RevA.3 발주 준비 마감. 쉴드 43자리와 차체 부자재 10종의 구매 수량을 대조하고 기본 PDF와 일정표를 갱신했다. U2 1개·감지 하네스 2개 납기, 집에서 확인할 품목, 실제 제작업체 미리보기가 남았다. [12/02 마감과 재개점](2026-12-02_progress.md) · [발주 수량표](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_Order_BOM_2026-12-01.xlsx)

[12/01 K1·CAN 실측, CAD와 제조 파일](2026-12-01_progress.md) · [11/28 모니터 쉴드 필터 재배치 · GND 면·양면 배선 검증](2026-11-28_progress.md) · [11/27 집 벤치와 기상 후 작업](2026-11-27_progress.md) · [11/25 진행·재개점](2026-11-25_progress.md) · [11/24 G1·GATE-02](2026-11-24_progress.md)

**11/27 · 실물 계측과 시뮬레이션.** TMR이 Gazebo에서 벽 뒤 목표 P05에 도착했다. Nav2는 4.30 cm, A* 경로·AMCL 위치 보정·PPO 속도 제어는 두 번 실행해 8.49 cm와 8.10 cm 오차였다. 세 회차 모두 장애물 접촉 0회와 2초 이상 정지를 확인했다. 기본 주행은 Nav2다. 노트북에서는 ELEC-01 보호 회로를 검토한다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 집에서는 상태 B의 60초 연속 수신과 TIM2 중단·재시작을 확인한다. [7채널 벤치 실측](../verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [결과·실패 회차·재현 명령](../verification/48_Simulation_Gate02_2026-11-24_ko.md)

**11/22 Ubuntu 시뮬레이션.** TMR 가상 LiDAR의 `/scan` 프레임·시각·정면 1m 거리·RViz 표시를 확인했다. NAV-01 임시 방에서 고정 지도와 AMCL을 연결했고 전진 후 위치 갱신·정지·스캔 정렬을 확인했다. 다음은 TMR의 첫 Nav2 목표 이동이다. [실습 기록](2026-11-22_progress.md)

**11/21 Ubuntu 시뮬레이션 마감.** TMR의 정지 자세, 전진·후진·좌우 회전 및 0 명령 정지를 확인했다. 사용자가 각속도를 직접 수정한 회차의 명령·오도메트리·월드 결과, 최종 TF와 임시 센서 위치를 보존했다. 다음은 SIM-04 가상 LiDAR와 `/scan`이다. [실습 및 마감 기록](2026-11-21_progress.md)

**11/20 TMR 시뮬레이션:** TurtleBot3의 Nav2 목표 이동을 확인하고 TMR 토픽·TF 규약과 첫 Xacro 모델을 작성했다. 빌드·TF·RViz 렌더링 확인 뒤 모델 배치를 함께 검토한다. 초기 ADC 실측은 NUCLEO·저전압 시험 입력·임시 배선으로 별도 진행한다. [현재 재개점](../handoff/CURRENT_SESSION_CONTEXT.md) · [11/20 기록](2026-11-20_progress.md#tmr-첫-차체-모델-sim-02)

**11/20 비실물 대조:** [결과46](../verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md) — 부품/선재 기록과 계산·기존 시험 대조 완료. 현재 남은 설계/기록 수용과 실물 증거를 구분하며 이전 날짜의 다음 작업을 재실행하지 않는다.


**MVP 수용 기록 · 2026-11-20:** [수용 변경안 채택44 §10](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)으로 **T005A PASS — 모터 분리·시험한 정상 전원 구성의 공급 차단/PWM 정지/무자동 재출발 기능 범위**. 수치 잔류 전압/에너지·전체 역급전 수용은 OPEN이다. 상위9 PASS·4 PARTIAL, T007 나머지 선행/정량 실측은 BLOCKED. 120fps 촬영 설정 보고를 확보했다. 수시로 바뀌는 모터 연결 상태와 다음 무전원 준비는 현재 인수인계/결정44의 최신 실물 기록을 따른다. 잔여 선행 수용과 정지 측정 준비가 남아 있다. K1 양쪽12AWG 확인으로14AWG 기반 교체/공구 구매 요구는 철회됐다. 새 회로/실물/빌드·플래시/외부 게시 없음. 아래 날짜별 판정은 당시 이력이다.

**이전 수용 검토 — 2026-11-19:** UT210E·9.95kΩ 부하 진단과 전원 분리·저항 제거를 완료했다. 이어 T005A의 여섯 정상 동작 근거를 대조하고 [수용 범위 변경안44 §9](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)를 작성했다. 정상 기능의 한정 PASS와 수치 rail-off/잔류 에너지 OPEN을 분리하는 제안으로 **아직 미채택**이다. 다음은 사용자 검토. T005A PARTIAL/T007 BLOCKED·상위9 PASS·4 PARTIAL 유지. 모터 전력4선은 분리 상태이며 새 구동 지시가 아니다. [진행 기록](2026-11-19_progress.md). 아래는 앞선 구성 정정과 이전 이력이다.

**이전 구성 정정 — 2026-11-19:** **+버스바→K1 30번은12AWG, K1 87번→MDD10A B+도 중간 접속 없는12AWG**로 사용자 확인됐다. 새 배선 변경이 아니다.280756-4 지정 도체 범위12–10AWG에 포함되므로14AWG 불일치 지적과 이에 따른 선재/단자/압착기 추가 구매·교체 요구를 철회한다. 기존 손당김 미분리 보고는 보존하고 반복하지 않는다. [최종 정정 §9.9](../plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md). 상위9 PASS·4 PARTIAL, T005A PARTIAL/T007 BLOCKED 유지. 다음은 기존 전원 차단·실제 정지 수용 검토다.

**검토 중 · 2026-11-18:** [11/18 계획 작성 기록](2026-11-18_progress.md). 최종 완성까지의 계획 검토본을 작성했다. 실제 회로/코드/시험은 변경하지 않았으며 다음은 사용자 검토다.

**직전 마감 · 2026-11-17:** 보호 저항의 목적은 합선 판별이 아닌 전류 제한이다. 지속 단락 정격/설치 조건을 확인하고 TCR는 오차 상한 비교로 검토 깊이를 제한한다. 보유24AWG는 실리콘 피복 연선이라는 사용자 보고를 반영했다. 내부1TB SSD 절반을 Ubuntu 듀얼부팅에 배정할 계획이며11/19 백업·점검→조건 충족 시11/20 전환을 권고한다. PCB와 가상 IMU/LiDAR·odom/TF·Nav2를 병행하고 RL은 기준선 이후 선택적으로 비교한다. 새 설치/구현·실측 완료는 아니다. [새 단계·일자별 계획](../plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md) · [11/17 기록](2026-11-17_progress.md) · [검증/게시](../../assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래 날짜별 설명은 당시 범위다.

**이전 · 2026-11-15 마감:** B Retry01의 평균 효과와5mV 편향 잔류를 확인했고 사용자는 편향이 평균으로 제거되지 않음을 이해했다고 보고했다. C는 사용자 선택으로 실행 생략.03_15 감지선 단락의 R7 유무 비교 회로·CSV·워크북을 확보했다(공급7.266mA 대8.000A). 실제 ADC 잡음/보호/열 검증이나 제작 CAD 반영은 아니다. 다음은 J7/J8 하네스·설치 조건 → 보호 저항 정격 대조이며 새 감지선 사양은 미정이다. 수기 전체 완료는 미보고, NotebookLM 별도. [진행·근거](2026-11-15_progress.md) · [배터리 ADC 제조사 근거](../../09_Electrical_Design/31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md).

**이전 · 2026-11-14 마감:** 실습 A·B의 사용자 KiCad 원본과 CSV 후처리 결과를 확보했다. B는 VADC 뒤에 가상 잡음을 더해 평균의 효과를 관찰한 학습 모델이며, 실제 RC 잡음 억제·ADC 잡음 예산 검증이 아니다. 사용자가 B의 의미가 불분명하다고 밝혀 목적을 다시 설명했으며 수기·이해 완료는 미보고다. 다음은 B의 목적·결론을 짧게 연결해 확인한 뒤 기존 C(주기성 성분·alias) → 03_15 감지선 단락 실습 → 하네스·보호 정격 검토다. B 반복 실행이나 새 HTML/FFT 실습을 자동 추가하지 않는다.  [마감·재개 근거](2026-11-14_progress.md).

**이전 · 2026-11-14:** [실습 B 사용자 CSV와 평균 결과](2026-11-14_progress.md). B 회로/워크북/10초 CSV를 확인하고2kHz/200개 평균을 계산했다. 표준편차2.995477mV→0.221188mV, 고정 오차5mV 유지. 현재 B 결과 해석/필기 단계이며 사용자 이해 완료는 미보고다. C/단락 실습은 이후다. B HTML은 별도 가상 표본 보조 자료다. 아래 현재/다음 문구는 각 작성 당시 이력이다.

**이전 · 2026-11-13 순서 변경:** 사용자 요청으로 미뤄진37-4/40-2통합실습을먼저진행한다. 첫A-1은04_01 입력파형설정이며저장/실행/관측전. 단락실습은이후다. [오늘기록](2026-11-13_progress.md).

**이전 · 2026-11-13:** 사용자가 고장 위치와 변화 이해를 위해 KiCad실습 추가를 요청했다. [단락 실습 안내·진행](2026-11-13_progress.md)을 작성했으며 다음은 사용자03_15구성/저장본 확인이다. 아직실행/관측전이며 부품정격검토는실습뒤로이동한다.

**이전 · 2026-11-13 설계 적용:** [감지 분기 조건표·보호 방식 비교](2026-11-13_progress.md). 출발점 직렬2.2kΩ을 우선 검토값으로 제안했다. 다음은 하네스/설치 조건과 저항 후보 정격 대조다. 정상 환산비 변화와 지속 단락 전력을 계산했으며 회로 반영/실측 전이다.

**이전 · 2026-11-13 후속:** [41-6/41-7 번호 정돈과41-8 검증 기준](2026-11-13_progress.md). 출발점 보호/보드 입력 보호를 독립 절로 나누고 정상 측정·고장 보호·데이터 유효성의 기준과 우선순위를 작성했다. 다음은 J7/J8 감지 분기 조건표와 출발점 보호 방식 비교다. 수기·이해/실측 완료는 별도이며 아래는 작성 당시 이력이다.

**이전 · 2026-11-13 후속:** [41-6 보드 입구·ADC 앞 보호/측정 영향](2026-11-13_progress.md). 가상24V 저항망 모델, 공급 감시와 외부 과전압의 차이, 클램프 귀환/역급전, 추가 누설1µA의 입력 환산 약30.1mV를 정리했다. 다음은 같은41-6의 고장별 검증 기준표·보완 우선순위다. 자료 작성·수기/이해·실측과 전체 절 완료는 별도다.

**이전 · 2026-11-13 마감 후 재개:** [41-6 감지선 출발점 보호 자료 작성](2026-11-13_progress.md). 저항 앞 단락의 경로, 정상/고장 전류 구분, 분기 보호 요구를 정리했다. 다음은 같은41-6의 보드 입구·ADC 앞 보호와 측정 영향이다. 수기·이해/실측과41-6 전체 완료는 별도이며 아래 마감 이후의 로컬 후속이다.

**이전 · 2026-11-13 마감:** 41-1~41-5 포트·정상조건·전원 전이·고장/오접속 설명 자료와 기본 도면·보고서/자료 최신화 누락 수정을 마감한다. 사용자 수기/이해 완료는 미보고이며 ADC 구현·실측/보호 PASS와 구분한다. 다음은41-6 보호 경로·검증 기준이다. [마감 기록](2026-11-13_progress.md). 아래는 당시 이력이며 실제 게시 상태는 마감 영수증을 따른다.

**이전 · 2026-11-12 마감:** 40-2의 블록 평균·G(f)·두 단계 alias와 40-3 온도 창 비교를 정리했다. 온도 A(1초 평균)를 비교 기준으로 유지하며 B(최근0.5초 평균/출력1Hz)는 응답 개선 대안이다. 사용자는 마지막 B안의 진폭비/alias 구분 이해를 보고했다. 자료 작성·사용자 수기·실제 구현/검증은 별도다. **다음은 포트·전원 조건표**이며 새 정현파/PWM/FFT 실습을 추가하지 않는다.

[11/12 실적·마감](2026-11-12_progress.md) · [게시 영수증](../../assets/logs/pcb_design/2026-11-12_sampling_filter_closeout/README.md). 아래의 현재/다음/로컬 미게시 문구는 각 작성 당시 이력이다.

**이전 · 2026-11-12:** [alias 검토 목적과 보드 처리 구분](2026-11-12_progress.md). 현재 계획은 ADC 수집·평균·환산이며 FFT 기반 잡음 식별/자동 필터 조정 기능을 추가하지 않았다.40-3 비교 기준과 다음 포트·전원 조건표 순서는 유지한다.

**이전 · 2026-11-11:** 사용자40-2 부분 이해 보고 후 [40-3 온도 평균 창 비교](2026-11-11_progress.md)를 진행했다.1초 평균은 명목 최대응답 약1.975초, 최근0.5초 평균은 약1.487초이나 간섭 감쇠가 약해진다. 온도1초 평균을 비교 기준으로 유지하며 다음은 포트·전원 조건표다. 아래는 이전 질문별 진행 이력이다.

**이전 질문 · 2026-11-11:** [40-2 진폭비 G(f) 개념 보충](2026-11-11_progress.md). 시간 관계 복습에 이어 중심 전압과 변동 진폭, 평균의 상쇄, 사인 비와 수치 대입을 설명했다. 사용자 이해 완료 보고와 자료 작성은 구분한다.

**이전 우선 · 2026-11-11:** 사용자가40-2 블록 평균·응답 시간부터 이해하지 못했다고 보고하여 [수기용 시간 관계 복습](2026-11-11_progress.md)을 작성했다.40-3 온도 평균 창 비교보다40-2 이해 보완을 먼저 진행한다. 아래40-3 자료 작성과 사용자 이해 상태를 구분한다.

**이전 · 2026-11-11:** [40-3 수집·필터 조건표](2026-11-11_progress.md)를 작성했다. 전류·전압 2kHz/200개를 비교 기준으로 유지하며, 온도 1초 평균의 응답 여유를 확인했다. 다음은 같은 40-3의 온도 평균 창 비교 → 포트·전원 조건표다. 아래 11/8 문구는 당시 진행/게시 이력이다.

**11/8 후속 — 40-2 자료 작성 완료:** 평균의 주파수 응답과 두 단계alias를 계산했다. 다음은40-3 수집·필터 조건표이며2kHz/200개는 비교 후보로 유지한다. [진행 근거](2026-11-08_progress.md). 사용자40-2 수기/이해 완료는 미보고이며 로컬 후속이다.

**11/8 마감 후 학습:** 사용자37-2수기·두시정수원리이해보고를반영하고40-2블록평균/응답시간을작성했다. 다음은주파수응답/PWM alias비교다. [후속기록](2026-11-08_progress.md#후속--37-2-수기원리-이해-보고와40-2-시간-비교). 로컬후속이며아래게시마감과구분한다.

**이전 마감 · 2026-11-08:** [14장·37-2 실습과 위임받은 Notion 필기 마감](2026-11-08_progress.md). 사용자 관측/계산/필기 작성/이해 상태를 구분했다. 다음은 C2 제외 근사와 포함 모델 차이 → VADC 노드 전류식부터 복습이다. 40-2로 바로 넘어가지 않는다. 게시 결과는11/8 영수증을 따른다.

아래11/7 문구는 중간 진행과 이전 CAD 마감 이력이다.

**11/7 후속 — 14장 정량 보완 완료:** [1τ/99% 방전 커서·PNG/CSV/워크북 확인](../../assets/logs/pcb_design/2026-11-07_discharge_check/README.md).872.468678mV/23.8408803mV 관측과CSV 출력 정밀도 한계를 기록했다. 다음은37-2 정상 ON 입력 정착의 사용자 회로 준비다. 새 실습 실행/외부 게시 전이다.

**11/7 후속 — 40장 이전 실습 점검:** [장별 근거와 다음 실습 권고](../../assets/logs/pcb_design/2026-11-07_pre40_practice_audit/README.md).14장 방전 커서 전압의 정량 보완과37-2 정상 ON 입력 정착 실습을 우선 권고한다.36·38 계산 실습은 선택,37-4는40-2와 통합하며 새 실습 실행은 아직 없다.

**11/7 마감 후 학습 재개:** [40-1 측정 목적·7개 신호 수집 시간 예산](2026-11-07_progress.md#마감-뒤-새-작업--수집필터-설계-시작). 14MHz·480cycles에서7변환246µs, 채널당2kHz를 모터 운용 우선 비교안으로 제안했다. 다음은40-2 평균·응답·PWM alias 계산이다. 기존100Hz DC 시험 유지, 설정 구현/실측 전이며 이번은 로컬 후속이다.

**이전 마감 · 2026-11-07:** [11/6 Shield 연결/ERC0/0·MVP 도면 최신화·다섯 항목 마감](2026-11-07_progress.md). 다음은 수집·필터 표와 포트·전원 조건표다. 실제 게시 결과는 마감 기록의 영수증을 따른다. 기존19개 무관한 변경과 MVP/실물 검증 경계를 유지한다.

아래는 각 시점의 이전 이력이다.

**11/5 마감 후 학습 재개:** [39-3 최종 판단표와 KiCad 회로도 인계](2026-11-05_progress.md)까지 설명 자료를 작성했다. 목표/현재 회로 유지와39-2 기준으로 전압2채널 초안을 구체화하는 판단,오차 합산/판정/연결/ERC/후속 검증을 정리했다. 다음은 기존 TMR_Monitor_Shield_RevA 초안과2채널 계약 대조·반영 범위/연결표다. 자료39-3과 필기 완료 보고36-19를 구분하며 실제 잡음·계수·잔차는 후속 실측 항목이다. 이번도 로컬 후속으로 아래 마감 게시 범위와 구분한다. NotebookLM은 별도 작업이다.

아래 요약은 각 작업 당시 이력이다.

**11/5 마감:** 공중 전류/온도 관측4건과 정정·전원 분리 완료 기록. 장시간 열적 수용은 미완료, 기존 MVP 판정 유지. 학습 자료37-3까지/다음37-4. 후속 요청으로 NotebookLM 전체14단원 제작 안내와 한 노트북용39소스 묶음 준비; 업로드/영상 생성은 미실행. [실적·게시 기록](2026-11-05_progress.md).

**학습 실적 · 2026-11-05:** [37-3 ADC 취득·채널 전환](2026-11-05_progress.md). 내부 RADC/CADC·외부 입력 모델·VREFINT 최소 취득 시간과 현재 클록을 대조했다.14MHz·480cycles는 향후 검증 후보이며 구현/실측 PASS가 아니다. 다음37-4 잡음/처리이며 이번 마감의 실제 게시 범위는 11/5 진행 기록과 게시 영수증을 따른다.

**이전 마감 · 2026-11-04:** [11/3 필기30~35·문서/폴더 점검](2026-11-04_progress.md). 전원/연결/상태/후보 판단 자료를 마감하고 현재 안내/계획/메모리를36절 전체 전압 오차 예산으로 맞췄다. 실물/정확도/제작 승인은 계속 미완료. Git·Notion·Calendar의 실제 완료 범위는 게시 영수증을 따른다.

아래는 날짜별 당시 진행 이력이다.

**진행 중 · 2026-11-03:** [전압 보호회로 필기30~35](2026-11-03_progress.md). 전원/핀/상태 초안과 후보 판단을 작성했다. TPS3840PL30–TMUX1511은 후속 계산 후보로 유지, 최종 부품/제작 승인은 보류했다. CT-open tD는MAX50µs로 정정했다. 다음36절 보호 부하 포함 전체 전압 오차 예산이며, 실제 전원 과도·잔류/ADC 유효화·정확도 검증은 남는다. 실물/제작 검증과 외부 게시 완료를 뜻하지 않는다.

**이전 마감 · 2026-10-31:** [전압 ADC 부품 조건·제어 초안](2026-10-31_progress.md). 사용자 TRAN에서 고정30µs 검출 지연과 가정한 빠른 하강을 확인했고, 보호 부하 포함 ±0.1% OP 최대/최소 VADC2.37547/2.36724V를 확인했다. TMUX1511·STM32·TPS3840의 조건별 규격, 기준 계기/온도 오차, VIT−/VIT+·하강/복귀 지연을 학습했다. Nucleo의 실제 VDDA/VDD 전원 경로와 취출 지점을 확인하고, TPS3840PL30–TMUX1511 연결 초안의 MR/CT/SEL/디커플링·시작/하강/복귀 조건을 정리한다. 이후 후보 채택/남은 실측 조건 → 전체 ±0.10V 오차 예산 → 준비된 제작 회로도/ERC로 이어간다. 전체 설계/보호 검증은 진행 중이며 아래 다음 작업은 당시 이력이다.

**이전 마감 · 2026-10-30:** [전압 ADC 공차·보정·차단·방전](2026-10-30_progress.md). 전압 분압의 공차·보정·가정한1µA 누설과 일반 스위치 ON/OFF·VDDA 연동·C2 방전을 사용자 GUI에서 확인했다. ON/OFF VADC는2.37135V/123.143µV, 마지막 TRAN은701행과 지수형 하강을 관찰했다. 03_09 저장 모델에서 실제 ADC 쪽 정전용량과 감지/차단 지연의 근거·적용 조건부터 정리한다. 이후 보호 구조에 맞는 환산비와 ±0.10V 오차 예산으로 복귀한다. 100pF는가정이며실물보호미검증. 아래각회차의다음작업은당시이력이다.

**이전 · [10/29 시뮬레이션 학습 마감](2026-10-29_progress.md):** 10/28전류RC·NTC25/50·전압분압OP/AC사용자실습과PNG/CSV저장완료. 상세학습노트20·설계판단24·기존현재상태를맞췄다. 다음전압±0.10V오차예산·보호조건,실물/제작승인아님. 아래이전재개점은당시이력이다.

- **[10/28 마감 후 RC 시뮬레이션](2026-10-28_progress.md#마감-후-새-작업--전류-rc-시뮬레이션과-순서-조정):** 사용자 제안으로 전류 RC→NTC 모델 비교를 기존 전원/보호 계획 앞에 추가. KiCad 전류12k/100nF 모델의 ngspice AC/계단 해석·계산 대조 완료, fc132.63Hz·99% 도달5.53ms. 다음 NTC 모델 후 기존 전원/보호→전압2채널로 복귀. 로컬 저장, 부품 확정/실물 검증 아님.

- **[10/28 설계 문서 마감](2026-10-28_progress.md):** 10/27 비교 평가·AI 후속안·정확도 범위·전류/온도 명세를 마감하고 센서 단독 검증 방법/미결을 보충했다. 다음은 전원/보호와 전압2채널, 실물 NOT_RUN. Git·기존 Calendar·Notion의 실제 게시 근거는 해당 기록을 따른다. 아래 각 회차의 다음 작업/미게시 표기는 당시 이력이다.

- **[10/27 전류·온도 검증 명세](2026-10-27_progress.md):** [전류22](../../09_Electrical_Design/22_Current_Channel_Verification_Spec_2026-10-27_ko.md) · [온도23](../../09_Electrical_Design/23_Temperature_Channel_Verification_Spec_2026-10-27_ko.md). 시험용 오차 배분·기준 장비 경계·보정/독립점·회차 기록을 작성했다. 실물 NOT_RUN, 다음은 전원/보호 미결과 전압2채널 설계다. 아래3-1 재개 표기는 당시 이력이다.

- **[10/27 정확도 범위 보충 노트·Notion 저장](2026-10-27_progress.md):** [3-1 보충](../../07_Embedded_Learning_Notes/01_Concept_Notes/19_Total_Measurement_vs_Input_Chain_Accuracy_ko.md) · [Notion](https://app.notion.com/p/406a7326f87b81d0a897f34791e226c8). 센서 포함 전류 시험/센서 제외 전압 대입의 경계·계산·보정·허용치 차이를 설명했다. 본문 재조회·기존 학습 페이지 연결, 실물 NOT_RUN·PCB 3-1 재개점 유지.

- **[10/27 AI 후속 계획 문서화](2026-10-27_progress.md):** [노트북 AI 계획](../plans/2026-10-27_Laptop_AI_Integration_Plan_ko.md)에 첫 기능/모델·상태/기한·검증/기록·탑재 판단을 작성했다. 문서화만 요청, 구현/추론 NOT_RUN. 다음은 기존 **PCB 3-1 검증 대상과 합격 기준**, 작업 순서와 MVP 인수 경계 유지.

- **[10/27 MVP 사전 설계·구현 평가](2026-10-27_progress.md):** [평가42](../verification/42_MVP_Design_Philosophy_Assessment_2026-10-27_ko.md). 안전 책임·단계적 검증의 강점, K2 사전 대조/지연 여유/인수 조건의 부족을 구분. 기존 판정·후속 범위·재개점 유지, 새 시험 없음.

- **[10/27 유사 프로젝트 비교·평가](2026-10-27_progress.md):** Waveshare UGV01/General Driver·ODrive v3.5·VESC6.5 RevB의 측정 위치/부품/구조 대조. 현재 방향 타당, 전체 입력계 결정·한 채널 검증 필요. [보고서21](../../09_Electrical_Design/21_External_Project_Monitoring_Architecture_Review_2026-10-27_ko.md). 새 부품 채택·CAD·실측·외부 게시 없음.

- **[10/26 3장 전체 학습 노트 마감](2026-10-26_progress.md):** 3-1~3-4 네 편 작성, 2장 추가 자료까지 정리. 다음은 3-1부터 함께 읽기. 실물 검증 NOT_RUN·후보 유지, 게시 결과는 해당 기록/영수증을 따른다.

아래 10/25 단계별 다음 작업과 미게시 문구는 당시 이력이다.

- **[10/25 필기2-6 후보 종합 판단](2026-10-25_progress.md):** 12k/100nF·ADC 후보 유지,100Hz·10개 평균은DC 시험 시작 조건 제안. 정확도/응답 미판정. 다음3-1 검증 대상·합격 기준.

- **[10/25 필기2-5 오차 예산·보정](2026-10-25_progress.md):** 읽음값 기반 목표·전체8.8mV 환산, 가상 영점/감도 보정과 잔차. 예산 배분은 설명용이며 미채택. 다음2-6 후보 종합 판단.

- **[10/25 ADC 수집 주기 비교 재개](2026-10-25_progress.md):** 획득/반복/결과 주기와100Hz·1kHz/C 회복/PWM alias 비교. 수집률·RC 미선정, 이번 추가 작업 외부 게시 미실시.

- **[10/25 PCB 학습 마감](2026-10-25_progress.md):** 10/24 측정 요구·NTC·RC·ADC 설명을 로컬/Notion 상세 노트로 저장했다. 다음은 수집 주기·PWM/aliasing·평균 지연·보정 후 오차 예산. 요구/부품은 후보, CAD·MCU·실측 변경 없음. Git/외부 반영은 최신 영수증을 따른다.

아래 날짜별 “다음”과 미게시 표기는 당시 이력이다.

- **[10/24 통합 시연 제작·최종 마감](2026-10-24_progress.md#통합-시연-제작과-최종-마감):** 기존65초+카펫/S0 복구149초1080p30 무음 완성,4470프레임 디코딩·21표본 확인. 문서/진행·Git·기존 Calendar/Notion은 해당 마감 영수증을 따른다. 아래 단계별 기록은 당시 이력이다.

- **[10/24 카펫 주행·S0 복구 영상](2026-10-24_progress.md#카펫-주행과-s0-복구-영상-판독):** 지상 이동과 두 번의 ACTIVE fault→LATCHED→DISARMED/BOOT·ARM 차단/재허용 표본 확인.1m 이상은 사용자 보고, 정밀 거리/지연·전체 인수로 확대하지 않음. 원본 보존·새 편집 미실시.

- **[10/24 대표 시연 편집](2026-10-24_progress.md#대표-시연-무음-편집본-제작):**65초 무음1080p/24fps MP4 완료. 로봇/버튼/피드백 동시 배치,8동작·최종 DISARM 자막. 공통12전이 정렬·전체1560프레임 디코딩 검증, 원본 보존. 다음 사용자 재생 확인.

- **[10/24 브라우저 구성 보완](2026-10-24_progress.md#브라우저-구성-보완--로컬-검증-완료-보드-적용-대기):** 실제 PAGE 요약판/십자 버튼/DISARM/지연 표시. PC105·Chrome4너비 PASS, 다음 사용자 ESP 빌드. 새 보드 적용/영상 미실시.

- **[10/24 중복 조사 정정·시연 원본 준비](2026-10-24_progress.md#중복-조사-재개-정정과-기존-시연-영상-준비):**10/17 이미 검토·후속 제외한 rail-off 조사 재개 취소. 기존 MP4 4개 식별, 대표 전후진/회전2개·편집 순서/내레이션 준비. 다음은 원본 재생 검토와 편집, 새 시험/인수 변경/게시 없음.

- **[10/24 잔여 인수 대조](2026-10-24_progress.md#잔여-인수-항목-대조와-readme-요구사항-판정):** MVP-012 로컬 README 정보 요구사항 PASS, 전체 감사·실물 인수는 미완료. 기존 엔코더/S0 파형 근거를 연결하고 다음 T005A 수용 기준 근거 검토로 좁힘. 새 실물 시험 없음.

- **[10/24 운용·재현 자료 작성](2026-10-24_progress.md#운용재현-절차와-시연-구성안-작성):** 전원/배선·펌웨어 해시 기준, 시작~종료/복구 절차·기존 근거와 시연 구성안 작성. 소스13·산출물6 동일성 확인, 새 실물 시험/영상/게시 없음. 기존 인수 판정 유지.

- **[10/24 v5.2 실제 브라우저 3조건 관측 완료](2026-10-24_progress.md):** IDLE94.801초·속도0 ACTIVE36.522초·전진49.225초. 해당 구간 앱최대0.6/0.6/0.8ms, 계측 누락0·자동 정지0. [전진/3조건 비교](../../assets/logs/wifi_link/2026-10-24_handler_timing_air_forward_run01/README.md). 추가 반복 없이 기존 MVP 인수 경계로 복귀, 과거 원인OPEN.

- **[10/23 WS 전달 경로·최소 관측 설계](2026-10-23_progress.md#ws-전달-경로-검토와-최소-관측-설계):** 실제 ESP/SDK/브라우저 경로 확인. 과거 TEL 생성239ms→기록4.5ms burst 확인, 원인OPEN. 다음은 브라우저 처리 시간 관측기 후보 구현·PC 검증. [보고서40](../verification/40_WS_Delivery_Path_and_Minimal_Observation_2026-10-23_ko.md).

- **[10/23 귀가 후 통신 관측·잔여 인수 확정](2026-10-23_progress.md#귀가-후-통신-관측과-최종-인수-잔여-항목-확정):** IDLE74.702초·속도0 ACTIVE70.945초·공중 전진24.274초의 근거 연결 완료. 전진 자동 DISARM0·수동 종료OK, 기존 MUST/전체 인수 미완료 유지. 다음은 ESP 전송/브라우저 수신 코드 경로·관측 지점 설계. [보고서39](../verification/39_Home_Communication_Observation_and_MVP_Acceptance_Review_2026-10-23_ko.md).

- [10/23 현재 회로 함께 읽기](2026-10-23_progress.md#현재-회로-함께-읽기--전원과-왼쪽-ntc): 새 netlist로 STM_3V3/현재 커넥터 순서 확인, J5/R3/R4/C3 분압/RC 설명. 다음은 NTC 공급안과 ADC 보호 비교.

- [10/23 ADC6채널 계약·2단계 종합 검토](2026-10-23_progress.md#adc6채널-계약과-2단계-종합-검토): 전류/NTC/전압 포트·기준·입력 이상 대조. 구성 검토본 작성, 최종 승인 전. 다음3단계는 ADC 기준·NTC 여기·무전원 보호 비교/계산.

- [10/23 CAN GPIO·커넥터 초안](2026-10-23_progress.md#can-gpio와-커넥터-계약-초안): ESP GPIO4 TX/GPIO5 RX와 ESP 가까운 트랜시버 제안, 전원/논리/버스 분리·끝점 종단. 다음은 ADC6채널 포트/기준 계약과2단계 종합 검토.

- [10/23 확장3.3V 공급 구조·조립 검토](2026-10-23_progress.md#확장-33v-공급-구조와-조립-검토): 단일 LDO/TO-220급 제안, 출력 오차 포함0.615W 사례. MCP1825S는 정밀도 조건 미달로 미선정. 다음은 ESP GPIO/커넥터·무전원 조건 계약.

- [10/23 XL4015 #2 확장 전원 부하 계산](2026-10-23_progress.md#xl4015-2번-확장-전원-부하-계산): #2 AUX5V 분기·3.3V 생성안, 계산 예산235mA/연속 설계300mA, LDO 약0.51~0.59W. 레귤레이터500mA급 이상 검토. 엔코더 소비/#2 전체 여유 미정.

- [10/23 확장 회로 XL4015 전원 입력 선택](2026-10-23_progress.md#확장-회로-xl4015-전원-입력-선택): #1 로직5V 별도 분기·확장부3.3V 생성안, 변환기/정격 미선정. 다음은 추가 부하·발열·전원 순서·NTC 기준 전압 검토.

- [10/23 ESP–STM CAN 목표 구성 채택](2026-10-23_progress.md#espstm-can-목표-구성-채택): STM 센서/구동 집중·ESP 무선 게이트웨이·CANable 개발용 관측, 별도 센서 MCU 추가 없음. 다음은 두 노드 전원 부하 계산.

- [10/23 PCB 전체 블록도·인터페이스 초안](2026-10-23_progress.md#pcb-전체-블록도와-인터페이스-초안): 2단계 시작. 신호/전원 블록도와ADC6개+CAN2개 핀 후보, 기존 IMU 유지·외부 전력 경계 대조. 다음은 전원 여유·핀 조건·커넥터 계약이며 CAD 초안 유지.

- [10/23 PCB CAN·전원·제작 조건 제안](2026-10-23_progress.md#pcb-can-환경과-전원-제작-조건-제안): 두 노드/Classical500kbit/s/초기1m 실내, 기존 전원 전환·무전원 역급전 방지, 2층·손납땜·상면 쉴드 제안. 요구사항1차 검토본 작성, 보호/절연/가용 전류·치수/비용 미정.

- [10/23 PCB 측정 성능 목표 제안](2026-10-23_progress.md#pcb-측정-성능-목표-제안): 요구사항1단계, 전류/전압10Hz·온도1Hz와범위/오차/응답 목표 제안. 사용자 검토 전이며 실측·안전 운전 한계가 아님. CAD 초안 유지.

- [10/23 PCB 요구사항 정의 시작](2026-10-23_progress.md#pcb-요구사항-정의-시작): 단계별 설계 순서 반영, 기능·요구조건 초안 저장. ADC6채널+CAN 포함 후보와 기존 IMU 유지, 수치 성능 미정. CAD는 참고 초안 유지.

- [10/23 확장 PCB 기능 범위 정정·기존 IMU 유지](2026-10-23_progress.md#확장-pcb-기능-범위-정정과-기존-imu-유지): 현재 CAD는 센서 부분 초안. 누락된 CAN·전압2채널을 포함해 ADC6채널+CAN 검토, IMU는 기존 만능기판 유지. LiDAR 부품은 모델/전원/인터페이스 선정 후 결정.

- [10/23 외출 중 센서 쉴드 PCB 설계 시작](2026-10-23_progress.md#외출-중-센서-쉴드-pcb-설계-시작): 전류2·온도2채널 독립 KiCad 회로도·부품22개 배치 초안. ERC0, 회로도/PCB 불일치0, 미배선32. 기존 MVP는 저녁 이후 재개하며 쉴드 제작을 선행 조건으로 추가하지 않음.

- [10/23 전원 재설정·중량 정정 후 최종 마감](2026-10-23_progress.md#전원-재설정중량-정정-후-최종-마감): 보드연결5.02V·중량3.25kg, 새153초/16동작 지연성정지0건. 개선관측/원인미확정, 다섯항목정리규칙 반영.


- [10/23 세션 마감·전압 추가 관측·다음 재개점](2026-10-23_progress.md#세션-마감과-다음-재개점): 거리/알람 기록 완료, 자동 DISARM 수신 지연 구간은 OPEN. 기존 제한값 유지, 수면 후 조사.

**[2026-10-23 전진·좌회전 자동 DISARM](2026-10-23_progress.md#전진좌회전-중-자동-disarm의-실제-지연-관측)** — TEL250ms/control200ms freshness 조건에 따른 보호 정지 확인. 수신 공백·묶음 도착의 원인은 미결, 다음은 기존 제한 유지하 지연 구간 조사.

**[2026-10-23 DISARM PC 검토 마감](2026-10-23_progress.md#disarm-버튼-현상-pc-검토-마감)** — 추가24·기존67검사 PASS, 원본4개 대조. 과거 원인 미확정/미재현 유지, MCU 수정·추가 실물 시험 없음. 다음은 최종 인수 범위 대조.

**[2026-10-23 리포 알람 과거 경고음 확인](2026-10-23_progress.md#리포-알람-실제-경고-동작의-과거-관측-확인)** — 과거 주행 중 셀 전압이 설정값 아래로 내려가 경고음이 울렸고 전원을 껐다는 사용자 보고 확인. REQ-POWER-004/T-PWR-004 PASS — USER-REPORTED 감독하 운영 범위. 반복 시험 요구 없음.

**[2026-10-23 지상1m 비교·DISARM 관찰 마감](2026-10-23_progress.md#지상-1m-거리-비교와-disarm-관찰-마감)** — run03/04 실측1002mm, 평균1002.640333/1000.953333mm. T-ODO-001은 거리/오차 기록 범위 PASS. 관찰기v5.1·수동 DISARM 경로 확인, run02 기록 누락/간헐 UI 원인은 OPEN. 전체 MVP 인수는 잔여 경계 대조 중.

**[2026-10-23 기존 모터 유지·온도 검증 후속 분리](2026-10-23_progress.md#기존-모터-유지와-온도-검증-후속-분리)** — 사용자 결정으로 외부 온도는 DEFERRED / NOT_RUN. 온도계·열 기준 대기를 지상1m/MVP 선행에서 제외하고 열 미검증을 한계로 남긴다. 기존 출력/정지/셀 알람 운영 유지.

**[2026-10-23 JGB37-520 교체 후보 조사](2026-10-23_progress.md)** — XYT/ASLONG 제조사 원문·도면 보관. 세부 모델별 성능 차이와 동작 환경 온도 확인, 케이스/권선 한계·연속 운전 조건은 미확보. AliExpress 상품과 자료의 동일성 미확인, 구매·교체 미확정.

**[2026-10-22 모터 모니터링4채널 확장 연결안](2026-10-22_progress.md#모터-모니터링-4채널-확장-연결안)** — 기존 기판 유지·별도 신호 기판, 후보4접점 Net0/기준4핀 대조·CN7 bridge 조건 반영. 전류12kΩ/100nF 계산안과커넥터 초안 준비, 실물/제작 미확정. 다음은 독립 회로도·보호/누설/전원·ADC 검토다.

**[2026-10-22 NTC 온도2채널 입력 계산](2026-10-22_progress.md#배송-대기-중-ntc-온도-입력-회로-계산)** — 채널별10kΩ±0.1%·1kΩ·100nF, 제조사21점 분압 표·자가발열/ADC 획득 계산과 유효성 처리 준비. 실제84MHz PCLK2 기반14MHz/480cycles 후보, 미구현/미실측. 다음은 전류 필터·ADC/영점과전체3.3V 부하다.

**[2026-10-22 구매 모델·전 품목 배송 대기·계측 양식 준비](2026-10-22_progress.md)** — 온도103JT-025·전류Pololu#5241 모델 확인. 네 품목 모두 배송 대기. 외부 전류 양식/CSV와 기존 온도 기록 연결 준비, 실제 설치·수치 기준 확정·실측은 미실시.

**[2026-10-22 구매 마감 후 재개 — 펌웨어 기준점 대조](2026-10-22_progress.md)** — 핵심 소스13·기존 PC 입력35개 hash 일치. STM 거리/비동기 TX 함수 포함, ESP ELF/BIN 식별·현재 PAGE 일치,10·15cm 원본 보존 확인. 보드 실행 hash는 미확인. 다음은 실제 주문 모델/수령 구성과 계측 준비다.

**[2026-10-22 센서·측정기 구매 완료와 세션 마감](2026-10-22_progress.md)** — 온도센서2·전류센서2·GM-1312·UT210E 구매 완료(사용자 보고). 수령·SKU/구성·실측은 미확인. 다음은 수령 확인과 계측 준비이며 오늘 새 펌웨어/물리 시험 없음.

**[2026-10-21 문서·Git·Notion·캘린더 마감](2026-10-21_progress.md#세션-마감--문서gitnotion캘린더-최신화)** — 공중5·10·15cm 결과/한계·20cm 미실시를 정합화했다. Notion6페이지·Calendar12개 기존 시간대 보존을 재조회했고 실제 저장본 STM/ESP 회귀·거리 분석45개 PASS. Git 게시 결과는 오늘 최종 게시 항목을 따른다.

**[2026-10-21 공중 거리 실측 정리 — 20cm 미실시](2026-10-21_progress.md#공중-거리-실측-정리--20cm-미실시)** — 5cm 좌우52mm, 10cm 좌102/우101~102mm, 15cm 좌우151~152mm. 10·15cm 원본에서 목표 도달·정지 확인. 20cm는 사용자 요청으로 미실시, 계수/출력 유지. 각 목표 단일 공중 회차이며 반복 정밀도·지상 거리 검증은 별도다.

**[2026-10-21 ESP 상태 페이지 반응형 레이아웃 적용](2026-10-21_progress.md#esp-상태-페이지-반응형-레이아웃-적용)** — 넓은 화면 2열·좁은 화면 1열, 거리 기록 복사 유지. 기존 기능 회귀와 Chrome 다섯 화면 폭 검사 PASS. 사용자 ESP 재빌드·플래시 후 화면/복사 확인 대기. 좌우52mm 사용자 보고가 있으나 제공된 거리 JSON은 빈 회차여서 count 대조는 미완료다.

**[2026-10-21 거리 버튼 교정 직접 적용·저장본 PASS](2026-10-21_progress.md#거리-버튼-교정-직접-적용저장본-pass)** — 사용자 위임으로 실제 main PAGE5개 함수 교정, 저장본 거리23·기존 브라우저67 등 PC PASS. 다음은 사용자 ESP 재빌드/flash 후 정지 중 버튼 안정성 확인이며 실제 거리 구동은 이후다.

**[2026-10-21 STM 빌드·Run 성공 보고](2026-10-21_progress.md#stm-빌드run-성공-사용자-보고)** — 사용자 STM 빌드·Run 성공 보고. 다음은 ESP 프로젝트의 사용자 빌드이며 실제 거리·정지 검증은 이후다.

**[2026-10-21 브라우저 거리 제어 실제 저장본 PASS](2026-10-21_progress.md#브라우저-거리-제어-실제-저장본-pass)** — PAGE 단일 정의·후보 정확 일치와 실제 저장본 PC 검사 통과. 기존 브라우저67·거리16·main adapter/C initializer 검증. 다음은 사용자 STM 빌드(distance_move.c 포함 확인)이며 보드 flash·물리 거리 검증은 별도다.

**[2026-10-21 ESP 거리 공통 계층 실제 저장본 PASS](2026-10-21_progress.md#esp-거리-명령-공통-계층-실제-저장본-pass)** — 현재 빌드 대상 executor 수정 확인,3개 실제 파일 native 컴파일·거리 전달/제어권·정지 회귀 통과. 다음은 브라우저 거리 선택/정지 대기/hold-to-run 연결이다.

**[2026-10-21 STM 거리 명령 실제 저장본 PASS](2026-10-21_progress.md#stm-거리-명령-실제-저장본-pass)** — 헤더 오타 교정 확인, 실제 저장본 native 컴파일·거리 제어/타이밍 회귀 통과. 다음은 ESP/브라우저 거리 명령 연결이며 보드·실물 거리 검증은 별도다.

**[2026-10-21 타이밍 실제 저장본 PASS](2026-10-21_progress.md#타이밍-실제-저장본-최종-pass)** — 중복 제거·오타 교정 완료, 실제 C native 검사 통과. 다음은 목표 거리 명령·PWM 차단·ESP UI 연결이며 보드 검증은 별도다. 아래 FAIL은 이전 검토 이력이다.

**[2026-10-21 타이밍 저장본 교정 대기](2026-10-21_progress.md#타이밍-저장본-오류와-교정-후보)** — 저장본6문제/구조 검사 FAIL,3개 파일의4개 전체 교정 블록 준비. 교정 후보 native PASS이며 실제 파일에는 미적용이다. 사용자 교정 후 저장본 재검사가 다음이다.

**[2026-10-21 빠른 count·비동기 UART 후보 PASS](2026-10-21_progress.md#빠른-count와-비동기-uart-입력-준비)** —5ms 목표 count/100ms CPS·고정 버퍼 IT 송신·응답 우선/포화 정지 후보와5개 파일 전체 입력 묶음 준비. native 후보 회귀 PASS, 사용자 입력 대기. 실제 목표 명령/PWM 연결·보드 검증은 다음 단계다.

**[2026-10-21 목표 거리 모듈 저장본 PASS](2026-10-21_progress.md)** — 사용자 입력 `distance_move.h/.c`는 후보와 일치하며 실제 저장본 native PC25개 시나리오 묶음/합성120회 통과. 다음은 빠른 encoder/정지 판정·송신 구조와 출력 경로 연결이다. STM 보드 빌드/실물 거리 검증은 별도다.

**[2026-10-20 공중 목표 거리 정지 모듈 준비](2026-10-20_progress.md)** — 사용자가 원하는5·10·15·20cm 명령→자동 정지→좌우 링크 실측으로 범위 정정. 독립 C 후보25개 시나리오 묶음/합성120회 PASS, 사용자 새 파일 입력 대기. 생산 펌웨어 연결/빠른 샘플·송신 구조/실험은 아직 미완료.

**[2026-10-20 현재 보정값 거리 검증 준비](2026-10-20_progress.md#현재-보정값-기준-거리-검증과-실측-비교-도구)** — PC 분석기에 실측 변위·명시적 ARM 구간을 연결하는 오차 계산 추가, 관련45검사 PASS. 현재 gain/출력·거리 계수 유지. 실제 지상1m는 기본 온도 판정 대기이며 새 측정값 없음.

**[2026-10-20 ESP·배선·BX100 마감](2026-10-20_progress.md#esp-복원배선-경로bx100-확인-마감)** — ESP 복원·배선 경로 사용자 확인 완료. BX100 조작 후 설정3.40V/셀, 셀 표시4.05/4.09/4.06V 기록. 알람·주전원 분리 완료. 1m 기록표 준비, 실제 온도/1m는 장비·선행 판정 대기.

**[2026-10-20 장비 대기 중 잔여 증거 정리](2026-10-20_progress.md#장비-대기-중-tk-mvp-05-02-증거-대조)** — 기존 이미지/원본 확인, 기구 장착의 오래된 미시험 표기 정정과 count·정지 근거 연결. 05-02 실행 목록 준비 후 위 사용자 확인을 추가했다. 실제 알람 경고·열·거리 등 미결은 유지한다.

**[2026-10-20 외부 온도 문서 준비](2026-10-20_progress.md#외부-온도-계획과-기록-양식-준비)** — 모터/드라이버/전원부의 2채널 측정 쌍, 고정 후보, 짧은 주행 프로파일·세션/CSV 양식 준비. 이후 GM-1312 주문 완료 보고, 10/21~22 수령 예상(미확정). 실제 부착·수치 기준은 미확정, T-LOAD-001은 PLANNED 유지. 다음은 수령/프로브 확인과 기준 확정.

**[2026-10-20 후속: UART 단절·timeout 정지와 복구](2026-10-20_progress.md#공중-uart-명령선-단절timeout-정지재연결-복구-완료)** — GPIO17 단절 뒤 STM CMD_TIMEOUT·실제 정지(S0 미사용), 재연결 후3초 실제 정지 유지, 수동 DISARM/IDLE 복구 확인. REQ-DRIVE-003/T-DRIVE-001의 기능 범위 PASS, ST-MVP-02 완료. 원본2건·분석 보존; 정확한 차단 시간/전체 MVP 수용과 구분. 다음은 전원 종료 상태 확인·GM-1312 외부 온도 준비다.

**[2026-10-20 count 실물·14톱니 모델 정정](2026-10-20_progress.md)** — 실물 톱니 **14개** 확인. 연속6개 링크 동일 형상1→6의5간격48.1~48.3mm에서 피치9.62~9.66mm, 대표값9.64mm. 기존 실측1560counts/output rev 유지 →134.96mm/rev, 좌우 공통 초기 k=1687/19500≈0.08651282mm/count. 대표값은 측정 범위 중간값이며 수동 checkpoint 회귀 보정값이 아니다. 분석기36·CLI3·거부2 PASS. 수동 참조는 윗쪽 직선 궤도 이동이며 지상 차체 거리 정확도는 미검증. 다음은 인수 이미지 기준점 대조·고정.

**[2026-10-19 계측 검토·MVP 부하 범위 재판단](2026-10-19_progress.md)** — 실제 궤도 하중의 기본 동작과 GM-1312 외부 온도는 MVP, 정량 전류 측정·전류/전압 ADC/브라우저는 post-MVP로 정리했다. MVP-014는 DEFERRED, MVP-015 외부 온도는 PLANNED. IMU 첫 후속 순서와 기존 실물 판정 유지. 구매·코드/배선·새 실측 없음.

이 폴더에는 날짜별 수행 내용·관측·결정·다음 행동을 남긴다. 문서 상단의 **한눈에 보기**로 재개 지점을 파악하고, 필요할 때 상세 기록과 원본 증거를 읽는다.
10/19에 [스토리·태스크 백로그](../plans/README.md#스토리태스크-백로그)를 추가하고 `TK-MVP-05-01` [미결 감사](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md#tk-mvp-05-01-감사-결과--2026-10-19)를 완료했다. 과거 기구 확인 근거를 정합화하고 활성 미결·제외 조사·후속을 구분했다. 현재 `TK-MVP-03-01` 거리 모델/원시 count 계약 진행 중이며 기존 누적기를 생산 TEL/브라우저 로그로 연결할 설계를 준비한다. 새 firmware/실물 시험은 없다.
같은 날 [일자별 실행안](../plans/README.md#일자별-실행안--2026-10-19-시작)을 추가했다. 하루 약2시간 가정으로10/28 인수 검토·10/29~30 보완 기간, 이후 조건부 IMU 첫 세션을 배치했다. 온도계 납기·사용 가능 시간·기존 미결에 따라 이동하는 목표 일정이며 실적/완료 판정이 아니다.
날짜가 지난 기록의 ‘현재’와 ‘다음’은 당시 상태다. 프로젝트 최신 상태는 [현재 인수인계](../handoff/CURRENT_SESSION_CONTEXT.md), 판정과 증거는 [검증 매트릭스](../verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)에서 확인한다.

## 최신 기록

**[2026-10-18 배터리 단독 지상 수동 주행·1차 직진 보정 완료](2026-10-18_progress.md)** — 일반15%/회전20%, 직진 왼쪽 gain960/930. 전진→좌회전→전진→우회전→후진과 매 동작 사이 zero/PWM/CPS0·최종 DISARM 확인. 사용자 휨 감소·방향 전환/놓음 정지 문제없음 확인. [최종 회차](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json). 전체 MVP·정밀 주행·장시간 신뢰성 수용은 별도.

**[2026-10-17 AC-S·nonzero NZ-01~04 마감](2026-10-17_progress.md)** — Wi-Fi nonzero core/PAGE 통합·mode0 사용자 빌드/플래시와 NZ-01~04 모터 분리 UART/DIR/PWM 시험을 완료했다. 방향 입력·놓음 zero·출력 중 DISARM·창 전환 정지/자동 재무장 방지의 선택 시나리오 PASS다. 실제 모터 부하·주행은 다음 별도 회차다. [보고서38](../verification/38_WiFi_Nonzero_Disconnected_Motor_Bench_Closeout_2026-10-17_ko.md) 참조. 최신 DISARM436 OK/IDLE/DISARMED, 이번 종료 전원 분리는 미보고.

**[2026-10-16 UART 줄 폐기·부분 명령 실물 시험·일반 이미지 복원](2026-10-16_progress.md)** — UR-02 재연결·부분 CMD·LF 없는 ARM 폐기 및 첫 DISARM 복구 PASS. mode0 복원 뒤 boot3996125447, 시험 배너 없음·READY/IDLE 확인. D1 단발 샘플 차이 원인·전체 AC-S는 미완료. 다음은 UR-03 잔여 항목. [보고서36](../verification/36_UART_Line_Cancel_Recovery_2026-10-16_ko.md).

**[2026-10-15 zero-only 정지·리셋·두 연결·UART 단절](2026-10-15_progress.md)** — 기능 관측을 [보고서35](../verification/35_WiFi_Zero_Control_Fault_Recovery_2026-10-15_ko.md)에 보존. 마지막 DISARM24 OK/IDLE이나 첫 복구 DISARM23 실패는 OPEN. 전체 AC-S 및 실제 PWM 측정 미완료. 문서화10/16.

**[2026-10-13 zero-only 통합·교과서·Git 정리](2026-10-13_progress.md)** — 사용자 빌드/플래시와 ARM/zero·정지 관측, 최신 저장 main C42·PAGE JS46 PASS. STM·ESP 교과서와 예제 5개, 12개 학습 단위 완료. 전체 AC-B/S·nonzero 구동은 미완료이며 종료 전원 상태는 미보고다.

**[2026-10-12 state 저장본·ESP 빌드 확인](2026-10-12_progress.md)** — 최종 실제 .h/.c 안내 일치·PC27 PASS、ESP 전체 빌드 성공 사용자 확인. STM·ESP는 만능기판 장착·USB 공급·XL4015 분리 사용자 보고다. 다음은 main의 제어 실행 adapter 연결이다.

**[2026-10-11 owner PC·ESP 빌드 확인과 문서 정합성 마감](2026-10-11_progress.md)** — 실제 parser PC15·ticket PC12·owner PC9 PASS, owner 포함 ESP 전체 빌드 성공 사용자 확인. 프로젝트/앱/분야 목차·Memory의 현재 요약을 대조하고 펌웨어 목차·증거 보존 절차를 추가했다. 다음은 phase/기한·ACK/TEL·취소/정지 흐름이다. 큐/UART 연결과 새 보드 동작은 미실행이다.

**[2026-10-10 W5 마감·ARM/CMD 초기 설계](2026-10-10_progress.md)** — W5 왕복·거부·timeout/복구·결과/버튼·재접속 마감과 Git 반영. JS57·C21은 별도 증거, 두 USB 분리 완료 사용자 확인. 후속 [ARM/CMD 계약·검증 계획](../plans/2026-10-10_WiFi_ARM_CMD_Control_Contract_ko.md)을 작성했고 다음은 ESP 데이터/입력 검사 구현이다. 새 제어 송신·보드 시험은 미실행이다. [보고서34](../verification/34_W5_PING_DISARM_WebSocket_and_Response_Matching_2026-10-10_ko.md).

**[2026-10-08 W4 실제 TEL·WebSocket·STARTUP 마감](2026-10-08_progress.md)** — 실제 TEL 전달·stale/복구·WS 재접속·ACK/PONG 제한 실패·READY/FAILED 독립 표시 PASS. PA10 pull-up과 리셋 err의 관측·해석 한계를 보존했다. 마지막 READY/fresh 복원, 다음 W5는 비구동 PING/DISARM부터다. [보고서33](../verification/33_W4_STM_UART_WebSocket_and_Startup_Status_2026-10-08_ko.md).

**[2026-10-06 HTTP·WebSocket 학습과 W4 준비](2026-10-06_progress.md)** — 사용자 보고로 04 `/hello` 응답과 05 두 탭 브로드캐스트를 확인했다. 실제 앱은 HTTP 폴링이며 W4/W5는 남아 있다. TEL 100ms·CPS·배터리 자리표시자를 실제 소스와 대조하고 모의 제안·시간 보장 설명을 정리했다. 집에서 실제 UART를 연결해 재개한다.

**[2026-10-04 FreeRTOS 예제 구조 검토](2026-10-04_progress.md)** — 02 저장본의 fast/slow/main 역할과 공유 카운터·Mutex·대기 흐름을 확인했다. 로컬 SDK로 스택 단위와 main 태스크 진입 구조를 대조했으며, 빌드·보드 실행 로그는 미확인이다.

**[2026-10-03 Wi-Fi 설정 확인·ESP 예제 검토](2026-10-03_progress.md)** — 당시 검토에서는 실제 앱이 HTTP 폴링이며 01 빌드 성공 기록과 02~05 빈 폴더를 안내했다. 이후 저장본·실행 결과는 10/4·10/6 기록을 따른다. 설정 재현과 빌드 생성 파일 Git 제외는 후속 보완 대상이다.

**[2026-10-02 재배선 점검](2026-10-02_progress.md)** — 6핀/JESTOP 유지, 전원 분배와 접점 도통 확인. Bar 12.11V, XL4015 출력5.02V/4.95V, S0/S2 및 S1 재투입에 따른 전압 변화를 사용자 보고로 기록했다.
최종 전원 분리 완료를 사용자 확인했고 바탕화면 배선 사진5장을 검토했다. 배선 정리1차는 마무리, 보호·고정·현가/궤도 간섭은 조립 마감 때 확인한다. 낮은 차단 후 전압을 전체 rail-off PASS로 확대하지 않으며, 새 모터 구동·펌웨어 변경은 없다.
사진 원본은 10/3에 [프로젝트 배선 사진 폴더](../../assets/photos/wiring/README.md)로 이름 변경·이동했다.

**[2026-10-01 마감 기록](2026-10-01_progress.md)** — 9/30 단일 모터 시험 결과와 계측 구매 검토·PCB 검토 의견을 정리했다.
[report32](../verification/32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)에 A 전진 방향·active DISARM·S0 관측과 A/B 각각10%·3초 구동을 보존했다.
현재 휴대한 ESP에는 별도 Wi-Fi 앱을 플래시했다. M2_RUN 시험1U는 로봇 UART bridge의 마지막 시험 설정이며 전류/온도·정상모드 복구·최종 전원 분리 확인은 당시 미완료다.
재개는 [현재 인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)를 따른다. 이전 계획의 A 방향 확인부터 반복하지 않는다.

같은 날 후속으로 노트북·ESP만 있는 환경의 [Wi-Fi·PCB·문서 이해 계획](../plans/2026-10-01_Laptop_ESP_WiFi_PCB_and_Project_Review_Plan_ko.md)을 마련했다.
이후 사용자 빌드·플래시와 AP HTTP 접속·상태 갱신·연결 해제 표시·재접속 복구를 확인했다.
STA·WebSocket·STM 통합/무선 명령과 PCB CAD는 남아 있다. 앞선 낡은 현재 안내3곳의 수정 이력도 같은 날 기록에 보존했다.

9/30 전반부 문서 개편·확장 기판 분석은 [9/30 기록](2026-09-30_progress.md), 이전 시험은 report25~31에 있다.

## 작성 방법

1. 아래 템플릿을 복사해 `YYYY-MM-DD_progress.md`를 만들고, 첫 요약의 다섯 항목을 짧게 채운다.
2. 같은 날짜의 다른 작업 묶음은 상세 기록에 추가한다. 기존 측정·결정 이력을 보존하고 상단에는 그날의 마감 상태를 요약한다.
3. 하드웨어 시험 중에는 결과를 모아 작업 묶음 마감 때 기록한다. 사용자의 즉시 문서화 요청이나 잘못된 현재 지시를 바로잡아야 할 때는 그 시점에 갱신한다.
4. 작업일과 문서화일이 다르면 둘 다 적는다. 과거 기록에 나중에 요약을 추가하면 추가 날짜를 밝히고 당시 판정을 바꾸지 않는다.
5. 기준점에는 확인한 커밋·미커밋 상태와 시험 설정을 적는다. 소스 해시·바이너리·배선·전압이 미기록이면 추정해서 채우지 않는다.
6. 코드 검사·빌드·보드 동작·전기적 계측·사용자 보고의 범위를 구분한다. 문서만 정리한 날은 해당 사실을 명시한다.
7. 요약과 상세에 같은 긴 로그를 복제하지 않고 원본 보고서·파일에 연결한다. 다음 행동은 1~3개와 완료 조건으로 제한한다.
8. 사용하지 않은 템플릿 항목은 삭제하거나 ‘해당 없음/미실행/미기록’으로 표시한다. 이전 날짜 전체를 일괄 재작성할 필요는 없다.
9. 기록을 마감하면 아래 색인과 현재 인수인계의 최신 위치를 갱신한다. 계획은 실행 계획에, 최신 판정은 검증 매트릭스에 반영한다.

## 공통 템플릿

문서 작업과 보드 시험에 같은 첫 요약을 사용한다. 아래는 작성 틀이며 실제 결과가 아니다.

```md
# YYYY-MM-DD 진행 기록

## 한눈에 보기

| 항목 | 내용 |
| --- | --- |
| 목표 | 오늘 확인하거나 정리할 대상과 관련 요구사항·Test ID(해당할 때) |
| 작업·시험 기준점 | 마지막 커밋과 미커밋 여부, 사용한 소스/문서. 하드웨어 시험이면 보드·배선·전원·시험 설정도 기록 |
| 결과 | 완료·부분 완료·미실행을 범위와 함께 요약. 실제 관측과 사용자 보고를 구분 |
| 결정과 영향 | 바꾼 이유, 영향받는 코드·배선·문서와 유지한 조건 |
| 다음 행동 | 바로 실행할 작업 1~3개와 각 완료 조건. 장비가 필요한 일은 구분 |

## 결과와 근거

| 항목 | 판정·확인한 범위 | 근거 | 미확인·남은 조건 |
| --- | --- | --- | --- |
| 작업/시험 이름 | PASS·PARTIAL·미실행 등과 구체적인 범위 | 보고서·로그·사진·측정표 또는 변경 파일 | 전체 완료로 확대할 수 없는 범위 |

## 결정과 미완료

- 결정과 이유:
- 영향받는 항목:
- 미확인 사항·진행을 막는 조건:

## 다음 행동

1. 다음 작업 — 선행 조건과 완료 기준.
2. 필요한 경우에만 추가. 이미 통과한 검사를 반복하려면 변경·실패 근거를 기록.

## 상세 작업 기록

### 작업 묶음 이름

- 문제/목적과 실제 수행 내용.
- 관측값·단위·조건·사용자 보고·해석을 구분하고 원본에 연결.
- 문서 작업만 했다면 변경 내용과 확인 방법을 기록. 새 빌드·플래시·물리 시험을 수행한 것으로 쓰지 않음.

## 변경 파일과 검증

- 변경 파일:
- 수행한 검사와 결과:
- 실행하지 않은 검증(결과 해석에 필요할 때):
```

## 날짜별 기록

| 날짜 | 기록 | 당시 작업 요약 |
| --- | --- | --- |
| 2026-10-12 | [2026-10-12_progress.md](2026-10-12_progress.md) | state 실제PC27 PASS·ESP 전체 빌드 성공 사용자 확인, 보드 장착·USB/XL4015 조건 기록 |
| 2026-10-11 | [2026-10-11_progress.md](2026-10-11_progress.md) | owner 실제PC9 PASS·owner 포함 ESP 전체 빌드 성공 사용자 확인, 제어 UART 미연결 |
| 2026-10-10 | [2026-10-10_progress.md](2026-10-10_progress.md) | W5 마감·Git 반영 / ARM/CMD 설계·parser/ticket 실제 PC 검사와 parser 빌드 확인, 제어 UART 미연결 |
| 2026-10-08 | [2026-10-08_progress.md](2026-10-08_progress.md) | 10/7~8 W4 통합·리셋 진단·부팅/TEL 상태 분리·정상 복원 마감 |
| 2026-10-01 | [2026-10-01_progress.md](2026-10-01_progress.md) | 9/30 모터 시험 증거 마감·계측 구매 한계·PCB 전환 의견 |
| 2026-09-30 | [2026-09-30_progress.md](2026-09-30_progress.md) | 전반부 문서 개편·공간 분석; 후반부 모터 시험은10/1 기록과 report32로 마감 |
| 2026-09-29 | [2026-09-29_progress.md](2026-09-29_progress.md) | B 교차시험·오른쪽 DIR 보정·양방향 구동/정지, 노트북 복습·파일명 정리·문서 개편 1~3단계; M2 역방향 시험 이미지 유지 |
| 2026-09-28 | [2026-09-28_progress.md](2026-09-28_progress.md) | 수동 콘솔·COM5·ESP 세 가닥 연장, A/M1 ±10% 회전, 초기 B/M2 미회전과 A 교차시험 |
| 2026-09-27 | [2026-09-27_progress.md](2026-09-27_progress.md) | 실제 엔코더·warm reset·좌우 정정·전력단 관측 보존; ESP M1 수동 콘솔 사용자 입력 WIP, 다음 상태 변수 설명 |
| 2026-09-23 | [2026-09-23_progress.md](2026-09-23_progress.md) | 엔코더 영구 조정부 납땜/저항/전원 검사와 +5.05V PASS; 정지 TEL400 CPS0, 실제 엔코더 연결 다음; T005A 6캡처 마감 |
| 2026-09-22 | [2026-09-22_progress.md](2026-09-22_progress.md) | T004 conditioned PWM/latch/reset/wire-open 및 hook0 복구 PASS; left encoder 임시 pull-down, 30/30, 다음은 T005A 준비 |
| 2026-09-19 | [2026-09-19_progress.md](2026-09-19_progress.md) | 측정 배선·무전원 검사·마감 사용자 보고 PASS; CTRL/ENC 각 3핀 두 개, T004 사용자 빌드부터 재개 |
| 2026-09-15 | [2026-09-15_progress.md](2026-09-15_progress.md) | README 162줄 개편, 상세 색인 보존, 9/15 도면 검토와 이후 저장본 경계 정리; 기존 배선 도면 잔여 검토부터 재개 |
| 2026-09-10 | [`2026-09-10_progress.md`](2026-09-10_progress.md) | Daily UART/debug-header plan; carried-forward scheduler correction and hook-0 30/30 PASS; T004-only 1U confirmed, user build/flash/runtime unreported |
| 2026-09-09 | [`2026-09-09_progress.md`](2026-09-09_progress.md) | Historical initial paused checkpoint; subsequent scheduler/test completion and current resume point are carried forward in 2026-09-10 progress |
| 2026-09-08 | [`2026-09-08_progress.md`](2026-09-08_progress.md) | K2/S0 wire-break, XL4015 #1 dual-board power, #2 AUX path와 conditioned sense 0.06/3.27 V 기능 subset PASS; T004 firmware/PWM NOT RUN |
| 2026-09-07 | [`2026-09-07_progress.md`](2026-09-07_progress.md) | Session/documentation 복원, host 29/29 PASS, K2 VeroRoute/PDF Label 정정 확인 및 R02/R03 재측정 low-Ω PASS; 전체 E-stop PARTIAL |
| 2026-09-05 | [`2026-09-05_progress.md`](2026-09-05_progress.md) | K2 bottom-view/polarity as-built correction 뒤 12.24 V control-only K2/K1/S2/S0/S1 nominal subset와 S0-B contact truth table PASS; MDD10A B+ disconnected, wire-break/T003/full rail gate OPEN |
| 2026-09-03 | [`2026-09-03_progress.md`](2026-09-03_progress.md) | RevC 무전원 검사 IN PROGRESS; rail 0 V와 U1 방향/forward `0.918 V`/reverse-open PASS, 나머지 local continuity/isolation OPEN |
| 2026-09-01 | [`2026-09-01_progress.md`](2026-09-01_progress.md) | RevC E-stop VeroRoute FINAL과 component/solder mirror PDF 고정; R14/U1/K2/D2/JESTOP 및 세 배선 구간 user-reported partial solder, 무전원 실물 continuity/isolation OPEN |
| 2026-08-30 | [`2026-08-30_progress.md`](2026-08-30_progress.md) | P-04B default-`0U` reset closeout harness, current canonical `29/29`과 ESP32 isolated build PASS; reset target runtime OPEN; crimp tool user-reported arrived/unverified, 6P unassembled |
| 2026-08-29 | [`2026-08-29_progress.md`](2026-08-29_progress.md) | P-04A complete, P-04B reason/command-age와 timeout/direct-PC7 active-latch subset PASS, historical checkpoint `28/28`와 hook-0 isolated build PASS, reset/target reflash-runtime pending |
| 2026-08-28 | [`2026-08-28_progress.md`](2026-08-28_progress.md) | K1/S0/S2/VO617A-3/P6KE/F2 unpowered screen, P-03/REQ-SAFE-004 target runtime와 run04 safe restore PASS, 6P/tooling boundary와 next work |
| 2026-08-27 | [`2026-08-27_progress.md`](2026-08-27_progress.md) | P-02B~P-02C-2와 P-03A/P-03B source/static/full-build 완료, 당시 canonical `26/26` PASS, P-03 target runtime pending, Physical E-stop partial arrival와 received-subset 무전원 입고검사 전환 |
| 2026-08-26 | [`2026-08-26_progress.md`](2026-08-26_progress.md) | 2026-09-15까지의 dated pre-arrival schedule, priority/milestone/buffer와 delivery transition rule |
| 2026-08-25 | [`2026-08-25_progress.md`](2026-08-25_progress.md) | Four-chapter remaining-work rebaseline, production CMD mapper/data-path gaps, E-stop `005A/005B` scope split and `P-01~P-09` pre-arrival queue |
| 2026-08-24 | [`2026-08-24_progress.md`](2026-08-24_progress.md) | PC7 direct latch/reset runtime, host contract 20/20, F1/K2 무전원 입고 precheck와 S2 stuck/short no-auto-reenable blocker 확인 |
| 2026-08-18 | [`2026-08-18_progress.md`](2026-08-18_progress.md) | MG540 제조사 수치, nominal 19 kHz final perfboard gate PASS, TE K1 assembly 주문·catalog numerical PASS와 AWG 12 common-path 우선 결정 |
| 2026-08-16 | [`2026-08-16_progress.md`](2026-08-16_progress.md) | VeroRoute `55 x 37` target-hole-area에서 `C1..C55/R1..R37` 전체 포함을 확인하고 PDF export Gate로 전환 |
| 2026-08-15 | [`2026-08-15_progress.md`](2026-08-15_progress.md) | 실사 joint + Onshape 교차검토로 만능기판 예비 좌표/keep-out을 작성하고, 실물 dry placement 전 VeroRoute 2.40 기반 1:1 component/solder-side와 KiCad-net-to-hole Gate 채택 |
| 2026-08-14 | [`2026-08-14_progress.md`](2026-08-14_progress.md) | 실제 만능기판 component-side 정면 사진을 `assets/photos/perfboard`에 보존하고 fixed-header/open-area 확인 및 다음 solder-side/scale 입력 정의 |
| 2026-08-13 | [`2026-08-13_progress.md`](2026-08-13_progress.md) | Physical E-stop RevB 기능 회로도 재배치, 전체 Reference/Value `50/40 mil`, ERC 0/0·넷리스트 120 보존; 기능 흐름 재배치는 학습 후 후속 작업으로 동결 |
| 2026-08-12 | [`2026-08-12_progress.md`](2026-08-12_progress.md) | UART Gate C PASS에 이어 STM32 timeout/fault/reset-boot MCU-pin 시험 완료; reset 부동 HIGH FAIL을 `10 kΩ` pull-down으로 개선·재시험 PASS, all-hooks-`0U`/contract `15/15`/final safe UART PASS |
| 2026-08-11 | [`2026-08-11_progress.md`](2026-08-11_progress.md) | T-BRIDGE-008A partial-frame-name rejection/recovery PASS; all-hooks-`0U`, contract `15/15`, safe full-build/flash와 post-READY TEL 164/164 회귀 PASS; invalid terminator/control next |
| 2026-08-10 | [`2026-08-10_progress.md`](2026-08-10_progress.md) | Engineering Basis·표준 추적성 정본과 E-stop Step 1~7 진행; K2 분리/5 V-opto 보정, S0/S2/K2/opto 후보 선정, K1/F1 motor-data blocked |
| 2026-08-07 | [`2026-08-07_progress.md`](2026-08-07_progress.md) | T-BRIDGE-008A required-`seq` uint32-overflow까지 3개 subvector PASS; all-hooks-`0U`, contract `15/15`, protocol recompile+relink `0/0`, safe flash와 READY 후 14.43 s/TEL 145 회귀 PASS; partial frame-name vector next |
| 2026-08-06 | [`2026-08-06_progress.md`](2026-08-06_progress.md) | Safe baseline 뒤 T-BRIDGE-008A duplicate-required-seq subvector PASS; all-hooks-`0U`, contract `15/15`, safe build/reflash와 READY 후 14.42 s/TEL 150 회귀 PASS; remaining 008A와 008B next |
| 2026-08-04 | [`2026-08-04_progress.md`](2026-08-04_progress.md) | Gate A/B response-gated runtime과 active DISARM 23.50 us PASS; safe source/contract/isolated build PASS, board reflash/run·wrong ACK type·Gate C two-parser recovery pending |
| 2026-08-03 | [`2026-08-03_progress.md`](2026-08-03_progress.md) | USART1/PWM/DIR 로직 분석기 검증, safe STM32 runtime과 strict-parser controlled normal sequence PASS, response-gated startup source·contract `15/15`·ESP build PASS; actual board retry/wrong-response/malformed 회귀는 PARTIAL |
| 2026-07-31 | [`2026-07-31_progress.md`](2026-07-31_progress.md) | Strict UART frame parser fail-closed/recovery board-only 시험과 startup PING/desynchronization 한계 확인 |
| 2026-07-30 | [`2026-07-30_progress.md`](2026-07-30_progress.md) | 1560 counts/rev·mRPM, vehicle-frame sign, software fault latch 검증과 default-off 회귀; firmware safety contract 12/12 및 격리 STM32+ESP32 build PASS |
| 2026-07-29 | [`2026-07-29_progress.md`](2026-07-29_progress.md) | Dual encoder modular delta/CPS와 production TEL -> ESP32 independent CW/CCW PASS, direction 6-step 회귀, timeout/DISARM LED shutdown, Plus 전환 인수인계 |
| 2026-07-28 | [`2026-07-28_progress.md`](2026-07-28_progress.md) | KiCad RevA functional wiring draft, PDF export와 ERC 0/0; XL4015 #1 backfeed·fuse rating·vehicle mapping·BNO085는 TBD |
| 2026-07-27 | [`2026-07-27_progress.md`](2026-07-27_progress.md) | TIM5 PA0/PA1 추가, TIM3/TIM5 dual motor-off 독립 count/sign 및 약 1560 count/rev 재현 PASS; speed·vehicle sign·powered-noise는 PARTIAL |
| 2026-07-26 | [`2026-07-26_progress.md`](2026-07-26_progress.md) | STM32 PWM/DIR·MDD10A 6-step 검증과 swap 교정, MG540-A/B conditioned TIM3 TI12 x4 motor-power-off count/sign PASS; TIM5, powered-noise와 active safety는 PARTIAL |
| 2026-07-24 | [`2026-07-24_progress.md`](2026-07-24_progress.md) | Rev A 제조 사전검증과 주문 blocker, 최신 V-model master plan 및 final MVP traceability matrix 작성 |
| 2026-07-23 | [`2026-07-23_progress.md`](2026-07-23_progress.md) | 209 x 174 mm 알루미늄 어댑터 플레이트와 전장 배치 Draft 캡처; CAD 트리 오류 검증과 제조 release는 미완료 |
| 2026-07-20 | [`2026-07-20_progress.md`](2026-07-20_progress.md) | ESP32 scripted safety sequence, timeout-zero, board-only UART bridge MVP PASS |
| 2026-07-18 | [`2026-07-18_progress.md`](2026-07-18_progress.md) | ESP32 structured `TEL` parser implementation and real STM32 link validation |
| 2026-07-14 | [`2026-07-14_progress.md`](2026-07-14_progress.md) | ESP-IDF setup, UART1 loopback, STM32 `TEL/PING/PONG`, ESP32 TEL/PONG parser classification |
| 2026-07-10 | [`2026-07-10_progress.md`](2026-07-10_progress.md) | MDD10A inspection, fused power path validation, XL4015 #1/#2 no-load calibration, XL4016 scope correction |
| 2026-07-09 | [`2026-07-09_progress.md`](2026-07-09_progress.md) | STM32 UART MVP Web Serial validation, evidence capture, and verification docs |
| 2026-06-22 | [`2026-06-22_progress.md`](2026-06-22_progress.md) | STM32CubeMX-first UART MVP firmware guide and handoff cleanup |
| 2026-06-21 | [`2026-06-21_progress.md`](2026-06-21_progress.md) | MDD10A/BTS7960 document consistency update |
| 2026-06-08 | [`2026-06-08_progress.md`](2026-06-08_progress.md) | Architecture baseline, learning maps, MDD10A update, current next actions |

Related execution plans:

- [`../plans/2026-08-26_Pre_Arrival_Schedule_ko.md`](../plans/2026-08-26_Pre_Arrival_Schedule_ko.md)
- [`../plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`](../plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md)
- [`../plans/2026-06-08_to_2026-06-10_hardware_execution_plan.md`](../plans/2026-06-08_to_2026-06-10_hardware_execution_plan.md)
- [`../plans/2026-07-10_board_only_stm32_esp32_uart_bridge_plan.md`](../plans/2026-07-10_board_only_stm32_esp32_uart_bridge_plan.md)
