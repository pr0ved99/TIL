# TMR Monitor Shield RevA — 노트북 설계 시작점

**12/28 · [검증 68](../../../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　조립한 1호에서 [정지 ADC 200스캔](../../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/README.md)을 복원했다. 실물 계측과 [설계 보고서](reports/README.md)의 계산 조건을 구분한다.

**12/27 · [검증 67](../../../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　[K1 기본 위치도](exports/RevA3_K1_preflight.html#mount)에 C-50 이후 B+ 체결을 반영했다. C-15부터 C-49c까지는 분리 상태였다. 제조 원본은 그대로다.

**12/24 · [실장 1호](../../../docs/verification/65_RevA3_C49_2026-12-24_ko.md)**　J3~J8 여섯 입력의 응답을 확인했다. [현재 센서 방향](../../../assets/logs/pcb_design/2026-12-22_first_board/sensor_placement_c35/installed.md)과 [C-49b 전단 단독 실측](../../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/README.md)을 함께 본다. 이 기록은 1호 시료에 한정한다.

**12/23 · 실장 1호**　도면과 제조 자료는 기존 RevA.3 기준이다. [검증 60](../../../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md)에 정상 전원과 직류 부하에서 확인한 범위를 기록했다. [감지선 분기 위치도](exports/RevA3_K1_preflight.html#mount)는 C-15부터 모터 B+선이 분리된 상태를 표시한다.

**1호 기판**　[관통형 부품 앞뒷면](exports/RevA3_THT.html) · [관통형 인쇄본](exports/RevA3_THT.pdf) · [표면실장 저항·커패시터 13개 위치](exports/RevA3_SMD.html) · [부품표 인쇄](exports/RevA3_SMD.pdf) · [U1·U2 1번 방향 확대도](exports/RevA3_IC_orientation.svg) · [접점 선택 화면](exports/RevA3_probe_map.html) · [인쇄용 PDF](exports/RevA3_probe_map.pdf) · [회로도·PCB·발주 파일 대조](../../../assets/logs/pcb_design/2026-12-21_first_board/README.md) · [측정 기록](../../../docs/verification/51_RevA3_First_Board_Inspection_ko.md)

**12/14 수령**　RevA.3 미실장 PCB 5장. 외관 이상 없음, 외곽 약 70 × 57 mm 관측. 1호 식별과 접점별 검사 결과는 [입고 시험표](../../../docs/verification/51_RevA3_First_Board_Inspection_ko.md)에서 관리한다. 설계·제조 검토와 실물 합격 판정은 구분한다.

**12/01 정식 RevA.3.** JP6 장착 조건으로 STM32용 MCU-230 소켓 J9와 CAN 하네스 J10을 회로도·PCB·BOM에 반영했다. J10을 위로 분리할 공간을 사용자가 1:1 대조에서 확인했다. J9의 3.3 V·GND에는 C9(100 nF)를 넣었으며 각 배선은 윗면 3.13 mm다. KiCad에서 활성 26개 네트의 107개 패드가 연결됐다. JLCPCB 일반 절삭을 기준으로 외곽 이격을 0.50 mm로 설정하고 GND 면을 다시 채웠다. [제조 파일 검토 PDF](exports/TMR_Monitor_Shield_RevA_fabrication_review.pdf) · [제조용 ZIP](exports/TMR_Monitor_Shield_RevA3_routed_0p50_2026-12-01.zip) · [CAM 대조 결과](reports/fabrication_cam.json) [CAN 배선 확대도](exports/TMR_Monitor_Shield_RevA_can_routing.pdf) · [정식 회로도](exports/TMR_Monitor_Shield_RevA_schematic.pdf) · [장착 대조 1:1](exports/TMR_Monitor_Shield_RevA_fit_1to1.pdf) · [쉴드 BOM](bom_candidates.csv) · [차체 부자재](bom_chassis_candidates.csv) · [12/01 검증 기록](../../../docs/progress/2026-12-01_progress.md)

**11/28 필터 재배치와 아랫면 접지.** R1~R6, C1~C3, TP3~TP6의 위치 또는 방향을 바꾸고 B.Cu에 공통 GND 면을 채웠다. 필터에서 ADC 헤더까지 왼쪽 온도는 51.03 → 21.91 mm, 왼쪽 전류는 43.52 → 34.85 mm, 오른쪽 전류는 44.31 → 25.75 mm다. 오른쪽 온도는 8.66 mm다. 재배선 후 미배선·DRC 위반·회로도 대조 오류는 각 0건이다. [배선 근접 구간 확대 · 품질 검토 2쪽](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/after/exports/TMR_Monitor_Shield_RevA_quality_audit.pdf) · [기능별 배치 전후 PDF](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/after/exports/TMR_Monitor_Shield_RevA_functional_placement_review.pdf) · [전체 배선 PDF](exports/TMR_Monitor_Shield_RevA_routing_review.pdf) · [검사와 비교 원본](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/README.md)

## RevA.3 발주·도면 안내

기본 배치·배선 PDF는 제조 ZIP에 대응하는 PCB `9aa254daee02`에서 출력했다. 1:1 PDF의 첫 쪽은 현재 J9·J10 비교도, 둘째 쪽은 J1~J8 실물 대조에 쓴 50 mm 확인선이다. 해당 자리의 패드와 외곽 좌표는 RevA.3과 일치한다.

| 필요한 자료 | 열람 경로 |
| --- | --- |
| RevA.3 PCB 5장 주문 완료 | [12/08 발주 기록](../../../docs/progress/2026-12-08_progress.md) · [예비분 포함 구매표](RevA3_DeviceMart_Cart_2026-12-03.xlsx) |
| 부품 배치와 장착 | [배치](exports/TMR_Monitor_Shield_RevA_placement.pdf) · [기능별 배치](exports/TMR_Monitor_Shield_RevA_functional_placement_review.pdf) · [장착 1:1](exports/TMR_Monitor_Shield_RevA_fit_1to1.pdf) |
| 배선 | [양면 배선](exports/TMR_Monitor_Shield_RevA_routing_review.pdf) · [전류](exports/TMR_Monitor_Shield_RevA_current_routing.pdf) · [전압](exports/TMR_Monitor_Shield_RevA_voltage_routing.pdf) · [CAN·C9](exports/TMR_Monitor_Shield_RevA_can_routing.pdf) |
| 제조 검토 | [발주 전 품질 대조](exports/TMR_Monitor_Shield_RevA_quality_audit.pdf) · [제조 파일 검토](exports/TMR_Monitor_Shield_RevA_fabrication_review.pdf) |

11/28 필터 재배치 전후의 경로 길이와 당시 평가를 상세 도면으로 보존했다. [11/28 비교 기록](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/README.md) · [12/02 마감 기록](../../../docs/progress/2026-12-02_progress.md)

### 재배치 이전의 검토와 설계 이력

**11/28 기능별 부품 배치 재검토.** 커넥터 위치와 K1 전·후단 분압기, U1·C7, 오른쪽 온도 필터 C4는 유지할 후보로 판단했다. 왼쪽 온도 C3에서 CN7까지 신호는 51.03 mm, GND는 103.27 mm다. 첫 비교안은 R4 출력·C3를 CN7-35 가까이에 배치하고 접지 경로를 단축하는 것이다. 이어서 두 전류 필터의 출력 방향과 J3·J4의 공통 GND를 비교한다. 길이는 저장된 PCB의 배선을 따라 측정했으며 잡음 성능은 제작 후 확인한다. [기능별 배치도와 C3·C4 실제 경로 · 3쪽](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_functional_placement_review.pdf) · [58개 패드 쌍의 배선 길이와 직선거리](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/reports/functional_placement_paths.csv)

**11/28 CAN 트랜시버 배치 결정.** 쉴드에는 STM32용 1개를, ESP32 가까운 만능기판에는 ESP32용 1개를 배치한다. 보유 MCU-230 실측은 약 16 × 14 mm이며, 16 mm 변에 단자 6개가 한 줄로 있다. 기존 NUCLEO는 CN7·CN10 헤더로 만능기판에 고정되어 있다. 쉴드의 J1·J2는 이 두 헤더에 결합하며 H1~H3은 보조 고정용이다. H3 중심 단면에서 M3 체결 공간을 확보하면 J3까지 11.00 mm, H3을 비워 두면 기판 외곽부터 J3까지 18.65 mm다. 빈 홀 위로 모듈 몸체가 지나가는 배치는 후보로 유지한다. 핀 피치·가장자리 여백·높이와 전체 외곽을 대조해 위치를 결정한다. CAN 회로는 설계 전이다. [CAN 연결 계획](../../19_CAN_GPIO_and_Connector_Contract_2026-10-23_ko.md) · [모듈 외형 비교](../../../assets/logs/pcb_design/2026-11-28_can_header_fit/mcu230_body_fit.pdf) · [MCU-230용 1×6 커넥터 한 줄 가배치](../../../assets/logs/pcb_design/2026-11-28_can_header_fit/header_fit.pdf)

**11/28 배선 품질 재검토.** J3·J4 공통 GND 72.00 mm와 C3의 신호/귀환 51.03/103.27 mm를 우선 비교 대상으로 확인했다. 활성 DRC·ERC 및 회로도 대조는 0건이다. 발주 전 실크의 초안 표기, 하네스, 제조 규칙을 대조한다. [세 검토표 대조 결과 · 7쪽](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_quality_audit.pdf)

**11/28 쉴드 전체 배선 완료.** 활성 22개 네트의 94개 패드가 회로도대로 연결됐다. 미배선 0건, DRC 위반 0건, 회로도 대조 오류 0건이다. 제작 전 검토에서 커넥터 1번 방향과 1:1 실물 장착, 제조 규칙과 Gerber·드릴을 확인한다. [전체 배선 검토 PDF · 양면 배선, 온도 채널, 전원·GND, 검사 결과](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_routing_review.pdf)

**11/28 오른쪽 전류 ADC와 시험점.** R2.2에서 아랫면으로 C2.1까지 연결했다. C2.1에서 윗면으로 가는 갈래는 시험점 TP4.1에, 아랫면에서 비아 하나를 거쳐 윗면으로 오는 갈래는 CN7-36(PC1)에 닿는다. 네 패드의 연결에 이어 J4.2·C2.2도 기존 GND에 연결했다. [전류 배선 확대도 6~7쪽](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_current_routing.pdf)

**11/28 오른쪽 전류 센서 출력.** J4.3에서 필터 저항 R2.1까지 폭 0.25 mm로 연결했다. 기존 아랫면 GND 위를 지나 비아에서 층을 바꾸고, 윗면 분압 신호 아래를 통과한다. [오른쪽 센서 출력과 교차점 · 전류 확대도 5쪽](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_current_routing.pdf)

**11/28 왼쪽 전류 센서 J3.** J3.3의 VIOUT는 왼쪽 모터 전류에 따라 변하는 센서 출력 전압이다. J3.3과 필터 저항 R1.1 사이를 선폭 0.25 mm, 길이 42.66 mm의 윗면 배선으로 연결했다. 가장 가까운 다른 네트는 J3.2(GND)로 구리 가장자리 사이가 0.704 mm다. R1 뒤에서는 R1.2·C1.1·TP3.1·CN7-38(PC0)이 하나의 ADC 신호로 이어진다. PC0으로 가는 배선은 관통 비아 하나를 사용한다.

J3.2와 C1.2는 아랫면 구리로 C6.2를 거쳐 CN7-20 GND에 연결했다. CN7-16에서 J3.1로 가는 3.3 V 전원선은 아랫면을 지난 뒤 비아 하나를 거쳐 윗면에서 센서에 닿는다. J3의 세 핀 모두 PCB에서 연결을 확인했다. [센서 출력 1쪽 · ADC 배선 2쪽 · GND 귀환 3쪽 · 3.3 V 전원 4쪽](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_current_routing.pdf) · [검사 결과](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/reports/design_review.json)

**11/28 전단·후단 ADC 출력 배선.** U2.3에서 R11.1과 NUCLEO CN7-32까지 전단 전압 신호를 윗면으로 연결했다. R11은 ADC와 같은 노드에 붙는 47 kΩ 풀다운 저항이다. 후단도 U2.6·R16.1·CN7-34를 윗면에 연결했다. 후단 신호 총길이는 37.55 mm, 다른 네트 구리와의 최소 간격은 0.325 mm다. R11.2와 R16.2는 공용 비아를 통해 CN7-20의 기존 GND에 연결했다. U1.1에서 U2.4(SEL2)와 U2.1(SEL1)로 가는 제어선도 연결했다. 두 감지 경로는 함께 켜지고 꺼지며 각기 다른 ADC 입력으로 이어진다. 제어선 배선 직후의 보드 전체 미배선은 32건이었다. [전단 3쪽 · 후단 4쪽 · 풀다운 5쪽 · 제어선 6쪽](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_voltage_routing.pdf) · [검사 결과](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/reports/design_review.json)

**11/27 전압 감지 입력 배선.** K1 전단은 J7.2 → R7 → R8 → 분압점 → R10 → U2.2, 후단은 J8.2 → R12 → R13 → 분압점 → R15 → U2.5로 이어진다. C5·C6은 각 분압점과 GND 사이의 필터다. 커넥터에서 각 분압기로 가는 윗면 신호선의 폭은 0.25 mm다. 아랫면에서는 J7.1을 C5.2에, J8.1을 C6.2에 폭 0.30 mm로 배선해 두 커넥터의 GND가 CN7-20까지 이어진다. 이 단계에서 DRC 위반과 회로도 대조 오류는 0건이었고, 전체 미배선은 40건이었다. [전압 감지 배선 확대도](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_voltage_routing.pdf) · [검사 결과](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/reports/design_review.json) · [후단 배선과 C2 패드 간격](../../../assets/logs/pcb_design/2026-11-27_voltage_routing_review/voltage_clearance_detail.pdf)

**11/27 전체 부품 배치.** 정식 PCB에 회로 부품 40개와 기구 전용 H1~H3(Ø3.2 mm 비도금 홀)를 배치했다. C4는 CN7-37 옆으로 옮겼고 K1 전단 R7~R11·후단 R12~R16의 20개 패드가 회로도와 일치한다. 배치 완료 시점의 미배선은 72건이었다. [윗면 배치도](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_placement.pdf) · [거리와 검사 결과](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/reports/design_review.json)

**11/27 전압 감시기·스위치 배치 이력.** U1·C7(220 nF)과 U2·C8(100 nF)을 왼쪽 CN7 근처 윗면에 배치했다. J1-32·J1-34·J2-7 패드의 네트를 회로도와 맞췄다. 이때 R7~R16의 위치는 미정이었다. [정식 배치도](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_placement.pdf) · [패드 연결과 좌표](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/reports/design_review.json)

**11/27 필터 커패시터.** C1~C6은 보유 중인 Vishay `K104K15X7RF53H5`(100 nF)를 쓴다. 회로도와 PCB에 제조사·품번·자료 링크를 넣고 리드 피치 5.00 mm, 홀 Ø0.80 mm인 공통 풋프린트를 지정했다. C5는 전단 분압점, C6은 후단 분압점의 필터로 PCB에 가배치했다. 다음 저항 배치에서 분압점에서 필터까지의 경로를 확인한다. [부품별 BOM](bom_candidates.csv) · [윗면 배치도](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_placement.pdf)

**11/27 전압 커넥터.** 쉴드 회로도의 J7·J8에 JST PA `B02B-PASK-1` 풋프린트를 지정했다. 사용자가 지정한 USB 반대쪽 가장자리에 J7·J8을 가배치했다. 윗면 몸체 사이가 9.0 mm이고 두 하네스는 위로 뽑아 같은 가장자리로 넘긴다. 두 자리 모두 상부 개방이며 24 AWG 전선을 USB 반대쪽으로 넘길 때 간섭이 없었다. PA 입고 후 걸쇠 접근과 두 하네스 탈착을 확인한다. [윗면 배치도](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/exports/TMR_Monitor_Shield_RevA_placement.pdf) [회로도 PDF](exports/TMR_Monitor_Shield_RevA_schematic.pdf) · [풋프린트와 도면](BOM_Bench_Check_2026-11-27_ko.md) · [검사 결과](../../../assets/logs/pcb_design/2026-11-28_filter_relayout/before/reports/design_review.json)

**11/12 출력 이력:** [기본 경로의 최신 회로도 PDF](exports/TMR_Monitor_Shield_RevA_schematic.pdf)를 현재 저장 회로도에서 다시 생성했다. 40부품과 PWR_FLAG 2개, J7/J8을 포함한 6개 측정 포트가 반영되어 있다. 왼쪽 아래 `04 VOLTAGE INPUTS – TWO CHANNELS` 영역의 위쪽은 J7/VBAT_SENSE, 아래쪽은 J8/VMOTOR_SENSE다. 11/7 게시본과 본문·렌더링이 일치하며 CAD 원본은 변경하지 않았다. [확인 기록](../../../assets/logs/pcb_design/2026-11-12_export_sync/README.md).

**11/20 확인:** 위 회로도 PDF와 [보고서](reports/README.md)를 기본 열람 경로로 사용한다. 회로도는 J7/J8을 포함한 40부품, PCB는 22풋프린트의 초기 배치다. 제작 및 실측은 준비 전이다. [현재 실행 순서](../../../docs/handoff/CURRENT_SESSION_CONTEXT.md). 아래 날짜별 연결·배치 설명은 당시 상태다.

**작성 이력 · 2026-11-07:**

전압2채널·공통 제어와PWR_FLAG2개까지 사용자 작성 완료,40부품·활성22net·기존 설정 ERC0/0이다. Codex가 마감 시 오래된 주석/제목란만 갱신했다. [최신 PDF·검증](../../../assets/logs/pcb_design/2026-11-07_cad_closeout/README.md). 다음은 수집·필터 표와 포트·전원 조건표이며 풋프린트/기구·PCB는 그 뒤다. 후보 BOM은40부품으로 갱신했으나 구매/제작 승인은 아니다. 아래는 당시 이력이다.

**배치 이력 · 2026-11-06:** TPS=U1·TMUX=U2 추가 후 [24부품을6영역으로 재배치](../../../assets/logs/pcb_design/2026-11-06_schematic_layout_review/README.md)했다. 이후 사용자가 배터리측 J7/R7~R11/C5를 배치해 **당시 31부품**이다. J7 위100mil·R9/C5 아래300mil 이동을 실제 저장 파일에서 확인했다. [최신 배치 PDF·검토](../../../assets/logs/pcb_design/2026-11-06_voltage_upstream_placement/README.md). 다음은 사용자가 **전단 분압·필터 배선**→모터 공급측/공통→연결 대조/ERC 순으로 진행한다. [설계27 연결표](../../27_Voltage_2Ch_Schematic_Contract_Comparison_2026-11-06_ko.md)를 따른다. 새7부품14핀과 U1/U2의19핀은 미배선이고 모터 공급측 전압 채널·C7/C8은 미추가다. 활성10net·기존 X70개를 유지한다. 이 쉴드의 새ERC/DRC·PCB 편집은 미실행이며 풋프린트/TI 예시 패드 차이는 후속 검토다. 별도로 수행한 MVP RevB 정돈/ERC와 구분한다. [오늘 진행](../../../docs/progress/2026-11-06_progress.md). 아래 다음 작업은 당시 이력이다.


**이전 재개점 · 2026-10-29:** [학습 노트20](../../../07_Embedded_Learning_Notes/01_Concept_Notes/20_KiCad_Current_NTC_Voltage_Simulation_Lab_ko.md) · [설계 판단24](../../24_Monitoring_Input_Simulation_and_Design_Review_2026-10-28_ko.md) · [실습 원본](../Simulation/README.md). 전류 RC AC/TRAN·NTC25/50°C 상당 OP/AC·전압 분압12.6/16V OP와 AC의 사용자 GUI 실습 및 PNG/CSV 저장을 완료했다. 전압 fc404.942Hz·저주파−15.7157dB·차단점−18.7260dB, NTC VDD(CN7-5) 공급 기본안은 실제 쉴드 미반영이다. 기존22부품/미배선32개쉴드와시뮬레이션회로를구분한다. 다음은 **전압 채널 ±0.10V 목표의 저항 공차·VDDA·ADC/보호 누설·보정 오차 예산 → 정상/고장/무전원 보호 조건 → 준비된 실제 쉴드 변경 검토**다. 아래날짜별다음작업은당시이력이다.

**이전 재개점 · 2026-10-27:** [전류 검증 명세22](../../22_Current_Channel_Verification_Spec_2026-10-27_ko.md)와 [온도 검증 명세23](../../23_Temperature_Channel_Verification_Spec_2026-10-27_ko.md)를 작성했다. 전류 입력계4.4mV·온도 입력계1°C를 시험용 기준으로, 비교 경계·보정/독립점·절차·장비 적합성을 구체화했다. RT 표 환산을 시험 기준으로 사용하고 RC는 비교 대상으로 유지한다. 실물 NOT_RUN·제작용 아님. 다음은 NTC 여기/ADC 기준·무전원 보호의 미결과 전압2채널 설계다. 아래 날짜별3-1 재개 표기는 당시 이력이며 반복 지시가 아니다.

**10/27 외부 설계 비교:** [유사 프로젝트 평가](../../21_External_Project_Monitoring_Architecture_Review_2026-10-27_ko.md)에서 Waveshare·ODrive·VESC의 측정 위치/부품/선정 이유를 비교했다. 현 방향은 타당하나 전압2·전원/보호 결정과 한 채널 검증이 필요하다. 기존 후보·CAD·실측 NOT_RUN은 유지하며, 아래3-1 학습 재개에 연결하는 권고다.

**학습 자료 이력 · 2026-10-26 마감:** [학습 목차](../../../07_Embedded_Learning_Notes/01_Concept_Notes/README.md)에 2장 추가 자료와 **3-1~3-4 검증 학습 노트 네 편**을 작성했다. 다음은 3-1부터 함께 읽기와 목표/오차 배분/계기·연결 조건의 미정 검토다. 12kΩ/100nF·14MHz/480cycles·NTC STM 공급 B안은 후보,100Hz·10개 평균은 첫 DC 비교 제안이다. 실물 시험 NOT_RUN, 요구 채택·부품 확정·CAD/BOM/펌웨어 변경 없음. [마감 근거](../../../docs/progress/2026-10-26_progress.md). 아래 날짜별 “다음”은 당시 이력이다.

2026-10-23. **RevA.0 초안 / 회로도·초기 부품 배치 / 미배선 / 제작용 아님**.

**2단계 종합 검토본:** [ADC6채널 연결·측정 기준](../../20_Analog_6Ch_Contract_and_Stage2_Review_2026-10-23_ko.md). PC0/1 전류·PC2/3 온도·PA4/PB0 전압의 포트/핀 순서를 모았다. 전류센서 nonratiometric·NTC VEXC/VDDA 비율·미분압 rail 보호를 구분했다. 구성 검토본 작성 완료이며 승인/실측 PASS는 아니다. 당시 다음 작업이었던 ADC 기준·NTC 여기·무전원 경로 비교/계산은 아래 10/24 검토에 기록했다. 현재 다음 작업은 상단 최신 재개점을 따른다.

**CAN 연결 계약 초안:** [GPIO·커넥터 검토](../../19_CAN_GPIO_and_Connector_Contract_2026-10-23_ko.md). ESP GPIO4 TX/GPIO5 RX와 ESP 가까운 트랜시버 배치를 제안했다. 별도3.3V 전원·논리3선·버스3선,2/3노드 종단 전환을 기록했다. 기존 UART17/18 유지, HG 실물/전원 OFF 보호·커넥터 제품/키는 미확정. 다음은 ADC6채널 포트/기준 계약과2단계 종합 검토다.

**전원 구조 검토안:** [3.3V 공급·조립 검토](../../18_Expansion_3V3_Supply_Structure_and_Assembly_2026-10-23_ko.md). #2 병렬 분기→단일 LDO→센서/CAN 분배와 TO-220급을 우선 제안한다. 출력 오차 포함 발열 사례0.615W, MCP1825S는 ±2.5%로 초기±1% 탐색 조건에 미달하여 미선정. 무전원 역급전·NTC 기준·#2 전체 여유는 OPEN이다. 다음은 ESP GPIO/커넥터 계약이며 CAD/BOM은 유지한다.

**채택한 목표:** STM 센서/구동 집중 + ESP Wi-Fi–CAN 게이트웨이 + 개발용 CANable. 별도 센서 MCU 추가 없음. 두 MCU용 트랜시버와 각 노드의 전원/핀/배치를 검토한다. 최신 확장 전원은 XL4015 #2 AUX5V 병렬 분기 → 별도3.3V 생성안이다. 추가 부하235mA/연속 설계300mA·LDO 손실약0.51~0.59W 계산안을 검토하며 실제 품번·방열·#2 전체 공급 여유는 미확정이다. [전원 예산 계산](../../17_Expansion_Power_Budget_2026-10-23_ko.md).

**10/26 당시 작업은 3단계 입력 회로 상세 검토였다.** NTC와 전류 RC·ADC 획득·수집 주기·평균·보정 후 오차 예산과 검증 학습 자료를 정리했다. 요구 채택·시험 조건 확정과 실측·부품 확정은 남았다.2단계 계약은20번 문서의 검토본이며 아래 CAD의 실제 전원·커넥터 순서는 아직 이전 초안이다.

이번 회차는 노트북만으로 설계 학습 자료를 정리했고 10/26 마감한다. 다음 물리 작업 시각은 지정하지 않았다. NUCLEO-F446RE 상면 확장 쉴드를 검토하며, **당시 CAD에는 전류 2채널·온도 2채널이 작성돼 있었다.** 이 보드 완성은 현재 MVP의 새 선행 조건이 아니다.

## 전체 기능 범위 재대조 — 2026-10-23

사용자가 CAN·향후 LiDAR까지 고려하도록 요청했고, **IMU는 기존 만능기판에 이미 자리를 배치했음**을 재확인했다. 센서 4채널만으로 범위를 좁힌 초기 안내를 정정한다. 기존 기판을 유지하면서 아래 기능을 검토하며, 이번 범위 대조로 CAD 회로나 BOM에 부품을 추가한 것은 아니다.

| 기능 | 새 PCB에서의 처리 | 현재 근거·남은 결정 |
| --- | --- | --- |
| 좌우 모터 전류 2채널 | 외부 #5241의 전원·출력 신호 접속, 입력 필터·보호 | PC0/PC1 초안 있음. 모터 전류가 통과하는 센서 주전류 단자·배선은 외부 유지 |
| 좌우 모터 온도 2채널 | 외부 NTC 접속, 분압·필터·보호 | PC2/PC3 초안 있음. 보호·단선 판정·실물 부품 대조 미완료 |
| **K1 전단·후단 전압 2채널** | 분압·필터·보호·측정점 추가 설계 대상 | 10/23 당시 PA4/PB0 예약 단계였다. 11/7 이후 회로도의 반영 상태는 위 최신 PDF를 따른다. 상류 `VBAT_PROTECTED_SENSE`와 하류 `MOTOR_VBAT_SAFE_SENSE` 구분 |
| **CAN** | 트랜시버 접속, CANH/CANL/GND 커넥터, 종단 선택·디커플링·보호 검토 | 12/01 RevA.3에서 J9·J10과 소켓 전원 C9 배선. PA12 TX/PA11 RX를 J9에 직접 연결하고 CANH·CANL·GND를 J10에 배정. 내부 고정 하네스 조건으로 추가 TVS 없이 유지. 조립 후 통신 시험 예정. [외부 포트 사용 시 재검토 조건](../../19_CAN_GPIO_and_Connector_Contract_2026-10-23_ko.md#j10-과도전압-보호와-reva3-발주-조건) |
| IMU | **기존 만능기판 위치·배선 유지. 새 PCB에 중복 실장하지 않음** | PB8/PB9 I2C, PB1 INT, PC4 RESET 보존. 기존 JDBG 접근·상면 간섭만 검토. 새 IMU 커넥터도 기본 추가 대상이 아님 |
| 로직 전원·유지보수 | 센서와 CAN을 포함한 3.3V 부하 예산, 전원 디커플링·입력 보호·역급전 경로, 전원/신호 시험점 검토 | 기존 XL4015 전원 경계와 USB 전환 정책 유지. 기존 UART/엔코더/제어/SWD/RESET 접근 보존; 모든 신호의 커넥터 중복 추가는 불필요 |
| 향후 LiDAR·상위 컴퓨터 | 모델 선정 전까지 필요한 전원·데이터 연결 조건과 하네스 통로를 미결 항목으로 관리 | 별도 장착이 기존 방향. 공급 전압·정상/기동 전류·USB/UART/Ethernet 등 실제 인터페이스·커넥터가 정해진 뒤 PCB 포함 여부 결정. 지금 레귤레이터·USB 허브·레벨 변환기를 임의로 추가하지 않음 |
| 예비 확장 | 기존 핀 예약과 물리 접근성 보존 | PA6/PA7 추가 ADC 후보, PC5/PC6 선택적 gate/brake 예약. 현재 필수 회로나 확정 커넥터로 승격하지 않음 |

따라서 기존 계획을 합치면 **아날로그 6채널(전류 2 + 온도 2 + 전압 2)과 CAN**이 새 확장 PCB의 주요 검토 범위다. 전단 전압 입력을 배터리 상태 관측에도 활용하는 안이므로 별도 배터리 ADC를 자동으로 더해 7채널로 세지 않는다. 현재 리포 알람의 사용자 보고 검증과 앞으로 구현할 ADC 측정은 별개다.

CANable V2.0 Pro는 보유한 **PC 측 USB-CAN 장치**다. 새 PCB 실장 부품이나 추가 구매 대상으로 세지 않는다. CAN 종단은 물리 버스 양 끝의 120Ω 구성을 기준으로 하되, 보유 모듈 두 개의 양단 실측 119.2 Ω·118.3 Ω을 반영해 쉴드에 종단을 추가하지 않았다. LiDAR 데이터 경로는 해당 모델과 상위 ROS 2 컴퓨터의 연결을 별도로 정하며, CAN 포트가 LiDAR 데이터 포트를 대신한다고 가정하지 않는다.

MDD10A·XL4015·K1·버스바·퓨즈·배터리는 기존 별도 전력 구역을 유지한다. 엔코더 조정부, PWM/DIR 풀다운, E-stop 감지와 ESP32 UART 회로도 기존 기판에 남긴다. 새 PCB의 부품 수와 면적은 이 경계를 기준으로 산정한다.

근거: [전체 확장 배치 검토](../../13_Two_Deck_Perfboard_Expansion_Feasibility_2026-09-30_ko.md), [전압 ADC 공간 검토](../../12_Dual_Rail_ADC_Space_Review_2026-09-30_ko.md), [현재 핀 배정과 IMU 배선 이력](../../../01_System_Architecture/06_MCU_Pin_Allocation_Candidate_ko.md), [CAN 통합 계획·보유 장비](../../../01_System_Architecture/14_CAN_Bus_Integration_Plan_ko.md). 과거 하층 만능기판의 면적 예산은 현재 상면 쉴드의 수용 가능성 증거가 아니므로 새로 배치 검토한다.

## 열 파일과 현재 결과

1. [KiCad 프로젝트](TMR_Monitor_Shield_RevA.kicad_pro)를 연다.
2. [회로도](TMR_Monitor_Shield_RevA.kicad_sch)를 먼저 보고, [PCB](TMR_Monitor_Shield_RevA.kicad_pcb)에서 배치를 확인한다.
3. 편집 없이 확인하려면 [최신 회로도 PDF](exports/TMR_Monitor_Shield_RevA_schematic.pdf)를 사용한다. [PCB 윗면 배치 PDF](exports/TMR_Monitor_Shield_RevA_placement.pdf)는 회로 부품 43개와 장착 홀 3개의 위치를 축척 1:1로 표시한다. 실물 대조용 인쇄는 실제 크기(100%)를 사용한다.

[부품 후보 CSV](bom_candidates.csv)에서 43개 참조번호의 보유 상태, 구매 후보와 풋프린트 검토안을 확인한다. 12/01 시제품 한 세트의 주문 수량, 판매처, 납기 확인 항목은 아래 수량표에 모았다. [RevA.3 발주 수량표 · Excel](RevA3_Order_BOM_2026-12-01.xlsx) [발주 전 실물 확인표](BOM_Bench_Check_2026-11-27_ko.md)에 소켓·케이블·보유 부품 실측을 모은다.

차체에 장착하는 K1 감지선 보호 저항용 소형 만능기판은 [차체 부속 후보 BOM](bom_chassis_candidates.csv)에서 수량과 구매 조건을 확인한다.

| 산출물 | 현재 범위 |
| --- | --- |
| 회로도 | Morpho 암 소켓 2개, 외부 측정 커넥터 6개, 저항 16개, 커패시터 9개, IC 2개, 시험점 6개, CAN 소켓·버스 헤더 각 1개로 총 43부품. PWR_FLAG 2개 별도 |
| PCB | 회로 부품 43개 모두 풋프린트 지정·배치, 기구 전용 장착 홀 3개 별도. 구리 선분 213개, 관통 비아 12개, 아랫면 GND 영역 1개, 기구 홀 구리 금지 영역 3개, 미배선 0건 |
| ERC | 12/01 재검사에서 43부품 회로도 오류 0/경고 0, 기존 무시 규칙 4개 유지 |
| DRC | 12/01 PCB 검사에서 배치·배선 위반 0건, 회로도 대조 오류 0건, 미배선 0건 |
| 연결 대조 | 전체 93개 네트 중 활성 26개. 기존 핀에서 J2-12·J2-14만 새 CAN 신호로 변경. J9·J10의 9핀과 C9 두 패드를 포함해 활성 패드 107개의 구리 연결을 확인 |

현재 연결·ERC·PCB 대조·BOM은 [기본 보고서 안내](reports/README.md)와 [검사 결과](reports/design_review.json)를 따른다. 기본 `netlist.xml`/ERC/DRC/부품 목록과 `check_design.py`를 43부품 회로도 기준으로 갱신했다. 계산 기록과 초기 템플릿 근거는 적용 시점을 별도로 표시한다. ERC/DRC는 입력 보호·ADC 성능·실물 간섭의 검증을 대신하지 않는다.

## 기능과 핀 계약

전류센서 #5241의 VCC/GND/VIOUT 신호만 쉴드로 연결한다. IP+/IP−와 모터 전력 배선은 쉴드 외부에 둔다. NTC는 모터 쪽에 있고 쉴드에는 분압·필터만 있다. 기존 엔코더·PWM/DIR·E-stop·UART 회로를 옮기지 않는다.

| 쉴드 신호 | MCU 후보 | J1 = NUCLEO CN7 접점 | 조건 |
| --- | --- | ---: | --- |
| STM_3V3 | NUCLEO 3.3V 공급 | 16 | 전체 가용 전원 여유 확인 필요 |
| GND | 공통 신호 기준 | 20 | 모터 전류 귀환 경로로 사용하지 않음 |
| I_LEFT_ADC | PC0 / ADC IN10 | 38 | PC0/PB8 solder bridge 선택 확인 |
| I_RIGHT_ADC | PC1 / ADC IN11 | 36 | PC1/PB9 solder bridge 선택 확인 |
| T_LEFT_ADC | PC2 / ADC IN12 | 35 | 실제 접근·간섭 확인 |
| T_RIGHT_ADC | PC3 / ADC IN13 | 37 | 실제 접근·간섭 확인 |

핀 번호 근거는 [ST UM1724 Rev17 표29, 인쇄59쪽](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf)이다. 기존 IMU의 PB8/PB9·PB1/PC4를 보존한다. J2=CN10과 J1의 나머지 핀의 최신 사용 여부는 기본 netlist에서 확인한다. CAN·전압 회로 추가 시 해당 예약 핀의 NC 표시를 다시 검토해야 한다. 회로도의 X 표시는 NUCLEO 내부나 기존 기판의 배선을 끊는다는 뜻이 아니다.

## 10/23 검토 이력 — 당시 회로의 전원과 왼쪽 NTC

2026-10-23 사용자 요청으로 실제 회로를 함께 읽는 방식의 상세 검토를 시작했다. 저장 `.kicad_sch`에서 KiCad CLI로 netlist를 새로 추출했으며 활성 연결10개는 기존 보고와 같았다. [실제 연결·명목 계산 기록](reports/current_circuit_walkthrough.json)에 회로도/PCB hash를 남겼다. 새 ERC/DRC 수용이나 실물 검사가 아니다.

현재 `STM_3V3`는 J1-16(CN7-16)에서 들어와 J3-1/J4-1의 전류센서 전원과 R3-1/R5-1의 NTC 여기 전원을 함께 공급한다. 10/23 당시 CAD에는 별도 LDO/EXP_3V3·CAN·전압 2채널이 없었다.20번 문서의 별도 전원안/핀 순서는 제안이며 아직 적용되지 않았다.

| 포트 | 현재 CAD 핀 순서 | 후속 계약 제안 / 적용 상태 |
| --- | --- | --- |
| J3/J4 전류 | 1=STM_3V3, 2=GND, 3=VIOUT | CUR_L/R는1=GND, 2=EXP_3V3, 3=VIOUT 제안. 미적용 |
| J5/J6 NTC | 1=분압 노드, 2=GND | TEMP_L/R는1=GND, 2=분압 노드 제안. 미적용 |

두 표를 섞어 배선하지 않는다. 향후 실제 회로/PCB/BOM을 함께 바꾸고 새 연결 검사를 수행해야 핀 순서 변경이 반영된다.

첫 상세 블록은 오른쪽 위 J5/R3/R4/C3다. 외부 NTC는 J5-1과J5-2 사이이며25°C 명목10kΩ이다. R3=10kΩ과 분압을 이루므로3.3V 여기 조건에서 노드는1.65V다. ADC 입력이 이상적인 무부하라면 R4에는 DC 전압 강하가 거의 없고 ADC도1.65V를 본다. ADC 기준도3.3V인 조건의 이상적 코드 좌표는2048이다.

R4=1kΩ과C3=100nF의 실제1차 필터 계산에는 R3와NTC의 병렬 저항이 포함된다.25°C의 소스 저항은 `1k+(10k||10k)=6kΩ`, 시정수0.6ms·차단 주파수약265Hz다. 표시1Hz를 만드는 필터와 동일한 뜻이 아니며 ADC 수집/평균·aliasing 검토는 별도다. 정상 온도 상승은 NTC 저항/노드 전압 하강으로 관측한다. 외부 NTC가 단선되면 노드는 여기 전원 쪽으로, 단락되면 GND 쪽으로 향한다. 원시값만으로 모든 배선/접촉 불량을 판별할 수 있는 것은 아니다.

전원 구조는 두 안을 다음 비교 대상으로 둔다. **A: 기존 제안대로 NTC도 EXP에서 공급**하면 VEXC/VDDA 비율·단선 시 상한/무전원 보호를 해결해야 한다. **B: 능동 센서/CAN은 EXP, NTC 여기만 STM 측에 유지**하면 기준 전원 추종·동시 차단을 단순화할 수 있으나 STM_3V3↔VDDA 실제 경로/차이·잔류 전압을 확인하고 기존 전원 계약을 수정해야 한다. NTC 두 개의 명목 부하는25°C 합계0.33mA, 두 센서 단락 시10kΩ 명목에서0.66mA다. B는 상세 검토용 추천 대안이며 사용자 채택·CAD 반영 전이다. 기존 #2 공급 선택을 조용히 변경하지 않는다.

이번 블록에서는 현회로 연결·분압·필터 동작을 읽고 전원 선택의 영향을 확인했다. 다음은 이 두 공급안과 ADC 보호 방식을 비교해 수정할 전원 net을 정하는 것이다. 회로/PCB·BOM·펌웨어·실물 배선은 유지했다.

### 2026-10-24 재개 — NTC 공급과 ADC 기준의 관계

사용자가 기존 순서의 진행을 선택했다. 전체 기능의 가배치·공간 검토는 이후 단계로 두고, 현재 블록은 NTC 전원과 ADC 기준을 비교한다. 회로도/PCB SHA-256은 위 `current_circuit_walkthrough.json`의 기존 읽기 결과와 동일하다.

- STM32F446RE의 LQFP64에서는 별도 VREF+ 핀이 없고 ADC 기준이 VDDA에 내부 연결된다. [ST DS10693 Rev11 p.144–145](https://www.st.com/resource/en/datasheet/stm32f446re.pdf#page=144).
- NUCLEO의 SB57 ON은 VDDA/VREF+를 VDD에 연결한다. JP6는 MCU 전류 측정용 연결이며 JP6 OFF/전류계 미연결에서는 MCU가 공급되지 않는다. [UM1724 Rev17 §7.8, 표10](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf#page=24). 따라서 보드의 3.3V 출력과 MCU 전원이 모든 점퍼 설정에서 동시에 꺼진다고 가정하지 않는다. 현재 실물 보드 revision·JP6/SB57 상태를 새로 확인한 것은 아니다.
- [MB1136 C04 회로 자료](https://www.st.com/resource/en/schematic_pack/mb1136-default-c04_schematic.pdf)의 +3V3/VDD/AVDD 경로와 매뉴얼의 연결 조건을 대조했다. AREF에 외부 전원을 넣거나 점퍼를 변경하는 작업은 이번 범위가 아니다. 로컬 PDF 다운로드는 timeout으로 저장하지 못했으며 웹 제공 자료를 사용했다.

다음은 **NTC와 R3가 모두10kΩ인25°C 명목 조건의 설명용 계산**이다. 3.2V는 전원 차이를 보여주기 위한 가정이며 실측값이나 허용오차 정격이 아니다. 충분히 안정된 상태의 이상적인 분압·무부하 ADC를 가정한다.

| NTC 분압 공급 | ADC 기준 | ADC 입력 | 입력/기준 비율 | 12bit 이상적 코드 좌표 |
| --- | --- | --- | --- | --- |
| 3.30V | 3.30V | 1.650V | 50% | 2048 |
| 3.20V | 3.20V | 1.600V | 50% | 2048 |
| 3.30V | 3.20V | 1.650V | 51.5625% | 2112 |

계산은 `V_ADC=VEXC×10k/(10k+10k)`, `q=V_ADC/VREF_ADC`, `raw≈4096×q`다. 코드 범위는0–4095이며 위 값은 중간 입력의 명목 좌표다. 동일 비율로 움직이는 전원 변화는 이 이상 모델에서 상쇄된다. 실제 저항 편차·GND 전위차·배선/필터 전압차·ADC 오차와 빠른 과도까지 제거되는 것은 아니다.

**B안(NTC 여기만 STM 측, 능동 센서/CAN은 EXP)은 계속 비교용 추천안이며 아직 채택하지 않았다.** 같은 전원 계통을 따르는 것은 NTC 비율 측정을 단순화할 근거지만, CN7-16의3.3V가 살아 있고 MCU 측 공급만 끊긴 조건이나 C3 잔류 전압에서는 입력 보호 검토가 필요하다. R4를 역급전 차단 부품으로 간주하지 않는다. 다음은 A/B 각 안의 정상·단선·단락·STM 무전원 전류 경로를 비교한 뒤 공급안과 보호 방식을 결정하는 것이다.

### 2026-10-24 MCU 무전원 검토 — R4의 경계

- 검토 조건은 NTC 분압 공급이 살아 있고 MCU VDD/VDDA가 내려가는 경우다. 현재 CAD의 STM_3V3와 MCU 공급이 실제로 함께 꺼지는지는 JP6 등 보드 경로에 따라 달라지므로 자동으로 동일시하지 않는다.
- [DS10693 표10 p.47](https://www.st.com/resource/en/datasheet/stm32f446re.pdf#page=47)에서 PC0~PC3는 FT이며, 표14 각주3은 FT의 허용 입력 상한 내 양의 주입이 발생하지 않는다고 설명한다. TTa의 ±5mA 정격이나 VDDA+0.3V 조건을 PC2의 모든 상태에 복사하지 않는다. 절대최대 정격을 무전원 정상 동작 보증으로 사용하지 않는다.
- [ST AN4899 §5.3.6/그림13](https://www.st.com/resource/en/application_note/an4899-stm32-microcontroller-gpio-configuration-for-hardware-settings-and-lowpower-consumption-stmicroelectronics.pdf#page=22)은 FT 입력이 ADC에 연결되고 샘플링할 때 VDDA/VREF+ 쪽 기생 경로가 도통할 수 있고 그 허용 전류는 보증하지 않는다고 설명한다. 따라서 일반적인 내부 다이오드 모델은 가능한 경로를 설명할 뿐, PC2가 MCU OFF에서 반드시 전원 레일을 역급전한다고 확정하는 모델이 아니다. 실제 전원 하강/리셋/ADC 스위치 조건은 OPEN이다.
- R4는 센서 측에서 ADC로 흐르는 전류를 제한하지만 회로를 차단하지 않는다. 설명용 DC 부하 모델에서 ADC 핀을 외부에서0V로 유지한다고 가정하면, 25°C NTC10kΩ의 소스는1.65V/5kΩ이고 R4 포함 전류는1.65/(5000+1000)=0.275mA다. R4 없이0.330mA, NTC 단선/R4 포함3.3/(10000+1000)=0.300mA다. 이는 저항망 계산이며 실제 무전원 핀 전류·클램프 전압·안전 허용값이 아니다.
- **C3는 R4 뒤 ADC 핀과 같은 노드다.** C3에서 ADC 내부로 흐르는 경로가 생기면 R4를 거치지 않으므로 R4가 그 국소 방전 전류를 제한한다고 하지 않는다. 전원 레일로 외부 다이오드를 추가하는 경우에도 레일이 꺼졌을 때의 유입/방전 경로를 별도로 검토해야 한다.
- 다음 후보는 NTC 공급의 실제 MCU 전원 추종/동시 차단 조건과, 전원 OFF 입력 분리 또는 잔류 전하 처리 방식의 비교다. NTC STM 공급 B안과 보호 부품은 미확정이며 CAD/BOM·실물 변경 없음.

### 2026-10-24 추가 확인 — 리셋 상태와 실제 방전 경로

- [RM0390 §7.4.1](https://www.st.com/st-web-ui/static/active/en/resource/technical/document/reference_manual/DM00135183.pdf#page=186)의 GPIOC_MODER 리셋값은0이며 PC2는 입력 모드다. [§13.13.3 ADC_CR2/ADON](https://www.st.com/resource/en/reference_manual/rm0390-stm32f446xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=384)의 리셋 상태는 ADC 비활성이다. 이는 유효한 전원/리셋의 논리 상태이며 VDD=0V에서 트랜지스터 상태·누설 전류의 전기적 보증은 아니다. 따라서 샘플링 중인 ADC 그림만으로 무전원 PC2의 도통을 확정하지 않는다.
- 사용자 지적대로 C3에는 **C3 양단 노드→R4→NTC→GND** 경로가 있다. NTC 정상10kΩ, C3 초기1.65V, 센서 공급이 개방되고 ADC가 부하를 주지 않는 이상 모델에서 R4+NTC=11kΩ, 시정수1.1ms, 초기 전압의1%까지 약5.07ms다. 공급 노드가 이상적으로0V에 고정되면 R3도 GND 귀환으로 작용하여 등가6kΩ·시정수0.6ms·1%까지약2.76ms다. Python으로 계산했다.
- 두 방전 예는 센서 전압 공급이 제거된 조건이다. 별도 센서 전원이 계속 켜져 있으면 C3가0V로 방전된다는 설명을 적용하지 않는다. NTC 단선과 공급 개방이 겹치면 위11kΩ 경로도 없어지며 실제 누설/부하가 필요하다. 어느 예도 MCU 무전원 안전 PASS가 아니다.
- **현재 검토 결과/추천:** NTC 여기만 STM 전원 계통을 따르는 B안을 우선 제안하고, R3 10kΩ·R4 1kΩ·C3 100nF는 분압/필터의 현 후보로 유지한다. R4를 확정된 무전원 역급전 보호의 주목적으로 설명하지 않는다. 별도 EXP의 능동 센서/CAN과 두 전원 출력을 합치지 않는다. B안 채택·CAD 변경·보호 소자 추가는 아직 하지 않았다.
- 추가 OFF 차단 소자는 확정되지 않은 내부 도통 가정만으로 선정하지 않는다. 전원 하강/점퍼 조건의 전기적 허용은 OPEN으로 남기고, 독립적으로 진행 가능한 다음 검토는 #5241 전류 출력과 R1/R2 12kΩ의 부하·ADC 획득/정착 조건이다.

## 첫 회로 읽기 — 왼쪽 온도 채널

회로도 오른쪽 위의 `J5 → R3/R4 → C3 → T_LEFT_ADC`를 먼저 본다.

```text
STM_3V3 ─ R3 10k ─┬─ R4 1k ─┬─ PC2 후보 (CN7-35)
                  │         │
             J5-1 → NTC    C3 100nF
             J5-2 ← GND     │
                  └─────────┴─ GND
```

- R3와 외부 103JT-025가 온도에 따른 저항 변화를 전압으로 바꾼다. 명목 25°C에서 두 저항이 10kΩ이면 노드 전압은 3.3V의 절반인 1.65V다.
- 온도가 올라가면 NTC 저항이 작아져 ADC 쪽 전압이 내려간다. J5는 두 선만 필요하며 NTC 자체에는 극성이 없다.
- R4와 C3는 ADC로 전달되는 빠른 변동을 줄이는 입력 필터다. 실제 시정수에는 R3와 NTC의 병렬 저항도 들어간다.
- `T_LEFT_ADC`라는 같은 이름의 net이 CN7-35와 TP5로 이어진다. 회로도에서 연결을 강조해 직접 확인한다.
- 이 초기 회로에서 NTC 단선은 높은 전압, 단락은 낮은 전압으로 나타날 수 있다. 실제 판정 임계값·초기 대기·STALE 처리는 후속 ADC 설계 사항이다.

오른쪽 온도 채널은 J6/R5/R6/C4로 같은 구조다. 전류 입력 J3/R1/C1과 J4/R2/C2는 능동 센서 출력이므로 분압 저항을 복사하지 않는다. 12kΩ 뒤 100nF는 기존 느린 추세 관측 계산 후보이며, 100nF를 센서 VIOUT에 직접 연결하지 않는다.

### 2026-10-24 전류 입력 — 측정 목표와 12kΩ/100nF 대조

**결론:** 현 R1/R2 12kΩ·C1/C2 100nF는 필터 후보로 유지하며, 정확도까지 만족한 제작값으로 확정하지 않는다. [기존 요구사항](../../15_Expansion_PCB_Requirements_2026-10-23_ko.md#측정-성능-목표-제안)의 전류 추세 관측·결과10Hz·300ms 응답·보정 후 ±max(0.20A, 읽음값 절댓값의5%)를 검토 기준으로 재사용한다. 이 수치들은 설계 제안이며 이번 계산으로 사용자 채택 또는 실측 달성으로 바뀌지 않는다. 결과10Hz는 ADC 원시 수집률이나 필터 차단 주파수가 아니다.

- 실제 연결은 `J3.3 → R1 12kΩ → I_LEFT_ADC/PC0`, ADC 노드에서 `C1 100nF → GND`다. 오른쪽도 R2/C2로 같은 구조다. 센서가 전류를 전압으로 변환하고, RC가 그 출력의 빠른 변동을 줄인다.
- [Pololu #5241](https://www.pololu.com/product/5241)의 명목 감도44mV/A·영점1.65V로 `VOUT=1.65+0.044×I`다. −10/0/+10A는1.21/1.65/2.09V다. 비례전원형 출력이 아니므로 NTC의 전원/ADC 기준 추종 논리를 그대로 적용하지 않는다.
- [최초12kΩ 선정 기록](../../14_Motor_Monitoring_Expansion_Interface_2026-10-22_ko.md#신호-회로-블록과-부속-예산)은 센서의 직접 용량 부하 최대4.7nF·GND 저항 부하 최소10kΩ를 고려한 후보였다. [Allegro Rev16 p.8](https://www.allegromicro.com/-/media/files/datasheets/acs71240-datasheet.pdf)의 두 규격을 재확인했다. 직렬12kΩ 뒤100nF는 직접100nF 부하와 다르며, 이상적인 직렬 RC 가지의 임피던스 크기는12kΩ 이상이다. 다만 저항 부하 규격을 만족한다는 사실만으로 복합 RC 부하의 출력 안정성을 보증할 수 없다. 저항 앞 케이블 용량도 따로 남는다.

측정 요구를 회로 단위로 옮기면, 명목 감도44mV/A에서 저전류 허용 오차0.20A는8.8mV다. 이는 센서·입력 회로·ADC·기준 전압·환산의 보정 후 오차를 센서 출력 전압으로 환산한 전체 기준이며 각 항목에8.8mV씩 허용한다는 뜻이 아니다. 기준3.3V/12bit의 이상적인1LSB는 `3.3/4096=0.805664mV`, 전류로18.3105mA/count이고8.8mV는약10.923count다. 이는 분해능 점검이며 완성 계측의 정확도 보증이 아니다. 정상 명목−30/−10/0/+10/+30A 출력은0.33/1.21/1.65/2.09/2.97V다. 실제 ADC 기준은 VDDA이므로3.3V는 계산 가정이고, 전원/온도/센서 편차·이상 입력 여유는 별도다.

센서 출력 저항을 무시하고 ADC 무부하·명목 R/C를 가정한 계산:

| 항목 | 계산 결과 | 해석 |
| --- | --- | --- |
| 시정수 `R×C` | 1.2ms | 필터 반응의 시간 척도 |
| 차단 주파수 `1/(2πRC)` | 132.63Hz | 이 주파수에서 진폭 약70.7%; 그 이상이 모두 사라지는 경계가 아님 |
| 입력 계단 변화의 잔여 오차1% 도달 `−ln(0.01)RC` | 5.53ms | 변화량의99%를 따라가는 시간; 절대 전류 오차 또는 전체300ms 응답 판정과 다름 |
| 19kHz 정현파 성분 진폭비 `1/√(1+(2πfRC)²)` | 0.00698, 약0.698% | 필터 앞100mV 진폭 예라면 뒤0.698mV; 실제 잡음 진폭/파형을 측정한 결과가 아님 |

**정확도 검토에서 드러난 제한:** [STM32F446 DS10693 Rev11 Table56 p.117, Figure46 p.144](https://www.st.com/resource/en/datasheet/stm32f446re.pdf)는 정상 입력 범위의 누설 ±1µA와 ADC 입력 모델을 제시한다. 이 크기의 누설을 가정하면 `12kΩ×1µA=12mV`, 전류 환산은 `12mV/(44mV/A)=0.273A`다. 저전류 구간 목표 ±0.20A의 신호 전압은 ±8.8mV다. 따라서 “안정 후 입력 전류가 작으므로 전압 강하는 무시 가능”은 이 정밀도에서 별도 검증 없이 사용할 수 없다.

이는 실물에서 항상0.273A 오차가 난다는 결론이 아니다. 일정한 오프셋은 영점 보정으로 줄일 수 있지만 전압·온도·시간에 따른 누설 변화, 보호소자 누설, ADC/기준 전압·센서 오차가 남는다. ±1µA 정격은 프로젝트 초기20~30°C에서의 실측 누설값도 아니다. 이 계산은 미보정 누설 항의 상한 검토이며, 보정 후 목표 미달 확정과 구분한다. C를 키우거나 결과를 평균내도 정상상태 DC 누설 오차 자체는 제거되지 않는다.

**다음 설계 판단:** ADC 획득 시간·채널 전환/수집률과 보정 후 오차 예산을 함께 계산한 뒤, 현 RC 유지와 입력 구동/필터 변경안을 비교한다. 저항만 줄이면 센서 출력 부하 조건도 다시 검토한다. 현재는 이 기준에 따라12kΩ의 채택을 보류하며 CAD/BOM·펌웨어는 변경하지 않았다.

**후속 실물 검증 항목:** 알려진 DC 전압을 센서 출력 대신 넣어 입력계의 영점·감도 보정 후 오차와 전압 변화 응답을 먼저 확인하고, 센서 포함 시험에서 기준 전류와 비교한다. 저전류 ±0.20A/그 이상 읽음값5%와300ms는 위 제안 기준으로 판정한다. DC 대입만으로 센서 정확도·PWM 잡음 제거·에일리어싱까지 통과 처리하지 않는다. 오늘은 Python 명목 계산과 자료 대조만 수행했다.

### 2026-10-24 ADC 획득 시간 — 내부/외부 커패시터 구분

[계산 입력·식·결과](reports/current_adc_acquisition.json). 오늘은 전류 입력의 수집 시간 후보를 계산했으며 ADC 설정/보드 측정은 수행하지 않았다. [DS10693 Rev11 Table74 p.140/식1 p.141](https://www.st.com/resource/en/datasheet/stm32f446vc.pdf)의 내부 스위치 저항 상한6kΩ·샘플/홀드 용량 상한7pF·12bit 변환 시간식을 확인했다. RE URL의 부분 조회가 실패해 같은 STM32F446xC/E 문서인 VC URL로 확인했다. 로컬 Rev10의 해당 표/식도 대조했으며 개정 전체가 같다는 결론은 아니다. 6kΩ는 보수적인 상한 입력이고3.3V에서 측정한 스위치 저항이 아니다.

`센서 → R1 12kΩ → ADC 핀/C1 100nF → 내부 샘플 스위치/RADC → 내부 CADC`의 두 커패시터를 구분한다. 내부 커패시터는 입력을 획득·보존해 변환하는 회로의 등가 모델이고 C1은 외부 필터/전하 공급원이다. [AN2834 Rev10](https://www.st.com/resource/en/application_note/an2834-how-to-get-the-best-adc-accuracy-in-stm32-microcontrollers-stmicroelectronics.pdf)의 샘플/홀드 원리와 외부 용량의 반복 전하 교환 설명을 참고했다. 내부 용량이 매번0V 또는 이전 입력 전압으로 시작한다고 단정하지 않고 전체 스케일3.3V 차이를 검토용 경계로 둔다.

**모델 A: 외부 C1을 제외한 저항·내부 용량의 획득 계산.** 이는 설명용 비교이며 실제 CAD에서 C1을 제거한 것이 아니다. 센서 출력 저항/기생성분은 무시한다. R1±1%를 가정해12.12kΩ를 쓰면 `(12.12k+6k)×7pF=0.12684µs`다. 3.3V/12bit의1LSB는0.805664mV, ST 식1의 획득 잔차 기준0.25LSB는0.201416mV다. `오차=초기차×exp(−t/τ)`에서 초기차3.3V를 이 기준까지 줄이는 유효 시간은 `τ×ln(16384)=1.23086µs`다. ST 식1은 유효 시간을 `(k−0.5)/fADC`로 계산하므로14MHz에서k>17.732가 필요하다. 이0.25LSB는 해당 동적 오차 항의 계산 기준이며 전체 전류 정확도 목표와 다르다.

| 14MHz 샘플 설정 후보 | 설정 시간 k/fADC | 식1 유효 시간 | 모델 A의0.25LSB 조건 |
| --- | --- | --- | --- |
| 3cycles | 0.2143µs | 0.1786µs | 불충족 |
| 15cycles | 1.0714µs | 1.0357µs | 불충족 |
| 28cycles | 2.0000µs | 1.9643µs | 충족 |
| 480cycles | 34.2857µs | 34.2500µs | 충족 |

**모델 B: 외부 C1이 미리 안정된 뒤 한 번 전하를 주고받는 계산.** 두 용량의 전압 차이를3.3V로 두고 그 짧은 동안 센서의 보충을 무시하면 `ΔV=3.3×7pF/(100nF+7pF)=0.230984mV≈0.2867LSB`다. 이는 외부 노드의 단순 전하 공유 변화이며 모든 내부 스위칭/최종 변환 오차의 보증 상한이 아니다. 명목 감도44mV/A로5.25mA에 대응한다.0.25LSB보다 크므로 모델 A의 충족을 실제 C1 포함 회로의0.25LSB 보증으로 옮기지 않는다. 초기−10%로90nF만 대입하면0.25665mV이며, X7R의 온도/바이어스까지 포함한 최소 유효 용량은 별도다.

외부 C1의 명목 회복 시정수는 `12k×100nF=1.2ms`다. 한 번 생긴 전압 차이의 남는 비율은1ms 후43.46%,10ms 후0.0240%다. 짧은 간격으로 같은 방향의 전하 교환이 반복되면 편차가 누적될 수 있으므로 채널당 재수집 간격을 함께 정해야 한다. 이 두 간격은 설명용 비교이며 전류 수집률을100Hz 또는1kHz로 선택한 것이 아니다. 실제 전하 부호/크기는 채널 입력과 ADC 내부 동작에 따라 달라진다.

**설정 후보/현재 결론:** 기존 PCLK2=84MHz 설정을 읽었고 `/6=14MHz`,12bit·480cycles를 계속 검토 후보로 둔다. 샘플34.29µs+SAR 변환12cycles(0.857µs)=채널당35.14µs, 같은 설정의6채널 연속 변환은210.86µs다. 트리거 지연/소프트웨어 시간 제외이며 실제 스캔 순서/수집률은 미정이다. 480cycles는 최소 필요값의 결론이 아니고, 넉넉한 획득 창을 두는 기존 후보다. 명목6채널 시간 자체는100ms 결과 주기를 크게 차지하지 않지만 필터/평균/전달까지의300ms 요구 충족 증거는 아니다.

다음은 채널별 재수집 간격·PWM/샘플링 관계·평균 지연과 보정 후 오차 예산을 함께 정해 RC 유지 또는 변경을 판단하는 것이다. 획득 시간을 늘려도 정상상태 누설1µA×12kΩ=12mV 항은 제거되지 않는다. CAD/BOM·펌웨어·빌드/플래시·실물 변경 없음.

## 오늘 노트북 작업 순서

아래 5~6시간은 이전에 잡은 전체 작업 예산의 참고표다. 현재는2단계 전체 구성을 검토하며, 각 단계의 결과를 확인한 뒤 다음 단계로 진행한다. 시간 예산을 채우기 위해 회로·배치 단계로 자동 진행하지 않는다.

| 단계 | 예산 | 마칠 결과 |
| --- | --- | --- |
| 1. 전체 기능 범위 확인 | 30분 | 센서·전압·CAN 추가 대상과 기존 IMU/제어 회로 유지 경계 확인 |
| 2. 핀·전원·커넥터 계약 | 60분 | ADC 6채널/CAN 예약, 기존 사용 핀 보존, 전원 공급·LiDAR 미결 조건 정리 |
| 3. 누락 회로 설계 검토 | 90분 | 전압 2채널·CAN 회로 후보와 필요한 모듈/부품 자료 정리 |
| 4. 센서 입력 검토 | 60분 | 기존 4채널의 정상·고장·무전원 입력과 보호 방식 검토 |
| 5. 부품·기구 배치 가능성 검토 | 60분 | 전체 기능의 공간, IMU/헤더/디버그 접근과 후보 풋프린트 대조 |
| 6. 검사·재개점 기록 | 30분 | 실제 변경 구간 검사, 미결 부품과 집에서 필요한 최소 실물 대조 목록 |

실물 정보가 필요한 항목에서 추정값을 확정하지 않는다. 다른 채널·부품 검토를 진행할 수 있다. 집에 돌아간 뒤 기존 MVP 작업을 우선 재개할 수 있으며 이 쉴드 조립은 별도 후속이다.

## 풋프린트와 형상은 아직 후보

- J1/J2: 설치된 KiCad 10.0.5의 `STM32_Nucleo-64_Morpho` 템플릿에서 패드 좌표·외곽을 가져왔다. 소켓은 설치 라이브러리의 최신 동일 형식으로 교체하고 **76개 패드 좌표와 밑면 실장**을 대조했다. 소켓 높이·접촉 길이·실물 맞춤은 미검증이다.
- 외곽은 템플릿의 윤곽이며 최종 크기 선정 결과가 아니다. 11/27에 템플릿 위치로 장착 홀 H1~H3을 반영했다. 실물 적층에서 스페이서·나사 머리 여유, RESET/USER·전원 점퍼·ST-LINK·기존 하네스 접근을 확인한다.
- R1~R6: 축형 DIN0207, 7.62mm 리드 간격을 배치 후보로 사용했다. 보유 저항의 실제 몸체·허용오차를 확인한 결과가 아니다.
- C1~C4: 구매한 Vishay의 명목 5mm 리드 피치에 맞춘 **범용 D5.0/W2.5mm 임시 외형**이다. 해당 Vishay 몸체 최대치·리드 지름과의 일치가 확인된 전용 풋프린트가 아니다.
- J3/J4: JST-XH 3핀, J5/J6: JST-XH 2핀은 배치 후보다. 소켓/하우징/크림프 품번·보유 여부·케이블 방향은 미확정이며 구매 목록이 아니다. J3/J4의 1=3V3, 2=GND, 3=VIOUT는 **쉴드 커넥터 번호**이고 Pololu 모듈 패드의 물리 순서를 뜻하지 않는다.
- TP1~TP6는 직접 프로브를 댈 패드다. 별도 금속 시험점 부품 구매를 전제로 하지 않는다.

## 제작 전 남은 설계

1. 전체 기능 범위에 맞춘 CAN·전압 2채널 회로와 전원/접속 계약. 현재 센서 부분의 검사 통과를 전체 기능 검토 완료로 간주하지 않는다.
2. ADC 입력 ESD/오접속 보호, 센서 또는 MCU가 꺼졌을 때 역급전과 누설, 단선 검출 방식.
3. #5241 carrier의 기존 디커플링과 추가 케이블/쉴드 전원 디커플링, 3.3V 가용 전류. 초기 파일에는 별도 디커플링 소자를 추가하지 않았다.
4. 전류 12kΩ 후보의 누설 오차·ADC 획득 시간·샘플링 조건. 필터 계산만으로 실측 성능을 확정하지 않는다.
5. 각 부품의 실제 몸체/리드/소켓/하우징 도면, 사용자가 가진 부품과의 대응.
6. CN7-36/38 보드 설정과 상면 점유, 소켓 높이·부품 간섭·기구 지지·케이블 당김 처리.
7. J1·J2의 1:1 정렬, J10 상부 탈착 공간, 외곽 규칙, 제조 ZIP의 외곽과 147개 홀을 확인했다. 실제 제작업체·옵션과 해당 업체의 최종 미리보기는 주문 때 대조한다. 부품 배치·배선 PDF는 같은 위치와 경로를 보여주며 외곽 이격은 위 제조 파일 검토 PDF에서 확인한다.

현재 10kΩ 저항은 보유품의 허용오차가 미확인이다. 0.1% 추가 구매를 요구하지 않는다. 입력값/온도 환산을 확정할 때 실제 사용값을 반영한다.

## 검사 재현과 근거

Ubuntu의 `/usr/bin/python3` 또는 Windows KiCad에 포함된 Python으로 [check_design.py](check_design.py)를 실행하면 현재 저장 원본에서 `reports/netlist.xml`, `reports/erc.json`, `reports/drc_unrouted.json`을 먼저 재생성한다. 이어 11/7 검토본과 부품/전체 net·핀 타입, BOM, 초기 헤더 위치를 대조하고 [현재 부품 목록](reports/design_parts.json)과 [검사 결과](reports/design_review.json)를 갱신한다. 회로도·PCB·프로젝트·심벌 원본 해시 보존을 검사한다. 검사기는 활성 네트의 패드별 구리 연결과 DRC 미배선·규칙 위반·회로도 불일치를 함께 확인한다. 실물 기구·보호·제작 승인 여부는 별도로 기록한다. 회로가 바뀌면 검토를 거쳐 비교 기준을 갱신해야 하며 자동으로 새 회로를 승인하지 않는다.

- [기존 확장 연결안](../../14_Motor_Monitoring_Expansion_Interface_2026-10-22_ko.md)
- [NTC 계산안](../../../docs/plans/2026-10-22_NTC_Temperature_Input_Design_ko.md)
- [보관 데이터시트 요약](../../../assets/datasheets/QUICK_REFERENCE_ko.md)
- [템플릿 출처·변경 범위](reports/template_provenance.json): KiCad 배포 템플릿, TiZed (2021), CC0. 설치 템플릿에서 파생된 외곽과 헤더 배치를 사용했다.
- [ERC](reports/erc.json), [DRC](reports/drc_unrouted.json), [netlist](reports/netlist.xml).

펌웨어·기존 회로·실물 배선은 이번 파일 생성으로 바뀌지 않는다. 기본 주행 MVP의 완료 판정은 기존 검증표와 실물 근거를 따른다.
