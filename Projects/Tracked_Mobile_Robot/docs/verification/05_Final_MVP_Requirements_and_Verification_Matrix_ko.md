# 최종 MVP 요구사항과 검증 매트릭스

**12/13 센서 통합**　[무구동 대조와 부분 지도](52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md)는 센서 경로의 별도 근거다. 기존 주행 판정과 새 WASD의 실물 검증은 구분한다. 아래 MVP 판정은 유지한다.

**11/27 재개점.** Gazebo GATE-02와 SIM-06 세 채널 재생을 마쳤다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 집에서는 상태 B의 60초 연속 수신과 TIM2 중단·재시작을 확인한다. [7채널 벤치 실측](50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [현재 인수인계](../handoff/CURRENT_SESSION_CONTEXT.md) [11/24 실측과 재개점](../progress/2026-11-24_progress.md)

## 현재 판정 — 2026-11-20

**T005A PASS — 모터 분리·시험한 정상 전원 구성의 공급 차단/PWM 정지/무자동 재출발 기능 범위.** [결정44 §10](44_EStop_Acceptance_Proposal_2026-11-19_ko.md)의 사용자 채택으로 수용 범위를 변경했다. 수치 rail-off/잔류 에너지·전체 전원 조합 수용은 OPEN으로 분리한다. 새 시험/빌드/플래시 없이 기존 근거를 재사용한 판정이다.

**MVP 증거 대조 · 2026-11-20:** [통합 결과46](46_MVP_Nonphysical_Closeout_2026-11-20_ko.md)에 부품/선재 식별, 퓨즈·코일·옵토 계산, 저장 ERC와 기존 시험 근거 대조를 완료했다. 현재 소스27개에 대한 검사 입력29건의 해시가 이전 검사와 일치한다. 상위9 PASS·4 PARTIAL, T004/T005A 정상 기능 PASS 유지. 남은 것은R1 전체 보호협조 수용,R2 clamp stress 근거,R3 T002/T003 기록 수용,R4 엔코더 전기적·실제 정지 증거다. 자료 부족을 시험 미수행으로 바꾸거나 같은 부품/정상 동작을 재확인하지 않는다. 사용자 결정대로 기존 선행을 모두 닫은 뒤 촬영한다. 배선 길이/길이 기반 전압강하 검토는 제외했고, 후속 열·전류·T006을 새 필수로 복원하지 않는다.

## 이전 판정 — 2026-11-19

[최신 대조43 §11](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#11-후속-사용자-소음-관측-보완과-엔코더-근거-경계): 단일 모터의 정·역회전/timeout·DISARM/각3초 구동 근거 확보. 11/19 사용자가 기존 A/B 단일 모터 정·역 정상 구동에 비정상 소음이 없었다고 확인해 REQ-MOTOR-005 기능·소음 범위는 PASS로 보완했다. 상위 MVP-005는 T005A 선행 수용 미결로 PARTIAL 유지한다. 횟수·합격선이 없는 반복 검증을 새 필수로 추가하지 않는다. 상위 9 PASS·4 PARTIAL, 다음 실제 보완은 [마감 계획 §9](../plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md#9-남은4항목을-pass로-닫기-위한-실행안)를 따른다. 후속 사용자 요청으로 K1 단자·선재 추가 구매안 비교를 재개했다(마감 계획 §9.6). 아직 주문/교체/압착 적합성 수용은 없으며 이 조사로 판정을 변경하지 않는다. 오실로스코프 현재 이용 불가와 나머지 수용 미결은 유지한다. REQ-POWER-003 전원 규칙 PASS와 기존 부하 수용 CONDITIONAL PASS도 유지한다.

[근거 대조43 §7](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#7-후속-판정--uart와-pwm-신호-요구-마감)의MVP-001/004/009 응답·PWM 신호 PASS에 이어 [§8](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#8-후속-판정--esp-단일-production-명령-경로)에서 **MVP-002 단일 production 명령 경로 PASS**를 판정했다. 상위 MUST13개 중9개PASS(각 명시 범위), 미완료4개는003/005/007/013이다. 원래 요구 문장·필수 항목은 유지하며 전력단/기계 정지 전체 수용을 해당003/005/013에서 추적한다.

기존 원본·현재 저장 C의 PC 모의 실행을 대조한 판정이며 새 실물 시험이 아니다. 전체 MVP·T-DOC-001은 미완료, T005A PARTIAL/T007 BLOCKED 유지. 아래 날짜별 이전 PARTIAL 표현은 당시 판정이며 현재 상위 표를 우선한다.

## 현재 근거 대조 — 2026-11-12

11/5 외부 계기의 짧은 공중 전류·온도 관측과 전원 분리 보고를 확보했다. [값·조건·한계](../../assets/logs/mvp_measurements/2026-11-05_external_current_temperature_air_run01/README.md). 정식 T-LOAD-001 열적 수용과 ACS71240/NTC/ADC 정량 검증을 완료한 것은 아니며 전체 MUST·T005A PARTIAL·T007 BLOCKED 판정은 유지한다. Shield CAD/ERC·학습 자료 완료를 실물 요구사항 PASS로 옮기지 않는다. 아래 날짜별 수치와 당시 미보고 상태는 원래 회차 기록이다.

## 2026-10-24 잔여 인수 항목 대조

[항목별 판정41](41_MVP_Acceptance_Disposition_2026-10-24_ko.md)에서 원래 수용 조건과 기존 근거를 대조했다. **MVP-012는 현재 로컬 README에서 구조·역할·증거·한계·다음 단계를 찾는 요구사항으로 PASS**다. 전체 증거 감사 T-DOC-001과 하드웨어 인수는 별개로 PARTIAL을 유지한다. 하위 MUST24개·최종 종료 규칙은 변경하지 않았다.

report32의 엔코더 디지털 전이·실제 A 구동 S0 근거는 이미 있으므로 미실행으로 재안내하지 않는다. 출력형식/아날로그 파형·전체 구동 잡음, 정식 T005A/T007은 기존 미완료다. 판정41 5절에서 해당 rail-off 검토의 중복 재개를 취소했다.10/17 수행/후속 제외 범위를 복원하지 않으며 T005A PARTIAL/T007 BLOCKED를 유지한다.

## 2026-10-24 시연 영상 추가

[149초 통합 시연·검증](../../assets/logs/wifi_link/2026-10-24_carpet_s0_demo_run01/README.md)을 제작했다. 사용자 새 UI 플래시/정상 보고와 탁상·카펫 주행·S0 래치/ARM 차단·복구/재주행 영상이 있다.4470프레임 디코딩·21표본 검토는 편집본 검증이며 새로운 물리 정지 지연·거리 정확도·T005A/T007 수용 PASS가 아니다. 요구사항/Test 표행의 기존 판정은 유지한다.

## 2026-10-24 운용·재현과 v5.2 관측

[운용·재현 절차](../handoff/CURRENT_MVP_OPERATION_RUNBOOK_ko.md)와 [시연 구성안](../plans/2026-10-24_MVP_Demo_Outline_ko.md)을 작성했다. 현재 배선/전원·펌웨어 기준·시작~종료/복구와 기존 Test 근거를 연결했다. 소스13개·산출물6개는10/22 해시와 일치하며 보드 readback·새 빌드/플래시·실물 시험·영상/공개는 수행하지 않았다. 당시 `MVP-012/T-DOC-001`은 미완료로 유지했으며 이후 README 항목의 판정은 위 최신 대조를 따른다.

[v5.2 세 조건 원본/비교](../../assets/logs/wifi_link/2026-10-24_handler_timing_air_forward_run01/README.md): IDLE94.801초·속도0 ACTIVE36.522초·전진49.225초, 각 해당 구간 앱 처리 최대0.6/0.6/0.8ms. 계측 누락0·자동 DISARM0인 정상 표본이며 이전 지연/UI 원인은OPEN이다. 정지과도기 오른쪽count -1의 원인도 미확정이다. 최종 IDLE/DISARMED·count53336/53856 고정7.121초 이후 전원 분리/종료 셀 전압은 미보고다.

다음은 보고서39의 기존 인수 경계 판단이다. 아래 날짜별 “다음”은 당시 계획이며 관측기 구현·설치·세 조건 시험을 다시 요구하지 않는다. 기존 요구사항/Test 표행의 상태를 변경하거나 제외 조사를 복원하지 않았다.

## 이전 관측 — 2026-10-23 귀가 후 통신3기록과 잔여 인수 대조

**IDLE74.702초·ARM 속도0 ACTIVE70.945초·공중 전진 약24.3초의 보존 구간 분석과 근거 연결을 완료했다.** 전진 중 자동 DISARM0건, 전진 TEL 최대120.9ms·제어81.8ms, 입력 해제→명령/PWM/CPS0→수동 DISARM267/seq2142829116 OK→IDLE/DISARMED를 확인했다. 정지 count25291/24968은 DISARMED TEL 이후8.256초 고정됐다. 이번 전진 기록은 버퍼 삭제0이며 앞선 속도0 기록은 초기 IDLE 이력 일부 삭제/이번 ARM~종료 구간 보존을 구분한다. 세 기록을 독립된 장시간 시험으로 합산하지 않는다.

[최신 인수 대조 보고서39](39_Home_Communication_Observation_and_MVP_Acceptance_Review_2026-10-23_ko.md)에 완료 근거·현재 조사·미재현 이력·기존 인수 경계·최종 산출물을 구분했다. 전체 MUST 판정은 그대로이며 **전체 MVP 인수는 미완료**다. 다음은 ACC-COM-01의 ESP 전송/브라우저 수신 코드 경로와 최소 관측 지점 설계다. 새 실물 시험·기존 제한200/250/300ms 완화·완료한 기능 시험 반복을 자동 지시하지 않는다. 귀가 후 전압은 새 보고가 없으며 아래5.02V는 이전 전원 조정 회차의 값이다. 최종 전원 분리/종료 셀 전압도 미보고다.

## 이전 관측 — 전원 재설정 뒤 비교와 중량

전원 재설정 후 두 보드 연결 전압5.02V, 로봇 최종 실측 중량3.25kg(사용자 보고). 새 로그153.124초/전·후진·좌우회전16개 비영 명령 구간에서 집중·버튼 유지 중 지연성 DISARM0건, TEL 최대126.3ms(비영 명령120ms), 제어 상태 최대80.1ms다. 이전 전진/좌회전 정지 근처 TEL287.9/219.2ms보다 긴 공백이 줄었지만 재부팅도 동반되어 전압 인과관계는 OPEN이다. [원본/비교/한계](../../assets/logs/wifi_link/2026-10-23_power_adjusted_drive_run01/comparison_ko.md).

마지막 정지는 window blur 경로·motion=null, DISARM1710/seq770061694 OK, IDLE·DISARMED/DISARM·요청/PWM/CPS0·count31912/37642 고정2.9초다. USB 저항 부하 관측은 약1A 공급 동작만 확인했으며 모터 전류·정확 CC·순간 강하/3.3V·열/정격 수용은 아니다. 최종 전원 분리 미보고. 기존 요구사항 판정을 새 전체 PASS로 바꾸지 않는다. 아래 이전 자동 정지/잔여 인수 경계를 유지한다.


범위 갱신일: **2026-10-23 사용자 결정**. 기존 MG540 유지, 외부 온도 검증은 후속으로 보류한다. 온도 선행 판정을 지상1m/MVP 필수에서 제외하며, 미측정을 PASS로 바꾸지 않는다. 정량 전류/전압 모니터링도 기존 후속 범위를 유지한다.

**현재 적용 범위:** `MVP-015`, `REQ-THERM-001`, `T-LOAD-001`은 `DEFERRED / NOT_RUN`, `ST-MVP-04 / TK-MVP-04-01~04`는 후속 보류다. 아래 날짜별 감사의 온도 대기/필수 표기는 당시 이력이며 이번 결정을 우선한다. 다른 요구사항의 PARTIAL/OPEN 및 기존 출력·정지·셀 알람 운영은 유지한다. 온도 미검증·장시간/정격 미수용은 최종 한계에 적는다. [결정 기록](../progress/2026-10-23_progress.md#기존-모터-유지와-온도-검증-후속-분리).
처음에는 아래 현황을 읽고, 세부 판정은 요구사항 표와 증거 링크에서 확인한다.
실행 순서와 업무 분해는 [스토리·태스크 백로그](../plans/README.md#스토리태스크-백로그)의 `ST-MVP-01~05`를 따른다. 업무 ID는 기존 Requirement/Test ID를 대체하거나 PARTIAL을 PASS로 바꾸지 않는다. 백로그 첫 감사에서 전체 적용 MUST·기존 제외 근거를 대조한다.
이전 기준일은 2026-09-05다. 당시 설명과 날짜별 측정 이력은 문서 뒤의 **과거 검증 이력**에 보존했다.

## 2026-10-23 추가 운전의 자동 정지와 연속 통신 미결

[전진 자동 정지](../../assets/logs/wifi_link/2026-10-23_forward_auto_disarm_run01/observations.json)와 [좌회전 자동 정지](../../assets/logs/wifi_link/2026-10-23_left_auto_disarm_run01/observations.json)를 추가 확인했다. 버튼/화면 포커스가 유지된 상태에서 브라우저의 전진 TEL 나이265.2ms(제한250), 좌회전 제어 상태 나이204.9ms(제한200)가 각각 정지 조건이었다. 수신 공백287.9/219.2ms 뒤 ESP 시각상 일정 간격의 프레임이 묶여 도착했다. 현재 PAGE의 관측값 PC 재현으로 경계와 DISARM 송신을 확인했다. 좌회전 PWM−200/+200은 허용값이며 출력 제한 초과가 원인이 아니다.

DISARM OK→최종 출력/CPS0과 count 고정5.7/6.3초는 확인됐다. 전진의 ESP SOURCE_TIMEOUT13과 좌회전의 MANUAL_STOP1(브라우저 자동 요청)을 구분한다. 기존 주행·거리·정지 기능 증거를 삭제하지 않되 **연속 운전 중 메시지 전달 지연과 반복 자동 정지의 원인은 OPEN**으로 추가한다. 기존91 PC 검사나 이번 보호 정지 성공으로 연속 운전 신뢰성·전체 MVP를 통과시키지 않는다. 과거 run02 수동 DISARM UI 건과 같은 원인이라고 단정하지 않는다.

다음은 기존 제한값을 유지한 전송/수신 지연 구간 조사다. MCU 변경·빌드·플래시 없음. timeout 완화나 추가 주행 반복을 요청하지 않았다. 아래 이전 감사 마감 뒤 들어온 관측이므로 최종 인수 판단에 우선 반영한다.

## 2026-10-23 리포 알람 경고음 확인 추가

사용자는 과거 경고 설정 후 셀 전압이 그 설정값 아래로 내려가 실제 경고음이 울린 것을 확인했다고 보고했다. **경고음 동작은 USER-REPORTED PASS**다. [사용자 원문과 범위](../progress/2026-10-23_progress.md#리포-알람-실제-경고-동작의-과거-관측-확인). 관측일·당시 설정/셀 전압은 미보고이며10/20의3.40V/셀을 소급 적용하지 않는다. 오늘 새 시험이나 자동 저전압 차단의 근거는 아니다.

사용자가 이어서 **주행 중 경고음이 울렸고 전원을 껐다**고 확인했다. 설정/표시 근거와 이 과거 대응 보고를 합쳐 **REQ-POWER-004/T-PWR-004는 PASS — USER-REPORTED 감독하 운영 범위**로 갱신한다. 반응시간 계측·자동 차단·모든 전원 경로의 분리나 오늘 run04 종료 전원 분리의 근거는 아니다. 반복 저전압 시험이나 과거 날짜/전압의 추가 확인은 요구하지 않는다. 전체 전원 MVP-003은 PARTIAL이며, 날짜별 이전 감사의 미확인 표기는 당시 이력으로 보존한다.

## 2026-10-23 지상 1m 결과와 잔여 인수 대조

**MVP-011 / REQ-ODO-001 / T-ODO-001: PASS — 실제/추정 거리와 오차 기록 범위.** `ST-MVP-03 / TK-MVP-03-05`의 거리 비교를 마감한다. 수용 기준은 약 1m 전진에서 실제 거리와 엔코더 추정·오차를 기록하는 것이며, 임의의 정확도 합격선은 추가하지 않았다. 분석기의 `ACCEPTED`는 로그 구간 유효성이고, 이 문서의 판정은 사용자 실측 보고와 측정 한계를 함께 검토한 결과다.

| 회차 | 실제 전진거리 mm (사용자 보고) | 좌/우 count 변화 | 평균 추정 mm | 부호 있는 오차 mm | 절대 오차 % | 채택 범위 |
| --- | --- | --- | --- | --- | --- | --- |
| [run01](../../assets/logs/wifi_link/2026-10-23_ground_1m_run01/observations.json) | 약 1000 | 11492 / 11431 | 991.566692 | 약 −8.433308 | 약 0.843331 | 유효 로그·개략 실측 기준선. 5개 전진 구간 |
| [run02](../../assets/logs/wifi_link/2026-10-23_ground_1m_run02/observations.json) | 약 1005 | 11741 / 11489 | 1004.846410 | 약 −0.153590 | — | 참고 계산만. 종료 DISARM 응답/연속 기록 누락으로 정식 분석 구간 REJECTED |
| [run03](../../assets/logs/wifi_link/2026-10-23_ground_1m_run03/encoder_analysis.json) | 1002 | 11727 / 11452 | 1002.640333 | +0.640333 | 0.063906 | ARM ACK부터 DISARM ACK·정지 TEL까지 ACCEPTED. 1개 전진 구간 |
| [run04](../../assets/logs/wifi_link/2026-10-23_ground_1m_run04/encoder_analysis.json) | 1002 | 11680 / 11460 | 1000.953333 | −1.046667 | 0.104458 | 사용자 자발적 추가 회차, ACCEPTED. 2개 전진 구간 |

- 계산은 기존 `k=1687/19500 mm/count`, `평균=(k×ΔL+k×ΔR)/2`, `오차=평균−실측`, `절대 오차%=100×|오차|/|실측|`다. 계수·gain·출력 제한을 바꾸지 않았다. 소수 자릿수는 계산 표시이며 자/기준점의 분해능·불확도가 미보고여서 sub-mm 정확도나 반복 정밀도를 입증하지 않는다. [두 회차 비교](../../assets/logs/wifi_link/2026-10-23_ground_1m_run04/repeat_comparison.json).
- run03/04는 원시 signed64 문자열·ARM/종료 seq가 보존됐고 source gap 0, drop/err 0이다. 최종 `DISARMED/DISARM`, 요청/PWM/CPS 0과 같은 count가 각각 7.5초/12.3초 유지됐다. 일반 전진 버튼으로 주행한 회차이며 자동 1m 정지 시험이 아니다.
- run01/02 오른쪽 치우침은 사용자 보고 약 20/80mm, run03 미측정, run04 미보고다. 미측정을 0으로 기록하지 않는다. 실측 궤도 중심 간격 약 233mm와 CAD 228.31681mm는 별개 근거이며 유효 skid-steer 폭 보정값이 아니다. 평균 엔코더 이동량으로 슬립·직진성·최종 자세를 수용하지 않는다.
- 초기 셀 표시 4.03/4.07/4.04V는 사용자 보고이며 합계12.14V·편차0.04V는 산술이다. 종료 셀 전압·전원 분리는 미보고다. MCU 소스/빌드/플래시는 변경하지 않았고, [10/22 로컬 이미지 대조](../../assets/logs/wifi_link/2026-10-22_firmware_identity_review/manifest.json)와 이번 ESP boot1339414435를 연결한다. 보드 실행 firmware hash readback은 없다.

### DISARM 관찰과 기록기 수정

run02에서 사용자가 DISARM 여러 번 후 방향 버튼 활성 상태를 보고했다. 원래 v5 기록기는 설치 당시 소켓만 구독했고, 후속 stop snapshot에는 새 session이 나타났다. **기존 수동 클릭의 송신·접수·응답 기록이 없으므로 그 DISARM이 성공했거나 ACK만 유실됐다고 단정하지 않는다.** 화면 전환 뒤 DISARMED/DISARM 보고도 수동 클릭 성공의 소급 근거가 아니다. [당시 검토](../../assets/logs/wifi_link/2026-10-23_ground_1m_run02/disarm_ui_review.json).

[관찰기 v5.1](../../assets/logs/wifi_link/2026-10-23_ground_distance_preparation/console_encoder_observe_1m.js)은 재접속 소켓·실제 송신·수동 클릭·focus-loss 정지를 추적한다. 원래 앱 동작/인자를 유지하며 스스로 명령을 시작하지 않는다. [PC 7개 검사](../../assets/logs/wifi_link/2026-10-23_ground_distance_preparation/observer_reconnect_check.json)는 PASS이고 실제 reconnect 시험 증거와 구분한다. [정지 상태 수동 DISARM](../../assets/logs/wifi_link/2026-10-23_disarm_stationary_run01/observations.json) 및 run03/04에서 클릭→방향 버튼 비활성→DISARM OK→IDLE/정지 TEL을 확인했다. run04의 zero CMD 1건 CANCELLED는 DISARM 우선 처리로 취소된 것으로, STM ERR나 DISARM 실패가 아니다. 이전 간헐 UI 현상의 원인/영구 해결은 **OPEN**으로 보존한다.

[추가 DISARM PC 검토](../../assets/logs/wifi_link/2026-10-23_disarm_code_audit/review.json)를 마쳤다. 기록기 없음/v5/v5.1에서 응답 지연·거부·반복 클릭·미응답·재접속 등을 넣은24검사와 기존67검사가 PASS했다. run02 첫 window blur 처리 직전에는 이미 intent=false와 IDLE/DISARMED였으므로 화면 전환이 최초 정지 원인이었다고도 단정하지 않는다. 당시 클릭/송신/연결 종료 정보는 복구할 수 없다. 현재 수정 근거는 찾지 못했으며 원인 미확정/미재현 이력을 유지한다. MCU 변경·추가 실물 시험 없이 다음 최종 인수 범위 대조로 진행한다. PC 모사 검사를 실제 브라우저 입력/렌더링 또는 원인 해결의 증거로 확대하지 않는다.

### 현재 완료 범위와 남은 판단

**기본 주행·명령 유실 정지·1m 거리 비교의 선택 기능 근거는 확보했다. 전체 MUST 최종 인수는 미완료다.** 아래는 기존 표와 오늘 증거의 대조 결과이며, 새 물리 시험 지시나 제외 항목의 재활성화가 아니다.

| 묶음 / ID | 현재 판정·근거 | 남은 처리 또는 범위 경계 |
| --- | --- | --- |
| 거리 MVP-011 / REQ-ODO-001 / T-ODO-001 | 위 run03/04로 PASS — 기록 범위 | TK-MVP-03-05 완료. 정확도/직진성 보증·계수 보정은 하지 않음. 추가 주행을 필수로 요구하지 않음 |
| 기본 주행 MVP-006/010, REQ-DRIVE-001~003 | 기존10/18 주행·10/20 UART 단절/복구와 오늘 DISARM 기능 근거 유지 | 모든 fault 조합·지상 비상정지 거리 수용으로 확대하지 않음 |
| UART/출력 MVP-001/002/004/009 | 선택 bench/주행 경로 확인, 전체 release PARTIAL 유지 | 날짜·실행 앱·로컬 이미지와 당시 증거 범위를 연결. 전체 오류 조합을 새 필수로 추가하지 않음 |
| 전원 MVP-003 / REQ-POWER-002~004 | 보드 공급·운영 규칙·BX100 설정/표시, 과거 설정값 미만에서 경고음 발생 사용자 확인 | 경고음→작업자 전원 차단 USER-REPORTED PASS(REQ-POWER-004/T-PWR-004). 전원 전체 MVP-003은 PARTIAL 유지. 반복 저전압 시험·ADC·제외 정격 조사 재개 없음 |
| 기구 REQ-MECH-002/003 | 기존 사용자 보고 PASS 유지 | 전체 T-MECH-002의 제작 identity/치수·사진 미기록은 그대로 남김 |
| 모터/엔코더 MVP-005/007, REQ-MOTOR-005, ENC-001/002 | 기능·count·정지 증거 추가, 전체 no-load/신호 수용 PARTIAL 유지 | 전류·온도는 후속. 기존 신호 파형/구동 노이즈·외부 기준 속도와 no-load 조건을 지상 로그로 소급 통과시키지 않음 |
| 물리 비상정지 MVP-013 / T-ESTOP-005A/007 | 기존 T004 PASS, 전체 T005A PARTIAL / 정식007 BLOCKED | 10/17 사용자 제외한 정격·도면 재검토는 재개하지 않음. 정식 전체 안전 수용과 현재 실행 범위의 차이는 OPEN |
| 기록/공개 MVP-012 / T-DOC-001 | 최신 수치·원본·한계·재현 경로 문서 대조 진행, PARTIAL | TK-MVP-05-03/04에서 증거/README 갱신. 05-05의 전체 인수·공개 파일/커밋 묶음은 미완료 |
| 후속 MVP-014/015, REQ-MON/THERM | DEFERRED / 온도 NOT_RUN | 장비 도착·센서/IMU·열 기준을 새 MVP 선행으로 복원하지 않음 |

`TK-MVP-05-02`는 잔여 항목별 증거 대조를 갱신했고 미해결 경계를 남겼다. `05-03/04`는 현재 확보 결과의 연결·재현 문서까지 진행했으며, 전체 인수 완료로 올리지 않는다. 다음은 위 운영 미결과 기존 제외 범위가 최종 인수 문구에 어떻게 적용되는지 항목별로 마감하는 작업이다. 구현이 없다는 이유로 완료한 거리/정지 시험을 반복하거나 모든 PARTIAL을 새로운 하드웨어 숙제로 바꾸지 않는다.

## 2026-10-21 공중 목표 거리 기능·실측 subset

10/21 공중 목표 거리5·10·15cm의 단일 회차 실측을 마감했다. 좌/우 실측은5cm=52/52mm, 10cm=102/101~102mm, 15cm=151~152/151~152mm다. 10·15cm JSON에서 목표 도달→DISARMED·요청/PWM/CPS0·drop/err0과 정지 후 count 유지를 확인했다. 20cm는 사용자 요청으로 미실시다. 현재 k=1687/19500mm/count와 출력/gain을 유지한다.

10·15cm 최종 count는 각각1187/1177, 1760/1758이며 정지 관측 이후1.8초/4.1초 유지했다. 왼쪽이 먼저 목표에 도달해 출력0을 유지하고 오른쪽이 뒤따르는 독립 차단 경로를 관측했다. 좌우 최종 이동량 일치는 주행 중 속도 동기화/지상 직진성을 뜻하지 않는다. 각 목표 단일 회차·수동 실측이며 반복 정밀도·지상1m·외부 온도/전체 수용 판정을 올리지 않는다. 기존 k/출력을 유지한다.

[10/21 실측·한계](../progress/2026-10-21_progress.md#공중-거리-실측-정리--20cm-미실시), [10cm 원본·분석](../../assets/logs/wifi_link/2026-10-21_distance_100mm_air_run01/observations.json), [15cm 원본·분석](../../assets/logs/wifi_link/2026-10-21_distance_150mm_air_run01/observations.json).20cm는 이번 합의된 실물 범위에서 제외한 미실시이며 PASS가 아니다.

## 2026-10-20 장비 대기 중 증거 대조와 남은 작업

`TK-MVP-05-02`의 문서/증거 대조를 수행했다. 아래는 10/19 감사 뒤 추가된 근거를 반영한 현재 실행 목록이다. **추가 실물 시험을 수행하거나 기존 PARTIAL을 일괄 PASS로 올리지 않았다.** 날짜별 이전 감사표는 당시 기록으로 보존한다.

| 작업 | 대조 결과 | 남은 구체 작업 / 완료 근거 |
| --- | --- | --- |
| `05-02-A` 생산 경로·실행 기준점 | 로컬 이미지 manifest의 산출물 6개 SHA256 일치. 현재 앱은 `esp32_wifi_link`; 별도 옛 bridge hook 상태와 구분. 공중 count 전후진·명령선 단절/복구 원본 4개의 SHA256도 기존 분석과 일치 | PC 대조 완료. 현재 데이터 경로와 image 근거를 함께 사용하되 MCU flash readback·전체 UART release를 했다고 기록하지 않음 |
| `05-02-B` 전원 운영·셀 알람 | 기존 전원 운영 근거에10/20 BX100 제품 식별·버튼 조작 후 셀당 경고 설정3.40V·셀 표시4.05/4.09/4.06V 추가. 합계12.20V/차0.04V는 표시값 산술 | 설정/표시 기록 완료, 실제 저전압 경고와 경고 시 정지 운영은 미검증으로 PARTIAL 유지. 조작 전 설정값으로 소급하지 않으며 과방전 유발 시험 없음 |
| `05-02-C` 기구·배선 | 10/17 체결·고정·휨 없음·접근/하부 간격에 더해10/20 사용자 ESP 복원·배선 경로 확인 완료 | 사용자 확인 범위 완료. REQ-MECH-003 USER-REPORTED PASS로 갱신. 새 사진·제작 identity/치수·절연저항 측정이나 전체 T-MECH-002 완료로 확대하지 않음 |
| `05-02-D` 엔코더 근거 | 공중 전진 delta `+2567/+2374`, 후진 delta `-2925/-2717`, 재ARM 비영 누적 보존·놓음 정지·DISARM 끝점 보존 확인. 누적 count 전달을 미구현으로 남긴 표기 정정 | 기능 subset 근거 연결 완료. 전진 종료 후 peak 대비 `-1/-5 count`의 원인은 미분리. 출력형식/파형·구동 노이즈와 외부 기준 속도 정확도는 기존 OPEN 유지; 이번 문서 대조로 원인을 결정하거나 새 측정을 지시하지 않음 |
| `05-02-E` 모터·정지·열 | 기존 네 방향/놓음/DISARM과 10/20 UART 단절·실제 정지/재연결 무동작 근거 연결. 정지 기능을 다시 미실행으로 취급하지 않음 | 열 관측은 ST-MVP-04에서 수령·기준 확정 후 수행. 지상 열 결과로 과거 단일 모터 no-load 시험의 전체 조건을 소급 충족시키지 않음. 정량 전류는 후속 유지 |
| `05-02-F` 범위와 인수 | T-LOAD-001·T-ODO-001은 미실행. 현재 README/최종 인수 자료 정합화도 미완료 | 온도·1m 결과 후 TK-MVP-05-03~05에서 최종 판정. 기존 제외 조사/정식 E-stop 전체 수용의 OPEN 경계를 보존하며 임의로 활성화·면제·PASS 처리하지 않음 |

근거:

- [실행 기준점](../../assets/logs/wifi_link/2026-10-20_acceptance_image_identity_review/manifest.json), [전진 count](../../assets/logs/wifi_link/2026-10-20_encoder_count_forward_air_run01/observations.json), [후진/재ARM count](../../assets/logs/wifi_link/2026-10-20_encoder_count_reverse_air_run01/observations.json).
- [UART 단절](../../assets/logs/wifi_link/2026-10-20_uart_tx_disconnect_timeout_air_run01/observations.json), [재연결 복구](../../assets/logs/wifi_link/2026-10-20_uart_tx_reconnect_recovery_air_run01/observations.json).
- [로직 전원 보고서25](25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md), [장착 체크리스트](../../02_Hardware_Validation/08_Adapter_Plate_Fit_Check.md), [10/17 장착 관측](../progress/2026-10-17_progress.md#g4c-장착-확인-묶음-완료).

**다음 순서:** ESP 복원·배선 경로와 BX100 설정/표시 기록을 마쳤고 사용자가 알람·로봇 주전원 분리 완료를 확인했다. 완료한 묶음을 재질문/반복하지 않는다. 장비 대기 중에는 [1m 시험 기록표](../plans/templates/distance_1m_session_template_ko.md) 등 PC 준비를 진행한다. GM-1312 수령 후 온도 조건 확정·관측 → 조건 충족 후 지상1m → 최종 인수 대조 순서는 유지한다. 실제 알람 경고 동작 등 잔여 항목 때문에 `TK-MVP-05-02` 전체는 진행 중이다.

## 2026-10-20 명령선 단절·timeout 정지와 복구

- `REQ-DRIVE-003`의 기능 범위 PASS: 기존 궤도 놓음/DISARM 정지에 더해, 양 궤도를 공중에 둔 실제 전진 중 ESP GPIO17→STM PA10 명령선 단절로 STM `DISARMED/CMD_TIMEOUT`·CMD/PWM0과 실제 정지를 확인했다. 사용자는 S0 조작 없이 정지했다고 확인했다. [단절 원본·분석](../../assets/logs/wifi_link/2026-10-20_uart_tx_disconnect_timeout_air_run01/observations.json).
- 마지막 유효 CMD seq837153199, 추정 STM 수신 시각241437ms. 마지막 비영 PWM TEL의 command_age263ms와 첫 timeout/PWM0 TEL의363ms 사이에 출력 상태가 전환됐다. 설정300ms와 부합하나 100ms TEL로 정확한 PWM 전기적 차단 시각·기계적 정지 시간을 계측한 것은 아니다. 후속 CPS0, STM drop/err0. ESP는 ACK_TIMEOUT(11)→STOP_UNCONFIRMED(16)/BLOCKED로 전환했다.
- GPIO17 재연결 후 아무 명령 없이3초간 양쪽 실제 정지 유지 사용자 확인. 수동 DISARM request111/seq837153202 OK, STM `DISARMED/DISARM`, ESP `IDLE/reason0` 복구. 보존된 복구 구간164.2초 동안 CMD/PWM/CPS0, count1959/1541 고정. [복구 원본·분석](../../assets/logs/wifi_link/2026-10-20_uart_tx_reconnect_recovery_air_run01/observations.json).
- 두 export 사이131.1초는 연속 TEL 근거가 없고 재연결 시각은 별도로 기록되지 않았다. `telemetry_dropped=4800`은 브라우저 ring의 과거 행 제거이며 STM UART drop이 아니다. 단절 원본은 별도로 보존했다. 실제 재연결 후 정지 여부는 사용자 관측과 복구 로그를 함께 근거로 삼는다.
- `ST-MVP-02`·`TK-MVP-02-01~04`는 이 기능 시험 범위 완료. 기존 저속 지상 방향/놓음/DISARM 근거와 합쳐 `T-DRIVE-001`의 해당 기능 범위를 PASS로 갱신한다. 전원/GND·역방향 TEL 연결을 유지한 한 방향 UART 단절, 공중 궤도, 기존 일반 이미지의 결과다. 전체 `MVP-009`·물리 E-stop 수용·전체 MVP·지상 fault-stop 거리·온도/1m 검증으로 확대하지 않는다.
- 시험 당시 ESP는 만능기판에서 분리해 5V/GND/GPIO17/18을 점퍼로 연결했다. [기존 이미지 대조](../../assets/logs/wifi_link/2026-10-20_acceptance_image_identity_review/manifest.json) 후 새 firmware 변경/build/flash 없이 수행했다. 마지막 TEL은 DISARMED/IDLE이다. 이후 ESP 원래 장착 복원·배선 경로와 알람·주전원 분리 완료를 사용자 보고로 확인했다.

## 2026-10-19 MVP 범위 재판단

- 실제 궤도 하중의 기본 주행·정지, 엔코더 이동량·1 m 비교와 외부 온도 관측은 이번 MVP다. 정량 전류 측정과 로봇 내장 전류/전압 모니터링은 후속이다. [마스터 플랜](../plans/00_Project_Master_Plan_To_Final_MVP_ko.md)과 [변경 기록](../progress/2026-10-19_progress.md#부하-측정의-mvp-필수-여부-재판단)을 따른다.
- `MVP-014`, `REQ-MON-001~003`, `T-MON-001~003`은 SHOULD / POST-MVP, DEFERRED다. 구매·회로·ADC/보정·TEL·웹 구현의 새 의존성으로 기존 구동 MVP 종료를 막지 않는다. 상세 후보와 후속 검증 기준은 보존한다.
- `MVP-015`, `REQ-THERM-001`, `T-LOAD-001`은 외부 GM-1312 온도와 한정된 주행 조건을 기록하는 범위로 좁힌다. 전류·전압 ADC/동시 로그를 선행 조건에서 제거했다. 온도 기록만으로 전력 여유·정격·장시간 연속 운전을 검증했다고 판정하지 않는다.
- REQ-MOTOR-005의 전류 수치 수용은 후속으로 분리하되 기능·정지·기본 열/소음 관측의 PARTIAL은 유지한다. 기존 ID·증거를 보존하고 미측정 전류나 기존 미결을 PASS로 바꾸지 않는다. 사용자가 제외한 과거 재검토도 자동 재개하지 않는다.
- IMU는 MVP 이후 첫 기본 검증이다. 전류/전압 모니터링은 별도 후속 묶음으로 진행한다.

## 2026-10-18 지상 주행 후속 판정 — 당시 범위

- **MVP-010·REQ-DRIVE-001/002 PASS:** A=왼쪽/M1/TIM3, B=오른쪽/M2/TIM5의 차량 전진 부호와 공중/저속 지상 전·후진·양방향 회전 확인. [공중 후진/회전](../../assets/logs/wifi_link/2026-10-18_g6_02_tracks_reverse_turns_run01/observations.json), [지상 회전20%](../../assets/logs/wifi_link/2026-10-18_ground_turn20_run02/observations.json), [최종 통합 주행](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json). 회전각·병진 오차를 계측한 정밀 제자리 회전 수용은 아니다.
- 현재 일반 cap150‰/순수 회전200‰, 직진 왼쪽 gain960/930. 최종 회차는 전진→좌회전→전진→우회전→후진 순서, 매 동작 사이 zero CMD/PWM·양 CPS0, 최종 DISARM374/seq3518121891 OK와 drop/err0. 사용자 방향 전환·놓음 정지 문제없음 확인. [보정 전](../../assets/logs/wifi_link/2026-10-18_ground_linear15_baseline_run01/observations.json) 대비 [보정 후](../../assets/logs/wifi_link/2026-10-18_ground_straight_trim_run01/observations.json) 오른쪽 CPS 부족분 전진4.1→2.5%, 후진7.1→4.9%; 사용자 휨 감소 확인. 정밀 속도/거리 보정은 별도다.
- **REQ-DRIVE-003·T-DRIVE-001은 PARTIAL:** 실제 궤도 DISARM/놓음 정지는 확인했으나 UART 물리 단절·명령 timeout을 현재 최종 구성의 실제 궤도 정지와 연결한 전용 회차는 아직 없다. 다른 회차의 PC/native·단일 모터 근거를 전체 fault-stop PASS로 확대하지 않는다.
- **MVP-011·REQ-ODO-001/T-ODO-001은 PLANNED:** 1m 실측 거리·엔코더 추정 거리·절대/백분율 오차가 아직 없다. 현재 Wi-Fi TEL은 CPS이며 누적 이동량을 보내지 않는다. effective sprocket/track 1회전 이동량과 기존1560 counts/output rev를 연결하는 distance-per-count 모델·누적 count 전달이 필요하다. 외부 온도 관측과 잔여 정지/거리 인수를 준비한다. 전류/전압 ADC 구현을 기다리지 않는다.
- LiPo 셀 알람 연결·셀 전압과 감독하 주행 운영은 사용자 보고로 확인했다. 알람 임계값·경고 시 정지의 전용 회차는 미기록이라 전원 요구사항 전체 판정은 유지한다. 10/19 재판단으로 관측용 ADC·자동 저전압 정지와 PID·IMU·ROS2는 post-MVP다.
- 과거 제외 합의한 항목을 이 표의 미결 표시만으로 다시 현재 작업의 진행 조건으로 삼지 않는다. 정밀 거리·최종 fault/stop·부하/열 기록·최종 문서 audit를 선택 주행 완료와 구분한다. [10/18 기록](../progress/2026-10-18_progress.md)과 [인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)를 최신 재개점으로 사용한다.

## 2026-10-17 nonzero 후속 판정 — 당시 범위

Wi-Fi nonzero core/PAGE 통합·mode0 사용자 빌드/플래시와 NZ-01~04 모터 분리 UART/DIR/PWM 시험을 완료했다. 방향 입력·놓음 zero·출력 중 DISARM·창 전환 정지/자동 재무장 방지의 선택 시나리오 PASS다. 실제 모터 부하·주행은 다음 별도 회차다. [보고서38](38_WiFi_Nonzero_Disconnected_Motor_Bench_Closeout_2026-10-17_ko.md)의 UART/DIR/PWM/정지 증거를 추가한다. 기존 전체 요구사항/전력·주행 판정을 일괄 PASS로 올리지 않는다. NZ-01~04는 해당 시나리오·관측 시간 안의 완료다.

## 현재 검증 현황

| 분야 | 확인한 범위 | 남은 범위 | 최신 근거 |
| --- | --- | --- | --- |
| Wi-Fi 상태·비구동 명령 | **W4/W5 및 UR-02 완료, AC-S01~08 선택 zero-only 시나리오 완료**: 부분 명령 폐기·ACK 유실/지연·timeout·다른 연결·reset/fault/hidden, PWM/PC7 | owner-only 등 세부 분기·RF 단절·nonzero 안전·리셋 신호 원인·전체 전력/주행 | [report37](37_Zero_Only_ACS_Bench_Closeout_2026-10-17_ko.md), [report36](36_UART_Line_Cancel_Recovery_2026-10-16_ko.md) |
| 통신·명령 처리 | 기존 UART/PAGE 시나리오, 현재 Wi-Fi mode0/hook0·count 전달, 10/20 실제 명령선 단절/정지·재연결 복구 | 전체 UART release의 범위별 증거/한계 연결. 옛 bridge hook 상태는 현재 앱 복구 미완료를 뜻하지 않음 | [보고서38](38_WiFi_Nonzero_Disconnected_Motor_Bench_Closeout_2026-10-17_ko.md), [이미지 기준점](../../assets/logs/wifi_link/2026-10-20_acceptance_image_identity_review/manifest.json), [복구 근거](../../assets/logs/wifi_link/2026-10-20_uart_tx_reconnect_recovery_air_run01/observations.json) |
| 보드 전원 | XL4015 #1 실제 두 보드 공급, #2 감지/엔코더 전원과 배터리 단독 지상 운용. 10/20 BX100 설정/셀 표시·종료 전원 분리 보고 | 과거 주행 중 실제 경고음과 작업자 전원 차단은10/23 사용자 보고로 확인(PASS — 감독하 운영). 온도·정량 전류/전압 ADC·자동 저전압은 후속; 기존 정격 OPEN은 별도 보존 | [로직 전원 시험](25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md), [10/20 마감](../progress/2026-10-20_progress.md#esp-복원배선-경로bx100-확인-마감) |
| 모터 구동 | 기존 단일 모터 시험과 10/18 양 궤도 네 방향/놓음/DISARM, 10/20 공중 timeout 실제 정지 | 기존 단일 모터/전체 fault 수용의 미확인 범위. 전류·온도는 후속 | [최종 지상 회차](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json), [공중 timeout](../../assets/logs/wifi_link/2026-10-20_uart_tx_disconnect_timeout_air_run01/observations.json) |
| 엔코더 | 영구 조정부/기존 count·CPS 증거와 10/20 누적 count 전후진·재ARM/정지 보존 | 종료 직후 소수 역count의 원인·파형/다른 부하의 노이즈, 정밀 거리·외부 기준 속도 정확도(1m 비교 기록 자체는10/23 완료) | [전진 count](../../assets/logs/wifi_link/2026-10-20_encoder_count_forward_air_run01/observations.json), [후진 count](../../assets/logs/wifi_link/2026-10-20_encoder_count_reverse_air_run01/observations.json), [조정부 검사](28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md) |
| 물리 비상정지 | T004 기존 PASS, T005A rail DMM, A 구동 중 S0/PWM/엔코더 정지 관측 | 전체 T005A 수용·release, 정식 T-ESTOP-007 시간/거리 증거 | [report32](32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md), [T005A](27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md) |
| 기구·주행 | 모터/궤도 장착·전장 고정 확인, 배터리 단독 지상 네 방향·동작 사이 정지, 1차 직진 trim. 10/20 ESP 복원·배선 경로 사용자 확인 | 10/23 지상1m 비교 완료. 전체 정밀 기구/직진성/안전 수용은 별도, 온도는 후속 | [장착 체크리스트](../../02_Hardware_Validation/08_Adapter_Plate_Fit_Check.md), [최종 통합 회차](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json) |

현재 배치는 **A=왼쪽/M1/JENC_1/TIM3, B=오른쪽/M2/JENC_2/TIM5**이며 두 모터의 동력선이 연결돼 있다.
9/30 단일 모터 시험은 섀시 분리 조건이며, 10/18 회차는 모터/궤도 장착·배터리 단독 지상 조건이다. 전체 MVP 완료와 구분한다.

전체 T005A는 실제 단발 구동 당시에도 PARTIAL이었다. 수행한 관측을 보존하되 선행 조건을 충족한 것으로 소급하지 않는다.
9/22의 all-hooks-0 복구 PASS는 당시 결과다. 별도 `esp32_uart_bridge` 소스의9/30 M2_RUN hook=1U와
정적30 PASS/1 FAIL(default-off)은 이전 모터 시험 기준선이며 해당 소스 복원은 남아 있다.
현재 production 앱은 `esp32_wifi_link`, nonzero mode0이며 두 보드 시험 hook0·배터리 단독 지상 구동을 확인했다. 별도 `esp32_uart_bridge`의 과거 hook 상태를 현재 앱 재개 조건으로 사용하지 않는다.10/10 W5 마감과 당시 USB 분리 확인은 과거 이력이며 현재 전원은 인수인계를 따른다. PC 진단과 기능 관측만으로 UART 전체 release를 PASS 처리하지 않는다.
10/1에는 새 시험 없이 9/30 관측을 [report32](32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)로 마감했다. 각 관측을 전체 수용 PASS로 확대하지 않는다.

W4/W5와 보고서35~37은 MVP-002/T-COM-002의 추가 증거다. 부분 CMD/ARM 폐기와 선택 AC-S zero-only 실물 시나리오는 완료했다. 전체 오류 분기와 일반 구동 명령 유실의 전력·기계 안전은 별도이므로
MVP-001/002 및 전체 UART release의 기존 PARTIAL 판정을 유지한다. 다른 안전·모터·주행 요구사항을 이 결과로 올리지 않는다.

## TK-MVP-05-01 감사 결과 — 2026-10-19

**업무 감사 완료, 실물 인수는 별도다.** 현재 요구사항·보고서37/38·10/17 장착/제외 결정·10/18 지상 주행 근거를 대조했다. 기존 증거로 확인된 범위, 활성 미결, 사용자 제외 조사, 후속 기능을 아래처럼 분류했다. 이 감사로 새 시험을 수행하거나 전체 MVP를 PASS로 올리지 않았다.

| 감사 항목 | 연결 범위 | 확인된 근거와 현재 판정 | 처리·연결 태스크 |
| --- | --- | --- | --- |
| AUD-01 기본 주행 | MVP-006, MVP-010, REQ-DRIVE-001~002 | [최종 지상 회차](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json)와 사용자 방향/놓음 정지 확인. 기존 선택 범위 PASS 유지 | 완료 증거 보존. 같은 조건을 다시 시작하지 않음 |
| AUD-02 UART/명령 소유권 | MVP-001~002, REQ-UART-001~006, REQ-SAFE-001~007 | [보고서37](37_Zero_Only_ACS_Bench_Closeout_2026-10-17_ko.md), [보고서38](38_WiFi_Nonzero_Disconnected_Motor_Bench_Closeout_2026-10-17_ko.md)와10/18 생산 경로 근거가 추가돼 있음. 기존 SAFE의 MCU/UART 범위 PASS 유지, UART 전체 release는 PARTIAL | TK-MVP-05-02/03에서 당시 bench와 현재 ESP production 경로의 증거를 구분·연결. 전체 오류 조합을 새 필수로 추가하지 않음. 옛 별도 esp32_uart_bridge hook1을 현재 Wi-Fi 앱의 미복구 상태로 취급하지 않음 |
| AUD-03 전원 | MVP-003, REQ-POWER-001~003 | fused/switched 경로 PASS, buck 시험 CONDITIONAL, [보고서25](25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md)의 실제 두 보드 공급 PASS와10/18 배터리 단독 구동 확인. USB 개발/standalone 분리 규칙 존재. 최종 정격·열 전체는 미수용 | TK-MVP-05-02에서 공급/전원 규칙 증거 연결과 기존 조건부의 경계를 정리. 배터리 단독·USB 개발 규칙을 전체 정격 PASS로 확대하지 않음. 제외한 정격 조사는 AUD-12와 같이 재개하지 않음 |
| AUD-04 셀 알람 운영 | REQ-POWER-004 | 알람 보유·셀 전압·감독하 주행은 확인. 셀별 경고 설정/정상 표시·경고 시 종료 운영의 기록은 미완료 | 활성 운영 미결로 TK-MVP-05-02에 연결. 다음 실제 준비에서 확인할 항목이며 과방전 유발·ADC 구현을 요구하지 않음 |
| AUD-05 기구 장착 | REQ-MECH-001~003 | 도면 PASS. [10/17 사용자 확인](../progress/2026-10-17_progress.md#g4c-장착-확인-묶음-완료)과 [fit 체크리스트](../../02_Hardware_Validation/08_Adapter_Plate_Fit_Check.md)에 자연스러운 체결·고정/휨 없음·하부 간격·USB/단자 접근성 확인 존재 | REQ-MECH-002를 USER-REPORTED PASS로 정정. REQ-MECH-003은 확인된 접근/간격 PASS와 미기록 케이블 경로를 나눠 PARTIAL로 정정. 전체 fit의 치수/제작 revision은 미기록 유지. TK-MVP-05-02에서 남은 기록만 대조 |
| AUD-06 PWM/단일 모터 | MVP-004~005, MVP-009, REQ-MOTOR-001~005 | MCU 핀 출력/방향 전환의 기존 PASS와 report31/32·10/18 실제 회전/놓음/DISARM 근거 유지. 제한 변경15%/20%의 저장본·실물 이력은10/18에 있음. 전체 fault/열 수용은 PARTIAL | TK-MVP-05-02/03에서 완료 subset 연결. 현재 명령 유실 정지는 ST-MVP-02, 열 관측은 ST-MVP-04로 보완. 이미 마친 최초10% 시험을 자동 반복하거나 정량 전류를 복원하지 않음 |
| AUD-07 최종 구성의 유실 정지 | REQ-DRIVE-003 | 현 궤도 놓음/DISARM은 확인. UART 유실·명령 timeout을 최종 이미지의 실제 궤도 정지에 연결한 전용 회차 없음 | 활성 실물 미결: TK-MVP-02-01~04. 거리 TEL 변경을 반영한 이미지가 정해진 뒤 수행 |
| AUD-08 엔코더 | MVP-007~008, REQ-ENC-001~003 | 입력 전압/조정부·1560 counts/rev·손회전 부호/독립성·CPS 경로의 기존 증거 존재. ENC-003 PASS 유지. output type/파형·powered noise 전체는 CONDITIONAL/PARTIAL | TK-MVP-05-02에서 기존 전압/부호와 미확인 신호 항목을 구분. 실제 구동 count 검토와 필요한 범위의 관찰을 계획하되 파형을 본 것으로 기록하지 않음 |
| AUD-09 거리 | MVP-011, REQ-ODO-001 | 실제1 m·추정 거리·오차 미기록. STM 누적 count는 존재하지만 생산 TEL은 CPS만 제공 | 활성 구현/실측: TK-MVP-03-01~05. 기존 누적기를 재작성하지 않고 전달/모델부터 설계 |
| AUD-10 외부 온도 | MVP-015, REQ-THERM-001 | GM-1312 선택, 구매/수령·온도 데이터 미확인 | 활성 장비/실물 미결: TK-MVP-04-01~04. 전류 ADC 없이 독립 진행 |
| AUD-11 최종 인수 자료 | MVP-012 | 소개/구성도·기존 보고서는 있으나 최종 기준점·1 m·온도·활성 미결·한계의 통합 audit 미완료 | TK-MVP-05-03~05. 새 결과가 생긴 뒤 정리하고 미결은 명시 |
| AUD-12 기존 E-stop 정밀 수용/제외 조사 | MVP-013, REQ-ESTOP-001~011, REQ-ESTOP-016~020 | T004 감지/latch/reset/PWM PASS, T005A와 A 단발 S0 관측 존재. 정식 rail-off 기준·release/정격·실모터 T-ESTOP-007 전체는 기존 PARTIAL/BLOCKED. [10/17 진행 범위 정정](../progress/2026-10-17_progress.md#진행-범위-정정과-g4c-재개)에서 해당 정격/도면 재검토를 사용자 제외 | 제외 조사 재개·새 진행 조건으로 연결하지 않음. 이를 전체 안전 요구 PASS나 E-stop 기능 우회 승인으로 바꾸지 않음. 정식 전체 안전 수용과 현재 실행 범위의 차이는 최종 인수 문서의 OPEN 경계로 보존. 코드/설계·현재 준비 작업은 계속 가능 |
| AUD-13 후속 기능 | MVP-014, REQ-MON-001~003, REQ-CTRL-001, REQ-ESTOP-012~015 | 전류/전압 ADC·정량 전류, PID, dual-rail 자동 진단은 후속 | DEFERRED 유지. 오늘 구현/구매·MVP 선행 조건에 넣지 않음 |

감사 결론:

- `TK-MVP-05-01`은 **분류·근거표 작성 완료**다. 활성 미결을 닫는 `TK-MVP-05-02`와 최종 인수는 완료하지 않았다. 새로 확인된 실물 결과가 아닌 기구 장착의 기존 사용자 보고만 표에 정합화했다.
- 명확한 신규 구현/검증 묶음은 **누적 count 전달·거리 모델, 최종 구성의 유실 정지, 외부 온도, 운영/증거 미결 정리**다. 기존 엔코더 신호 미결·케이블 경로·전원 조건부도 감사표에 남기고 누락하지 않는다.
- 현재 표의 모든 MUST가 PASS인 것은 아니다. 특히 AUD-12의 정식 전체 수용과 제외 조사 사이의 경계는 아직 OPEN이며,10/28 목표일이나 이번 감사만으로 해소되지 않는다. 사용자가 제외한 조사를 자동 복원하지 않고 최종 판정의 한계/근거로 명시한다.
- 다음 PC 작업은 `TK-MVP-03-01` 거리 모델/원시 count 계약이다. [현재 소스 대조](../../01_System_Architecture/17_Drivetrain_Kinematics_and_Odometry_Plan_ko.md#2026-10-19-거리-데이터-경로-대조)를 이어간다. 새 통전·분해·배선 변경을 시작한 기록은 없다.

## 문서 목적

이 문서는 Tracked Mobile Robot 최종 MVP의 요구사항, 설계 근거, 구현 대상, 시험 절차와 실제 증거를 한곳에서 추적하는 정본이다.

프로젝트에는 이미 UART MVP 요구사항과 검증 매트릭스가 있다. 이 문서는 그 경량 V-model 방식을 전원, 기구, 모터 출력, 엔코더와 실제 궤도 주행까지 확장한다.

이 문서는 안전 규격 인증을 주장하는 문서가 아니다. 개인 로봇 프로젝트에서 다음 연결을 빠뜨리지 않기 위한 경량 추적 문서다.

```text
Engineering Basis -> 요구사항 -> 설계/인터페이스 -> 구현 -> 시험 -> 증거 -> 판정 -> 다음 조치
```

Engineering Basis ID, 적용 수준과 과거 작업의 retrospective alignment/향후 작업의 adopted forward basis 구분은 [`03_Engineering_Basis_and_Standards_Traceability_ko.md`](../portfolio/03_Engineering_Basis_and_Standards_Traceability_ko.md)에서 관리한다. Basis ID 연결은 해당 근거가 과거 결정의 원출처였다는 주장이나 표준 전체 적합성·인증을 의미하지 않는다.

## 판정 용어

| 판정 | 의미 |
| --- | --- |
| `PASS` | 수용 기준을 실제 하드웨어 또는 지정된 산출물로 확인했고 증거가 존재함 |
| `CONDITIONAL PASS` | 현재 시험 범위는 통과했지만 최종 통합 전에 남은 조건이 있음 |
| `PARTIAL` | 요구사항 일부만 구현 또는 검증됨 |
| `PLANNED` | 요구사항과 시험 방법은 정의됐지만 아직 실행하지 않음 |
| `BLOCKED` | 외부 제작품, 부품 또는 해결해야 할 조건 때문에 실행할 수 없음 |
| `NOT TESTED` | 시험하지 않았으며 설계 또는 문서만으로 통과 처리할 수 없음 |
| `READY / NOT TESTED` | 준비물은 확보했지만 실제 시험은 아직 실행하지 않음 |
| `DEFERRED / POST-MVP` | 후속 단계로 분리한 범위. 현재 MVP 종료를 막지 않음 |

`Build Successful`, CAD 화면, 문서 작성만으로 물리 요구사항을 `PASS` 처리하지 않는다.

## V-model 대응

```text
최종 MVP 목표·사용자 요구                 <-> 최종 시스템 인수시험
  시스템 요구사항                         <-> 주행·안전 시스템 검증
    아키텍처와 인터페이스 설계             <-> 보드·전력·구동계 통합시험
      핀·회로·펌웨어·기구 상세설계         <-> 단위·신호·치수 시험
                       구현
```

왼쪽에서 정의한 모든 `MUST` 요구사항은 오른쪽의 시험과 증거가 연결되어야 최종 MVP를 종료할 수 있다.

## 시스템 경계

최종 MVP에 포함한다.

- 3S LiPo, 퓨즈, 메인 스위치와 검증된 5 V buck rail
- NUCLEO-F446RE 하위 제어기
- ESP32-S3 production command source; optional PC control is an upstream client through ESP32
- MDD10A dual-channel motor driver
- 좌우 엔코더 DC motor와 궤도 섀시
- UART command, ACK/ERR와 telemetry
- 저속 전진, 후진, 제자리 회전과 1 m 측정 시험
- 어댑터 플레이트를 포함한 안전한 기구·전장 장착
- 외부 GM-1312 온도 관측은 10/23 결정으로 후속 보류하며 이번 MVP의 필수 완료 조건에서 제외

최종 MVP 종료를 막지 않는 후속 범위:

- MVP-014 전류·전압 ADC와 UART/ESP/브라우저 모니터링, 정량 전기 부하 분석

- BNO08x IMU 통합 — MVP 완료 직후 첫 확장
- closed-loop PID 속도 제어 고도화
- FreeRTOS 전환
- CAN command/telemetry
- HAL-to-LL 전환
- ROS 2, LiDAR, SLAM과 Nav2
- 온보드 온도 감시, 자동 저전압/과전류 정지, 이중 rail 자동 진단과 장시간 내구성 보증

## 최상위 인수 기준

| ID | 수용 기준 | 우선순위 | 현재 상태 | 확인한 범위와 남은 작업 |
| --- | --- | --- | --- | --- |
| `MVP-001` | STM32가 UART command를 수신하고 ACK/ERR/TEL을 반환한다. | MUST | `PASS — 정의된 UART 응답/소프트웨어 텔레메트리 범위` | REQ-UART001~006 대조 완료. 기존001~005 PASS와 P04B/T004 reset·복원 근거를 연결. 출력실패 cache0는 현재 소스/PC 실행 근거, target 고장 주입 아님. 전체 release 추적성/전력·기계 수용은 별도. [대조43 §7](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#7-후속-판정--uart와-pwm-신호-요구-마감) |
| `MVP-002` | ESP32가 유일한 production command ingress로 동작하고, optional PC control은 ESP32 upstream client로만 연결돼야 한다. | MUST | `PASS — 현재 단일 production 명령 경로/ADR-015 범위` | STM huart1 단일 RX·타UART콜백 제외·USART2 진단TX, PC browser→ESP /ws→executor→UART1을 실제 소스와NZ/주행 근거로 연결. 현재ESP main은10/24 UI검사 후 해시와 일치. 전체 오류 조합/보안·독립image readback 주장은 아님. [대조43 §8](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#8-후속-판정--esp-단일-production-명령-경로) |
| `MVP-003` | 전원 경로와 MDD10A가 단계적으로 안전 검증된다. | MUST | `PARTIAL` | 전원 연결 규칙·셀 알람 운영 PASS, 기존 buck 부하 수용 CONDITIONAL.11/20 T005A 정상 기능 PASS. 전체 전력 경로/사용 부하 수용은 별도. [결정44 §10](44_EStop_Acceptance_Proposal_2026-11-19_ko.md). ADC/정식 열 검증은 후속 |
| `MVP-004` | STM32가 좌우 MDD10A용 PWM/DIR 신호를 안전 규칙에 맞게 생성한다. | MUST | `PASS — PWM/DIR 신호 생성·검증된 MDD 논리입력 범위` | routing·최종19kHz·방향 변경 전후zero·후속 방향 매핑/현재 제한 출력 경로 확인. 전력/기계 부하 전체는003/005/013에서 유지. [대조43 §7](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#7-후속-판정--uart와-pwm-신호-요구-마감) |
| `MVP-005` | 한쪽 모터를 lifted/no-load 저 duty 조건에서 안전하게 구동한다. | MUST | `PARTIAL` | A/B 정·역·timeout, A active DISARM, A/B3초/정지 및 비정상 소음 없음 근거 확보.11/20 T005A 정상 기능 PASS로 해당 선행 해소. 원래 T-MOTOR-003의 나머지 선행/전체 수용은 유지. 같은 기능·기준 없는 반복 시험 추가 없음 |
| `MVP-006` | 좌우 모터를 개별 제어하고 방향·채널 mapping을 확인한다. | MUST | `PASS` | 기존 개별 모터 시험과 10/18 공중/지상 네 방향·CPS 부호·사용자 관측을 연결. A=left/M1, B=right/M2; 정밀 회전/속도 정확도는 별도 |
| `MVP-007` | 좌우 엔코더 A/B를 안전한 전압으로 입력하고 signed count를 얻는다. | MUST | `PARTIAL` | 영구 조정부·실제 입력 전압·손회전 부호·단발 구동 CPS 확인. 파형·출력형식·구동 중 노이즈 검증 남음 |
| `MVP-008` | TEL에 좌우 count 또는 speed estimate가 포함된다. | MUST | `PASS` | 100 ms CPS와10/20 signed 누적 count·측정 시각/ARM 구간의 STM→ESP→브라우저 전달 확인. 절대 속도·지상 거리 정확도는 별도 |
| `MVP-009` | boot/reset/DISARM/timeout/fault에서 실제 motor PWM output이 0이 된다. | MUST | `PASS — 지정 상태의 실제 PWM 신호0 범위` | MCU/MDD 논리입력의 boot/reset/DISARM/timeout/software fault·T004 감지 fault 실제 캡처.10/20 실구동 정지는 보조 근거. 전체 기계 정지시간/에너지 차단은013/T007에 남음. [대조43 §7](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#7-후속-판정--uart와-pwm-신호-요구-마감) |
| `MVP-010` | 궤도 섀시가 저속 전진, 후진과 제자리 회전을 수행한다. | MUST | `PASS` | 10/18 배터리 단독 저속 지상 전·후진·양방향 회전과 최종 통합 주행, 사용자 방향·놓음 정지 확인. 회전각/병진 오차의 정밀 계측은 별도 |
| `MVP-011` | 1 m 직진에서 실제 거리와 엔코더 추정 거리의 오차를 기록한다. | MUST | `PASS — 기록 범위` | 10/23 run03/04: 사용자 실측1002mm, 평균1002.640333/1000.953333mm, 오차+0.640333/−1.046667mm. 원본/측정 한계는 위 결과 참조 |
| `MVP-012` | README에서 구조, 사용자 역할, 검증 증거, 한계와 다음 단계를 찾을 수 있다. | MUST | `PASS — 현재 로컬 README 정보 요구사항 범위` | [판정41](41_MVP_Acceptance_Disposition_2026-10-24_ko.md#1-readme-요구사항과-전체-증거-감사-분리)의5항목 대조. 전체 증거 감사 T-DOC-001·새 영상/최종 공개·전체 MVP 인수는 별도 미완료 |
| `MVP-013` | MCU/software와 독립적인 Physical E-stop이 motor energy를 차단하고 release 후에도 explicit reset과 new ARM 전까지 재시작을 막는다. | MUST | `PARTIAL` | T004 PASS,11/20 T005A 정상 기능 한정 PASS. 수치 잔류/전체 역급전 수용은 OPEN. T007 정량 정지 목표는 속도≤0.10m/s에서 정지≤1.0초/잔여 이동≤0.10m, 실측 미완료. [결정44 §10](44_EStop_Acceptance_Proposal_2026-11-19_ko.md). FM-014 단일고장 내성은 후속 |
| `MVP-014` | 구동계 입력 전류·주전원 전압을 ADC로 수집·보정하고, 시각/유효성과 함께 브라우저에 표시·로그로 저장한다. | SHOULD / POST-MVP | `DEFERRED` | PC0/PA4 후보와 REQ-MON/T-MON 기준 보존. 이번 MVP의 선행 조건 아님 |
| `MVP-015` | 선언한 주행 조건에서 GM-1312로 위치별 온도·상승량·이상 여부를 기록한다. | POST-MVP | `DEFERRED / NOT_RUN` | 10/23 사용자 결정으로 후속 보류. REQ-THERM-001/T-LOAD-001, 온도 미검증을 명시하며 열 적합 PASS로 간주하지 않음 |

`MVP-003`에는 2026-07-26 battery 12.36 V/MDD10A input 12.35 V의 모터 미연결 검사,
2026-08-16 보드 power/back-power 검사와 9/8 두 보드 실제 공급 시험이 포함된다. 각 전원 구성은 시험 보고서에서 구분한다.

`MVP-009`의 모터 분리 범위에는 final perfboard CH1/CH2 19.049/19.058 kHz·약 10% PWM,
방향 변경 전후 약 2 ms zero 구간, active DISARM의 MCU-pin 첫 기준값 23.50 µs, 300/500 ms timeout과 fault/reset 검사가 포함된다.
최초 reset 부동 HIGH 실패와 Rev B 영구 10 kΩ 풀다운의 재검증 이력을 보존한다.
9/22에는 실제 감지 경로의 PWM 차단·latch/reset을 확인했다([T004 시험](26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)).
9/28~29의 모터 회전·timeout 후 정지 관측은 [단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)에서 추가했다.
이때 TEL의 PWM은 소프트웨어 적용값이며, 모든 안전 조건의 MDD 출력 파형·구동 중 S0 정지를 확인한 것은 아니다.

과거 P-03/P-04의 개별 수치·static 검사 개수·당시 미완료 조건은 뒤의 **과거 검증 이력**에서 확인한다.
최신 판정과 과거 시험 당시의 상태를 섞지 않는다.

## 하위 요구사항

### 통신과 command safety

기존 요구사항 ID와 수용 기준은 [`01_UART_MVP_Requirements_ko.md`](01_UART_MVP_Requirements_ko.md)를 정본으로 유지한다.

| 범위 | 요구사항 | 상태 | 근거 |
| --- | --- | --- | --- |
| UART | `REQ-UART-001` ~ `REQ-UART-006` | `PASS — 정의된 UART 응답/소프트웨어 텔레메트리 범위` | [UART 검증표02](02_UART_MVP_Verification_Matrix_ko.md)와 [대조43 §7](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#7-후속-판정--uart와-pwm-신호-요구-마감). 기존001~005 PASS,006의 reset/안전 복원은 report26 T004로 닫음. 전체 release artifact/setup 추적성과 전력/기계 수용은 별도 |
| Command safety | `REQ-SAFE-001` ~ `REQ-SAFE-007` | `PASS — required UART + MCU control-net scope` | P-03A/P-03B source/static/full-build와 300 ms target subvector에 이어 report 21의 canonical 500 ms same-run timeout-to-`DISARMED`, CMD-only 거부, ARM-only old-command 미복원과 fresh ARM/CMD recovery PASS. Transport anti-replay와 exhaustive timeout sweep은 별도 요구/확장 범위 |
| ESP32 bridge / 현재 Wi-Fi 앱 | 동일 UART rule set을 ESP32 command source에서도 만족 | `PASS — 정의된 UART 계약/단일 production 경로 범위` | 기존 bridge의응답/parser·timeout 근거와현행esp32_wifi_link의report37/38 정상모드·브라우저nonzero·10/20 유실/복구를 연결. 현재소스의huart1 단일RX·ESP typed request/owner/시퀀스 처리와원본으로MVP-002 수용. 전체release 추적성/모든오류조합/전력·기계 수용은 별도. [대조43 §8](43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#8-후속-판정--esp-단일-production-명령-경로) |

[T004 시험](26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)의 reset 거절·승인과 당시 안전 이미지 복구를 더 이상 '미실행'으로 안내하지 않는다.
다만 이 결과가 P-04A 당시 빠졌던 same-run reverse/asymmetric 파형, reset marker 전기 계측,
각 시험 이미지·실물 구성의 완전한 추적성을 모두 채운 것은 아니다.
[단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)의 단일 채널 ±PWM TEL 역시 과거 시험의 원본 파형이나 바이너리를 소급 대체하지 않는다.

`T-BRIDGE-007` required UART runtime behavior는 [wrong-ACK raw log](../../assets/logs/esp32_uart_bridge/2026-08-04_response_gated_startup_wrong_disarm_ack_type_rejection_pass.txt)에서 PASS다. Matching DISARM seq의 `ACK,type=ARM`은 gate를 열지 않았고, 500 ms 뒤 같은 DISARM seq를 재시도해 exact `ACK,type=DISARM`과 다음-seq PONG 뒤에만 READY가 됐다.

### 전원

| ID | 요구사항과 수용 기준 | 우선순위 | 상태 |
| --- | --- | --- | --- |
| `REQ-POWER-001` | 3S LiPo 양극 경로가 fuse와 DC main switch를 통과하고, switch OFF에서 부하측 0 V, ON에서 정상 극성 전압이어야 한다. | MUST | `PASS` |
| `REQ-POWER-002` | XL4015 두 개는 5 V no-load 조정 후 약 1 A 5분을 유지하고, 약 1.8 A 3분 시험 결과와 전압 강하를 기록해야 한다. | MUST | `CONDITIONAL PASS` |
| `REQ-POWER-003` | USB와 buck 동시 연결 시 back-powering을 방지하는 보드별 전원 연결 규칙을 확정해야 한다. | MUST | `PASS — 현재 보드 전원 연결 규칙/시험 구성 범위`. USB/buck 동시 공급 금지·개발 시 두2P 분리·단독 USB 시 UART 분리·standalone USB 제거. 8/16·9/8 실제 시험/현행 운용 절차와 대조 |
| `REQ-POWER-004` | MVP 주행 시험은 셀별 LiPo 알람과 작업자 감독하에 수행한다. 사용 장치의 경고 설정을 기록하고, 경고 시 즉시 수동 정지·시험 종료한다. 관측 ADC는 후속 REQ-MON에서 검증하며 자동 저전압 정지는 후속이다. | MUST (시험 운영 조건) | `PASS — USER-REPORTED 감독하 운영 범위. 설정/표시·기존 주행 근거, 과거 주행 중 설정값 미만 경고음→작업자 전원 차단을10/23 확인. 반응시간 계측·자동 차단 수용 아님` |

10/17의 셀 알람·수동 정지 운영을 유지한다. 10/19 재판단으로 관측용 ADC도 post-MVP다. 알람 보유만으로 경고 동작을 PASS 처리하지 않으며 과방전 유발 시험·자동 보호 구현을 MVP에 추가하지 않는다.

`REQ-POWER-002`의 무부하 조정·약1A 5분·약1.8A 3분 시험은 두 개 모두 수행·기록됐다. [buck 원장](../../02_Hardware_Validation/02_Buck_Converter_Calibration_Log.md)의 #1 고부하 단자4.88V와 #2 지속 고부하 USB측4.73V를 구분한다. 발열 보고 대상은 #1 시험의 전자부하 발생기이며 buck 과열로 단정하지 않는다. USB 경로 강하와 현재 사용 부하에 대한 전체 수용이 미결이어서 기존 CONDITIONAL PASS를 유지한다. 같은 시험을 미실행이라고 하거나 자동 반복하지 않는다.
이후 실제 보드·배선 경로는 [로직 전원 시험](25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md)에서 검증했다. 두 보드 동시 공급에서 OUT 4.95 V,
NUC E5V 4.94 V/3V3 3.30 V, ESP 5V 4.95 V/3V3 3.27 V였고, 개별 공급·전원 제거 검사도 통과했다.
따라서 실제 보드 전원을 모두 미검증이라고 표현하지 않는다. 다만 전류·분기 전압 강하·온도와
최종 connector/wire load release, 모터 부하 조건은 남아 있어 CONDITIONAL PASS를 유지한다.

`REQ-POWER-003`의 현재 규칙은 USB 개발 시 #1 보드용 2P 두 개를 분리하고, standalone 시 USB를 제거하는 방식이다. 단독 USB 공급 시에는 무전원 보드로 향하는 UART도 분리한다. 이 규칙은 확정·검증돼 있으므로 PASS다. 최종 하네스 전체의 정격·부하와 K1 뒤 전력단 역급전 미결을 이 규칙의 미확정으로 중복 기록하지 않는다. 상위 MVP-003/T005A의 해당 미결은 유지한다.

### 기구 통합

| ID | 요구사항과 수용 기준 | 우선순위 | 상태 |
| --- | --- | --- | --- |
| `REQ-MECH-001` | Rev A 도면은 셰시 홀 패턴과 1:1로 일치하고 제조 파일의 형상 배율이 유지되어야 한다. | MUST | `PASS` |
| `REQ-MECH-002` | 제작품은 억지 가공이나 휨 없이 셰시에 체결되고, 만능기판·XL4015 x2·MDD10A가 장착돼야 한다. | MUST | `PASS — 10/17 사용자 가조립/고정·휨 없음 확인; 치수/revision 식별 수용과 구분` |
| `REQ-MECH-003` | USB, 단자대와 공구 접근이 가능하고 기판 하부·금속부 사이 절연 간격과 케이블 경로가 확보돼야 한다. | MUST | `PASS — USER-REPORTED: 10/17 접근·하부 간격/접촉 없음 +10/20 ESP 복원·배선 경로 확인. 전체 fit/절연저항 계측 아님` |

`REQ-MECH-002`와 `REQ-MECH-003`은 실제 장착·접근/간격·배선 경로의 사용자 보고 범위로 수용했다.
제작품 physical identity, 실측 치수와 조립 사진의 전체 대조는 미완료이며 T-MECH-002 PARTIAL을 유지한다. A4 종이 대조 결과로 이 미기록을 대체하지 않는다.

### 모터 출력과 안전

| ID | 요구사항과 수용 기준 | 우선순위 | 상태 |
| --- | --- | --- | --- |
| `REQ-MOTOR-001` | STM32는 MDD10A channel 1/2별 PWM과 DIR을 생성하고 MCU-to-driver routing을 문서화해야 한다. | MUST | `PASS` |
| `REQ-MOTOR-002` | boot/reset/DISARM/timeout/fault에서 실제 PWM 핀은 0이어야 한다. | MUST | `PASS — motor-disconnected MCU-pin scope` |
| `REQ-MOTOR-003` | 방향 변경은 `PWM 0 -> DIR 변경 -> PWM 재개` 순서로만 수행해야 한다. | MUST | `PASS` |
| `REQ-MOTOR-004` | 첫 logic/no-load 시험은 5~10% 저 duty 제한으로 시작하고, 제한 해제 조건을 기록해야 한다. | MUST | `CONDITIONAL PASS` |
| `REQ-MOTOR-005` | 한쪽 모터 no-load의 전진·후진, timeout/DISARM stop과 소음 관측을 충족한다. 전류 수치/정량 부하는10/19 후속 REQ-MON으로, 기본 열 관측은10/23 사용자 결정으로 후속 REQ-THERM으로 분리한다. | MUST | `PASS — 기존 기능·사용자 소음 관측 범위` — A/B 정·역·timeout、A active DISARM、A/B3초 후 DISARM·정지 근거와11/19 사용자 비정상 소음 없음 보고 확보. T005A 선행은11/20 정상 기능 범위 PASS. 상위 MVP-005/T-MOTOR-003의 나머지 수용은 별도. 새 실물 시험/정량 dB·부하 정격 수용은 아님 |

command 변수 zero와 실제 PWM pin zero는 별도 검증 항목이다.

- `REQ-MOTOR-001 PASS`: `PB6/TIM4_CH1 -> PWM1`, `PC8 -> DIR1`, `PB7/TIM4_CH2 -> PWM2`, `PC9 -> DIR2` routing과 MDD10A A/B LED 반응을 확인했다.
  현재 배치는 A=left/M1/TIM3, B=right/M2/TIM5이며 두 동력선 모두 연결됐다. [단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)에서
  B/M2는 오른쪽 DIR 보정 후 실제 전진·후진을 확인했다. A/M1 양수 실제 전진도 [report32](32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)에서 확인했다.
- `REQ-MOTOR-002 PASS — motor-disconnected MDD10A-input scope`: 2026-08-04 active DISARM은 UART RX frame end부터 두 PWM last-active-edge까지 `23.50 us`였고, 2026-08-12에는 300 ms timeout shutdown, software fault의 다음 PWM pulse 억제와 reset 전 latch를 확인했다. 외부 reset 시 네 motor input이 부동 HIGH가 되는 최초 시험은 FAIL로 보존한다. 이후 각 신호의 외부 10 kΩ pull-down 재시험과 Rev B 영구 만능기판의 continuity·power-up·NRST·hook-0 final capture에서 all-LOW를 확인했다. 이 당시 PASS는 모터 분리 입력 범위다. 이후 T004와 report 31의 추가 관측, 남은 실제 출력·정지는 상위 `MVP-009`와 `T-MOTOR-003`에서 추적한다.
- `REQ-MOTOR-003 PASS`: 현재 코드는 `PWM 0 -> 최소 1 ms PWM-zero settle -> DIR -> 최소 1 ms post-DIR settle -> PWM` 순서다. 2026-08-03 actual capture에서 CH1 pre/post `1.994/2.03875 ms`, CH2 pre/post `1.54725/~2.040 ms`로 모두 최소 1 ms를 만족했다.
- `REQ-MOTOR-004 CONDITIONAL PASS`: 2026-08-03의 20.1005 kHz/약 10.05%는 historical
  baseline이다. Vendor `5~20 kHz` 상한 margin을 위해 nominal 19 kHz로 변경했고,
  2026-08-18 final perfboard에서 CH1/CH2 19.049/19.058 kHz와 약 10% duty를 확인했다.
  시험 뒤 모든 controlled hook `0U`, contract `15/15`, STM32 build/flash/run과 B1 no-output,
  5 s D0~D3 HIGH sample/transition 0을 확인했다. 실제 motor 단계의 잔여 수용은 전체 no-load/제한 해제 범위에서 추적한다.
  정량 전류·온도는10/19·10/23 결정으로 후속이며 현재 선행 gate가 아니다.

### Physical E-stop

설계 정본은 [`../../01_System_Architecture/21_Physical_EStop_Architecture_ko.md`](../../01_System_Architecture/21_Physical_EStop_Architecture_ko.md)와
[`../../01_System_Architecture/25_Physical_EStop_RevB_Circuit_Architecture_ko.md`](../../01_System_Architecture/25_Physical_EStop_RevB_Circuit_Architecture_ko.md),
요구사항과 단계별 시험 정본은
[`06_Physical_EStop_Requirements_and_Verification_Plan_ko.md`](06_Physical_EStop_Requirements_and_Verification_Plan_ko.md)다.

| ID | 요구사항과 수용 기준 | 우선순위 | 상태 |
| --- | --- | --- | --- |
| `REQ-ESTOP-001~004` | Mechanical-latching actuator의 독립 NC control/sense와 정격에 맞는 K1이 MCU와 독립적으로 motor-energy feed를 차단해야 한다. | MUST | `PARTIAL/BLOCKED` — 6P truth table·K1 제어·무부하 접점 기능과 report 27/30의 MDD rail DMM 관측 완료. rail-off 수용 기준·단자 정격 release·부하/열 시험 미완료 |
| `REQ-ESTOP-005~008` | 독립 auxiliary NC sense, software latch, boot-safe와 explicit-reset/no-auto-restart를 만족해야 한다. | MUST | `PARTIAL` — report 26 T004 PASS. Report 27/30에 S0 해제/S2 미조작 rail 관측 추가. K1/MDD 결합 no-auto-restart 전체 수용은 미완료 |
| `REQ-ESTOP-009` | MVP에서 sense/PWM, direct rail-off와 mechanical stop evidence를 분리해 기록해야 한다. 정밀 동기 transient 계측은 post-MVP다. | MUST | `PARTIAL` — sense/PWM와 rail DMM 증거를 분리 보존. [report32](32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)의 A S0/PWM/엔코더 관측 추가; 정식 T-ESTOP-007 수용은 BLOCKED |
| `REQ-ESTOP-010` | E-stop asserted/latch/reset-reject 상태를 log 또는 telemetry에서 식별할 수 있어야 한다. | SHOULD | `PARTIAL` — report 26 same-run ACTIVE→LATCHED→RESET·RESET ERR/ACK 확인. K1 rail/discrepancy state 범위는 OPEN |
| `REQ-ESTOP-011`, `016` | Three-wire manual re-enable과 정격에 맞는 coil suppression이 functional K1 drop-out을 방해하지 않아야 한다. | MUST | `PARTIAL/BLOCKED` — K1/K2 P6KE·healthy-S2 pickup/self-hold/dropout/no-restart 기능과 rail DMM 관측 완료. clamp transient/release timing·전체 rail-off 판정 미완료; FM-ESTOP-014는 post-MVP |
| `REQ-ESTOP-012~015` | PA4/PB0 dual-rail ADC, discrepancy/plausibility fault와 welded-contact automatic diagnostic을 구현한다. | SHOULD / POST-MVP | `DEFERRED` |
| `REQ-ESTOP-017~020` | Back-power 방지, harness 식별, 안전한 시험환경과 완전한 evidence record를 만족해야 한다. | MUST | `PARTIAL/BLOCKED` — report 26/27의 capture/UART/hash·rail/back-power 관측 보존. Tool/connector/wire release와 실제 모터 수용, 완전한 증거 연결은 미완료 |

[T004 시험](26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)은 실제 S0-B/VO617A/PC7과 PWM의 감지·latch·reset 경로 PASS다.
[T005A 시험](27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md)은 K1→MDD 입력을 연결한 run01~06과 DMM 값을 보존하지만 전체 T005A는 PARTIAL이다.
[실제 엔코더·전력단 검사](30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)의 추가 전력단 관측도 이 판정을 바꾸지 않는다.
[10/17 추가 관측](../progress/2026-10-17_progress.md#후속-t-estop-005a-전압-관측-마감)은 모터 4선·MDD 제어 5핀 분리/B+ 복원 조건의 사용자 DMM 보고다. S2 후 12.03V, S0 후 5초 1.43V/30초 0.58V, S1 재투입/S2 미조작 후 MDD 0.46V·Bar 12.03V를 보존한다. 해당 측정에서 수동 재투입·전압 하강·낮은 전압 유지를 관측했으며 전체 T005A PARTIAL을 유지한다.
V_RAIL_OFF_MAX와 판정 시점, 단자·배선 적합성은 남아 있다. 구동 중 A의 S0/PWM/엔코더 관측은 [report32](32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)에 있으며, 정식 T-ESTOP-007 수용 완료와 구분한다. 정밀 파형/시간 특성 T006은 post-MVP이고, 전체 T005A 미결을 무전원 장착·설계·소프트웨어까지 막는 조건으로 적용하지 않는다.

`FM-ESTOP-014`의 S2 stuck-closed/6P pair-short 단일고장 내성은 `T-ESTOP-005B`로 후속 분리했다.
현재 회로의 잔여 위험으로 계속 기록한다. 정상 S2 조건의 MVP 검증을 single-fault-tolerant 또는 산업 안전 적합성으로 확대하지 않는다.
7~9월 초기 부품·압착·제어 경로의 측정과 당시 소프트웨어 상태는 뒤의 이력에 보존했다.

### 엔코더와 telemetry

| ID | 요구사항과 수용 기준 | 우선순위 | 상태 |
| --- | --- | --- | --- |
| `REQ-ENC-001` | STM32 연결 전에 encoder 전원, A/B high voltage와 output type을 측정해 3.3 V input 안전성을 판정해야 한다. | MUST | `CONDITIONAL PASS` |
| `REQ-ENC-002` | 좌우 encoder를 timer encoder mode로 읽고 방향에 따라 signed count가 일관돼야 한다. | MUST | `PARTIAL` |
| `REQ-ENC-003` | 일정 주기 count delta를 CPS 또는 wheel speed로 변환해 TEL에 포함해야 한다. | MUST | `PASS` |

- `REQ-ENC-001 CONDITIONAL PASS`: 영구 회로는 네 채널 각각 1 kΩ 직렬 + MCU 측 15 kΩ 풀다운이다. [엔코더 조정부 검사](28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md)에서 납땜·저항 8곳·전원 6검사와 두 JENC +5.05 V를 확인했다.
  [실제 엔코더·전력단 검사](30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)에는 STM을 분리한 실제 입력 LOW 0 V/HIGH 약 2.86 V와 회전 중 DMM 평균 약 1.4 V가 있다.
  RAW 약 0/5 V를 직접 MCU에 넣어도 된다는 뜻은 아니다. 과거 임시 회로의 HIGH 3.06~3.07 V와 새 영구 경로의 값을 구분한다.
  출력형식과 아날로그 pulse shape·전체 구동 노이즈 수용은 미완료다. report32에는 A/B3초의 디지털 전이1432/1384개·역방향/동시2비트 전이0/0과 약20초 정지 고정 근거가 있다. 이를 아날로그 전압·출력형식 검증으로 확대하지 않는다.
- `REQ-ENC-002 PARTIAL`: 기존 TIM3/TIM5 독립 count·modular delta·wrap-safe 누적과 50회전 보정 1559.96~1560.02 counts/output rev를 유지한다. [좌우 배치·손회전 검사](29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md)의 현재 A=left/TIM3, B=right/TIM5에서 손회전 전진 양수·후진 음수·다른 채널 0을 확인했다.
  [단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)은 실제 단발 구동의 CPS 부호·0 복귀를 추가한다. 일부 종료 직후 반대 부호 샘플의 원인은 미확정이며 waveform/filter·powered-motor noise 전체 검증은 남아 있다.
  10/20 [공중 전진](../../assets/logs/wifi_link/2026-10-20_encoder_count_forward_air_run01/observations.json)은 `0/0→2567/2374`, [후진](../../assets/logs/wifi_link/2026-10-20_encoder_count_reverse_air_run01/observations.json)은 같은 비영 누적을 재ARM 뒤 유지하고 `-358/-343`까지 감소했다(delta `-2925/-2717`). 실제 방향·놓음 정지와 DISARM 끝점 보존 확인. 전진 끝 peak 대비 `-1/-5 count`는 기계적 되돌림/센싱 원인 미분리이므로 전체 판정은 유지한다.
- `REQ-ENC-003 PASS`: nominal 100 ms의 wrap-safe counts/s가 STM production TEL의 left_cps/right_cps와 ESP parser에 도달한다. 과거 mRPM self-test·305행/610 sample 계산 검증은 아래 이력에 보존했다.
  보정 상수는 1560 counts/output rev, production CPS는 TIM3 raw 부호 반전/TIM5 유지다. External tachometer 기준 절대 RPM, wheel-speed calibration과 PPR/gear-ratio 분리 검증은 별도다.

과거 A=right/TIM5·B=left/TIM3 및 CW/CCW 설명은 당시 연결·관측 기준이다. 현재 실물 배선 지시로 사용하지 않는다.
TEL 정지 0의 관측 길이와 warm reset/cold boot의 범위, S1 전환 때 일시적 CPS ±10은 report 28/30의 조건대로 해석한다.

### 전류·전압 상태 관측과 외부 발열 — 2026-10-19 추가

| ID | 요구사항과 수용 기준 | 우선순위 | 상태 |
| --- | --- | --- | --- |
| `REQ-MON-001` | PA4 후보의 S1 뒤/K1 앞 전압 채널을 분압·보호·필터로 구성한다. 선언한 입력 범위/전원 순서에서 ADC 입력 조건을 만족하고 기준 전압 측정과 비교한 보정값·오차가 시험 전 정한 허용치 안에 있어야 한다. | SHOULD / POST-MVP | `DEFERRED` |
| `REQ-MON-002` | PC0 후보로 K1→MDD 입력 분기 전류를 수집한다. 실제 무전류 영점과 선언한 운용 범위의 비영점 기준 전류를 비교해 보정·오차를 기록하고 시험 전 허용치를 충족해야 한다. DISARM 소비전류를 영점으로 간주하지 않는다. | SHOULD / POST-MVP | `DEFERRED` |
| `REQ-MON-003` | STM ADC raw·환산값·측정 시각·유효성을 UART→ESP JSON→브라우저·저장 로그까지 보존한다. PWM/CPS와 시간 관계를 확인하고 결측/오래된 값을 유효한 최신값으로 표시하지 않는다. 수집·전송 부하를 추가해도 기존 정지/timeout 계약을 충족해야 한다. | SHOULD / POST-MVP | `DEFERRED` |
| `REQ-THERM-001` | GM-1312로 대기·전진·후진·양방향 회전의 한정된 조건별 온도·상승량을 기록한다. 재개 시 측정 위치/부착·주위 온도·전원/궤도 상태·PWM/CPS·구동/휴지 시간·관측값과 판정 근거를 확정한다. | POST-MVP | `DEFERRED / NOT_RUN` — 10/23 사용자 결정 |

10/20: [외부 온도 계획·양식](../plans/2026-10-20_External_Temperature_Test_Plan_ko.md) 초안 준비 후 사용자 GM-1312 주문 완료 보고. 10/21~22 수령 예상(미확정), 실물 부착·수치 중단/판정 기준 미확정이므로 REQ-THERM-001/T-LOAD-001의 PLANNED를 유지한다. 위치 후보·계획 시간·빈 기록표는 측정 결과가 아니다.

수치 기준과 증거의 경계 — 전기 계측·외부 온도 모두 후속(10/23 갱신):

- 회로 확정 시 운용 범위·예상 ADC 입력·필터/샘플링·로그 주기를 기록한다. 기준 계측의 정확도와 센서/ADC 오차를 고려해 **전압·전류 허용 오차 수치를 실측 전에 확정**한다. 영점만 맞추거나 명목 감도로 계산한 값은 전체 전류 정확도 검증이 아니다. 독립 기준 전류를 만드는 방법/장비는 아직 미확정이며 별도 고가 전류계 구매를 필수로 지정하지 않는다.
- 선언한 범위를 포함하는 복수 전압/전류 지점에서 기준값·raw·환산값·오차 표를 남긴다. 포화/범위 밖과 오래된 데이터는 유효성 처리로 검증한다. 단선처럼 정상 범위 출력과 구별할 수 없는 고장은 검출 가능하다고 약속하지 않고 한계를 명시한다.
- ADC 순차 변환과 필터 지연을 기록한다. 평균화한 입력 전류는 PWM 순간 피크·권선 RMS가 아니다. 측정 위치가 다른 전압×전류를 로봇 전체 소비전력으로 표기하지 않는다.
- 후속 외부 온도 관측의 지속/휴지 시간·반복 수와 온도 중단·수용 기준은 부품 정격/자료, 주변 조건과 측정 위치를 근거로 시험 전에 확정한다. 현재 수치는 미정이다. GM-1312의 두 채널로 모든 위치를 동시에 읽었다고 기록하지 않으며, 나눠 측정하면 각 회차 조건을 남긴다.
- 이번 저장 증거는 주행 결과표·원시 로그와 firmware 기준점이다. 온도 결과표는 후속 실측 때 추가한다. 후속 전기 계측에서 회로/핀 배정·보정/오차 표를 추가한다. 기존 검증 증거와 합쳐 사용할 때도 no-load와 지상 부하, 소프트웨어 PWM 값과 실제 출력 관측의 범위를 구분한다.

### 주행과 odometry

| ID | 요구사항과 수용 기준 | 우선순위 | 상태 |
| --- | --- | --- | --- |
| `REQ-DRIVE-001` | 좌우 motor/encoder channel과 차량 전진 기준의 부호를 문서화해야 한다. | MUST | `PASS` — 기존 손회전/개별 모터 근거와 10/18 공중·지상 방향/CPS 부호 연결 |
| `REQ-DRIVE-002` | lifted 상태와 저속 지상에서 전진, 후진, 제자리 회전이 command mapping과 일치해야 한다. | MUST | `PASS` — 선택 저속 방향·사용자 회전 관측 범위; 거리·각도 정확도 미계측 |
| `REQ-DRIVE-003` | UART 단절, timeout과 DISARM에서 실제 궤도가 정지해야 한다. | MUST | `PASS` — 기존 놓음/DISARM +10/20 공중 GPIO17 단절→STM CMD_TIMEOUT 실제 정지·재연결 자동 재구동 없음·수동 DISARM 복구. 위 최신 근거의 기능 범위 |
| `REQ-ODO-001` | 1 m 직진 시험에서 실제 거리, encoder 추정 거리, 절대 및 백분율 오차를 기록해야 한다. | MUST | `PASS — 10/23 run03/04 실제/추정·오차 기록 범위, 직진성/정밀도 보증 아님` |
| `REQ-CTRL-001` | target/measured speed 기반 closed-loop 제어를 구현하고 step response를 기록한다. | SHOULD / POST-MVP | `DEFERRED` |

[좌우 배치·손회전 검사](29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md)에서 encoder-side 손회전 부호·독립성·정지 0은 PASS다.
현재 A의 M1A/M1B와 B의 M2A/M2B 동력선은 모두 연결돼 있다.
[단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)에서 B/M2는 DIR HIGH=전진/LOW=후진 정의로 보정 후 실제 양방향을 확인했다.
A/M1 양수 실제 전진의 기존 report32와 10/18 모터/궤도 장착 공중·지상 회차를 연결해 차량 기준 방향을 확인했다. 후속 지상 통합 시험은 채널/CPS 부호와 사용자 관측을 함께 사용한다.

## 요구사항-설계-검증 추적 매트릭스

| Requirement | Basis ID | 설계/인터페이스 정본 | 구현 대상 | Test ID / 절차 | 증거 | 결과 |
| --- | --- | --- | --- | --- | --- | --- |
| `REQ-UART-001~006` | `REQ-001`, `INT-001`, `FMEA-001`, `VVT-001`, `FW-C-001` | `09_STM32_ESP32_UART_Interface_Contract_ko.md` | STM32 UART MVP, ESP32 parser/log | `T-COM-001` PC-first UART MVP; P-04A/P-04B target UART | 2026-07-09 CSV/screenshots/report; [strict-parser normal report](08_ESP32_STM32_UART_Strict_Parser_Normal_Sequence_Test_Report_2026-08-03_ko.md); [Gate A/B report](09_ESP32_STM32_UART_Response_Gated_Startup_Test_Report_2026-08-03_ko.md); [Gate C report](15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md); [P-04A report 22](22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md); [P-04B report 23](23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md), [hook-0 isolated build](../../assets/logs/firmware_build/2026-08-29_p04b_hook0_isolated_build_pass.md), [default-off reset-harness build](../../assets/logs/firmware_build/2026-08-30_p04b_reset_harness_default_off_esp32_isolated_build_pass.md) 및 [run02](../../assets/logs/esp32_uart_bridge/2026-08-29_p04b_reason_command_age_clean_boot_runtime_run02.txt)/[run03](../../assets/logs/esp32_uart_bridge/2026-08-29_p04b_estop_active_latched_runtime_run03.txt)/[run04](../../assets/logs/esp32_uart_bridge/2026-08-29_p04b_estop_latched_runtime_run04.txt); [T004 시험](26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)의 reset ERR/ACK/TEL·PWM·당시 복구와 [단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)의 수동 콘솔 증거 추가 | `PARTIAL` — 기존 Gate A/B, T-BRIDGE-007/008, P03/P04A/P04B 성과 유지. 9/22 report 26에서 actual reset ERR/ACK/TEL, measured PWM와 hook0 target restore PASS, static30/30. 전체 bridge release의 same-run 파형·reset marker·artifact 기록 한계는 별도; report 31의 ±단일 채널 TEL과 구분 |
| `REQ-SAFE-001~007` | `RISK-001`, `FMEA-001`, `VVT-001`, `FW-C-001` | `16_Control_Loop_and_State_Machine_ko.md` | parser, safety state, timeout | `T-SAFE-001` scripted UART safety sequence | Current normal/startup loss/stale-response와 T-BRIDGE-008A/008B fail-closed recovery PASS; [P-03 report 20](20_P03_Command_Timeout_Disarmed_Rearm_Target_Runtime_Test_Report_2026-08-28_ko.md)의 300 ms subvector와 당시 safe restore, [REQ-SAFE-004 report 21](21_REQ_SAFE_004_500ms_Command_Timeout_and_Recovery_Target_Runtime_Test_Report_2026-08-28_ko.md)의 canonical 500 ms same-run UART/PWM acceptance PASS | `PASS — REQUIRED UART + MCU CONTROL-NET SCOPE` |
| `MVP-002` ESP32 source | `ARCH-001`, `INT-001`, `VVT-001`, `CM-001` | UART contract | ESP32 UART bridge | `T-COM-002` board-only bridge | Historical baseline + Gate A/B, T-BRIDGE-007 and [Gate C report 15](15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md); report 20/21의 recovery/run04 restore, [P-04A report 22](22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md)의 applied-output, [P-04B report 23](23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md)의 reason/age/active/latch parser/log subset과 [default-off reset-harness build](../../assets/logs/firmware_build/2026-08-30_p04b_reset_harness_default_off_esp32_isolated_build_pass.md) PASS; [T004 시험](26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)에서 실제 reset ERR/ACK/TEL와 당시 target restore 확인; [단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)에서 수동 콘솔 확인. Wi-Fi upstream의 실제 구동은10/18 회차로 추가 확인. 전체 release의 artifact/실물 구성 연결·오류 분기 수용은 별도 | `PARTIAL` |
| `REQ-POWER-001` | `RISK-001`, `FMEA-001`, `PART-001`, `MET-001` | `12_Power_Distribution_and_Safety_Architecture_ko.md` | fuse/switch harness | `T-PWR-001` power bring-up | DMM log, wiring photos | `PASS` |
| `REQ-POWER-002` | `RISK-001`, `PART-001`, `MET-001`, `VVT-001` | power architecture | XL4015 #1/#2 | `T-PWR-002` buck load test | calibration log, load photos | `CONDITIONAL PASS` |
| `REQ-POWER-003` | `RISK-001`, `FMEA-001`, `PART-001`, `VVT-001` | power architecture | current board power policy and two-2P branches | `T-PWR-003` USB/buck back-power check | 8/16 로직 전원 검사·[9/8 실제 두 보드 공급](25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md)·현행 운용 규칙. 전체 하네스 정격/전력단 역급전은 MVP-003/T005A와 구분 | `PASS — 현재 보드 전원 연결 규칙/시험 구성 범위` |
| `REQ-POWER-004` | `REQ-001`, `RISK-001`, `FMEA-001`, `VVT-001` | supervised MVP battery operation | cell alarm + operator stop; automatic stop and observation ADC post-MVP | `T-PWR-004` operating check | 기존 감독하 주행·10/20 BX100 설정/표시, [10/23 과거 주행 중 경고음→전원 차단 사용자 확인](../progress/2026-10-23_progress.md#리포-알람-실제-경고-동작의-과거-관측-확인). 반응시간 계측·자동 차단 수용 아님 | `PASS — USER-REPORTED 감독하 운영 범위` |
| `REQ-MECH-001` | `DEC-001`, `MECH-001`, `MET-001`, `CM-001` | adapter layout, Rev A preflight | Rev A release | `T-MECH-001` 1:1/vector preflight | release hashes, PDF analysis, user comparison | `PASS` |
| `REQ-MECH-002~003` | `RISK-001`, `MECH-001`, `MET-001`, `VVT-001` | adapter layout and received-plate mounting audit | fabricated plate and spacers | `T-MECH-002` adapter fit check | [10/17 장착/고정·접근·하부 간격과10/20 배선 경로 사용자 확인](../../02_Hardware_Validation/08_Adapter_Plate_Fit_Check.md). 제작 identity/치수·사진 전체는 미기록 | `MECH-002/003 USER-REPORTED PASS / T-MECH-002 PARTIAL` |
| `REQ-MOTOR-001~004` | `DEC-001`, `RISK-001`, `FMEA-001`, `VVT-001`, `MET-001` | motor driver contract, pin allocation, state machine | TIM4 CH1/CH2, PC8/PC9, motor output module | `T-MOTOR-001` MCU pin signal; `T-MOTOR-002` MDD10A logic input | [`03_MDD10A_Logic_Input_Test.md`](../../02_Hardware_Validation/03_MDD10A_Logic_Input_Test.md), [waveform/shutdown timing procedure](../../02_Hardware_Validation/09_Motor_Output_Waveform_and_Shutdown_Latency_Test.md), [2026-08-03 waveform report](07_STM32_Motor_Output_Waveform_and_Direction_Timing_Test_Report_2026-08-03_ko.md), [2026-08-04 active DISARM report](10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md), [2026-08-12 timeout/fault/reset report](16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md), [2026-08-18 final perfboard report](17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md), [raw captures](../../assets/captures/logic_analyzer/README.md), [active safety summary](../../assets/logs/esp32_uart_bridge/2026-07-29_active_motor_output_safety_verification.md), [fault output-zero/latch evidence](../../assets/logs/motor_output/2026-07-30_fault_injection_output_zero_latch_verification.md), [교정 전/후 wiring photos](../../assets/photos/mdd10a/README.md); [단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)의 단발 구동·DIR 보정은 추가 범위 | `MCU PIN + DRIVER INPUT PASS / LOW-DUTY CONDITIONAL / 실제 구동 PARTIAL` |
| `REQ-MOTOR-005` | `RISK-001`, `PART-001`, `VVT-001`, `MET-001` | motor driver contract | MDD10A + one motor | `T-MOTOR-003` first motor no-load | [report31](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)·[report32](32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md)의 정·역/timeout·DISARM·3초 구동 근거 확보. 11/19 사용자 비정상 소음 없음 보고 확보. T005A는11/20 정상 기능 PASS이며 다른 선행/상위 수용은 별도. 정량 전류·온도 후속, 기준 없는 반복 시험 추가 없음 | `PASS — 기능·소음 관측 범위` |
| `SG-ESTOP-001`, `MVP-013`, `REQ-ESTOP-001~020` | `REQ-001`, `RISK-001`, `FMEA-001`, `SAFE-CTRL-001`, `ESTOP-001`, `VVT-001`, `MET-001`, `CM-001` | [`21_Physical_EStop_Architecture_ko.md`](../../01_System_Architecture/21_Physical_EStop_Architecture_ko.md), [`22_Physical_EStop_Hazard_Analysis_ko.md`](../../01_System_Architecture/22_Physical_EStop_Hazard_Analysis_ko.md), [`23_Physical_EStop_FMEA_ko.md`](../../01_System_Architecture/23_Physical_EStop_FMEA_ko.md), [`24_Physical_EStop_Safety_Requirements_ko.md`](../../01_System_Architecture/24_Physical_EStop_Safety_Requirements_ko.md), [`25_Physical_EStop_RevB_Circuit_Architecture_ko.md`](../../01_System_Architecture/25_Physical_EStop_RevB_Circuit_Architecture_ko.md), [`26_Physical_EStop_Component_and_Rating_Selection_ko.md`](../../01_System_Architecture/26_Physical_EStop_Component_and_Rating_Selection_ko.md) | MVP: K1 relay cut, K2 nominal three-wire re-enable, 5 V/opto PC7 sense, direct rail test point와 latch/reset; post-MVP: FM-014 single-fault extension and PA4/PB0 dual rail diagnostic | MVP `T-ESTOP-001~004`, `005A`, `007`; post-MVP `005B`, `006` | Reports 18/19/24: 부품·제어 경로 이력. Report 26: T004 conditioned PC7/active PWM/latch/reset PASS. Report 27: MDD direct rail DMM와 T005A run01~06 및 safe restore. T005A는11/20 정상 기능 PASS. 수치 잔류 에너지/release 항목과 정량 실제 정지는 미완료. FM-014는 post-MVP 잔여 위험 | `PARTIAL / T-ESTOP-005A NORMAL FUNCTION PASS` |
| `REQ-ENC-001` | `REQ-001`, `RISK-001`, `MET-001`, `VVT-001` | timer/pin map, power architecture | encoder power/interface | `T-ENC-001` encoder signal safety | [`04_Encoder_Signal_Safety_Test.md`](../../02_Hardware_Validation/04_Encoder_Signal_Safety_Test.md), 기존 DMM log·사진; [엔코더 조정부 검사](28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md)의 영구 회로와 [실제 엔코더·전력단 검사](30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)의 실제 LOW/HIGH | `CONDITIONAL PASS` |
| `REQ-ENC-002` | `REQ-001`, `MET-001`, `VVT-001`, `CM-001` | timer encoder design | TIM3/TIM5 | `T-ENC-002` count/sign | [`04_Encoder_Signal_Safety_Test.md`](../../02_Hardware_Validation/04_Encoder_Signal_Safety_Test.md), [encoder log index](../../assets/logs/encoder/README.md), [TIM3/TIM5 dual raw log](../../assets/logs/encoder/2026-07-27_tim3_tim5_dual_encoder_independent_hand_rotation_raw.txt), [50-rev calibration summary](../../assets/logs/encoder/2026-07-30_encoder_output_shaft_calibration_and_millirpm_verification.md), [vehicle sign record](../../assets/logs/encoder/2026-07-30_vehicle_frame_encoder_sign_verification.md); [좌우 배치·손회전 검사](29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md), [단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md) | `PARTIAL` |
| `REQ-ENC-003` | `REQ-001`, `QUAL-001`, `MET-001`, `VVT-001` | odometry design | modular count delta and telemetry | `T-ENC-002` speed telemetry | [2026-07-29 stationary log](../../assets/logs/encoder/2026-07-29_encoder_speed_stationary_pass.txt), [production CPS TEL verification](../../assets/logs/encoder/2026-07-29_dual_encoder_cps_uart_telemetry_verification.md), [50-rev/mRPM summary](../../assets/logs/encoder/2026-07-30_encoder_output_shaft_calibration_and_millirpm_verification.md), [mRPM dynamic raw log](../../assets/logs/encoder/2026-07-30_dual_encoder_millirpm_hand_rotation_pass.txt); 현재 차량 좌우는 [좌우 배치·손회전 검사](29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md) | `PASS` |
| `REQ-DRIVE-001` | `ARCH-001`, `REQ-001`, `MET-001`, `VVT-001` | vehicle-forward sign과 powered mapping | A=left/M1/TIM3, B=right/M2/TIM5 | 개별 구동·공중/지상 네 방향·양 CPS 부호·사용자 관측 | [최종 통합 회차](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json), report29/31/32 | `PASS` |
| `REQ-DRIVE-002~003` | `REQ-001`, `RISK-001`, `MET-001`, `VVT-001` | state machine, kinematics | dual motor path | lifted/ground 기본 주행·놓음/DISARM | [최종 통합 회차](../../assets/logs/wifi_link/2026-10-18_ground_combined_trim_run01/observations.json); [10/20 공중 명령선 단절·timeout/복구](../../assets/logs/wifi_link/2026-10-20_uart_tx_disconnect_timeout_air_run01/observations.json), 10/23 수동 DISARM. 지상 fault-stop 거리 미계측 | `002/003 PASS — 기능 범위` |
| `REQ-ODO-001` | `ODO-001`, `MET-001`, `VVT-001` | drivetrain kinematics | distance estimator | `T-ODO-001` 1 m straight test | [run03](../../assets/logs/wifi_link/2026-10-23_ground_1m_run03/observations.json), [run04](../../assets/logs/wifi_link/2026-10-23_ground_1m_run04/observations.json): 사용자 실측·원시 count·ACK/정지 TEL·오차 | `PASS — 기록 범위` |
| `MVP-012` | `LCM-001`, `INFO-001`, `CM-001`, `VVT-001` | master plan and README | documentation package | `T-DOC-001` evidence audit 중 README 정보 부분; 전체 감사 PARTIAL | [판정41](41_MVP_Acceptance_Disposition_2026-10-24_ko.md#1-readme-요구사항과-전체-증거-감사-분리), README·운용 절차·검증표 | `PASS — 현재 로컬 README 정보 요구사항 범위` |
| `MVP-014`, `REQ-MON-001~003` | 후속 전기 상태 관측 | [핀 후보](../../01_System_Architecture/06_MCU_Pin_Allocation_Candidate_ko.md), [계측 검토](../progress/2026-10-19_progress.md) | PC0/PA4, ADC→UART→ESP→브라우저 | `T-MON-001~003` | 후보·기준 보존, 이번 인수 선행 조건 아님 | `DEFERRED / POST-MVP` |
| `MVP-015`, `REQ-THERM-001` | 외부 온도 관측 — 후속 | [MVP 종료선](../plans/00_Project_Master_Plan_To_Final_MVP_ko.md) | GM-1312·주행 조건/PWM/CPS | `T-LOAD-001` | 10/23 사용자 범위 결정. 미실측이며 지상1m/MVP 선행 조건에서 제외 | `DEFERRED / NOT_RUN` |

## Test ID와 현재 실행 순서

아래 순서는 계획된 시험 의존성을 뜻한다. 이미 끝난 하위 검사를 처음부터 반복하는 목록이 아니다.
현재 재개점은 [인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)와 [10/20 기록](../progress/2026-10-20_progress.md)을 따른다. 과거 미실행 표시만으로 완료 시험을 반복하지 않는다.

| 순서 | Test ID | 시험 | 선행 조건 | 상태 |
| --- | --- | --- | --- | --- |
| 1 | `T-COM-001` | PC-first UART MVP | STM32 UART firmware | `HISTORICAL FULL PASS / CURRENT RESPONSE SUBSET PASS` |
| 2 | `T-COM-002` | ESP32-STM32 UART bridge | `T-COM-001` | `PARTIAL` — 기존 Gate/P03/P04와 report26·31·37·38 근거 보존. 현재 Wi-Fi mode0/hook0 기준점·count·10/20 단절/복구 확인. 전체 release의 same-run 파형/reset marker 경계는 별도이며 옛 bridge hook 복구를 현재 앱의 선행 조건으로 삼지 않음 |
| 3 | `T-PWR-001` | fused/switched power path | 무전원 검사 | `PASS` |
| 4 | `T-PWR-002` | XL4015 bench load | `T-PWR-001` | `CONDITIONAL PASS` |
| 5 | `T-MECH-001` | Rev A 1:1/vector preflight | CAD release | `PASS` |
| 6 | `T-MOTOR-001` | STM32 PWM/DIR 핀 단독 시험 | pin/frequency/channel 결정, motor와 driver power 분리 | `PASS — motor-disconnected MCU-pin scope` |
| 7 | `T-MOTOR-002` | MDD10A logic input 시험 | `T-MOTOR-001` static routing 확인 | `PASS — motor-disconnected MDD10A-input scope` |
| 8 | `T-PWR-003` | 실제 보드 power/back-power 시험 | board power policy 확정 | `PASS — current logic-power scope` |
| 9 | `T-MECH-002` | 제작품 identity/fit check | Received plate, all power disconnected | `PARTIAL — 10/17 장착·간격·접근과10/20 배선 경로 사용자 확인. 치수/identity·사진 등 미기록은 fit 체크리스트 참조` |
| 10 | `T-ENC-001` | encoder 전압·출력형식 안전 시험 | encoder 식별 | `CONDITIONAL PASS` |
| 11 | `T-ENC-002` | encoder count·부호·speed TEL | `T-ENC-001`; first stage는 motor-power-off hand rotation | `PARTIAL` |
| 12 | `T-ESTOP-001~004 + T-ESTOP-005A` | component/schematic, continuity, PC7 sense, latch, nominal no-auto-motion과 direct rail-off | 부품 정격, power/back-power policy, verified healthy S2/harness, DMM/logic analyzer | `PARTIAL` — T004 conditioned PC7/active PWM/latch/reset PASS; T005A run01~06과 MDD rail DMM 및 hook0 복구 보존. 11/20 T005A 정상 기능 PASS, T001~T003 등 전체 combined acceptance 미완료 |
| 13 | `T-MOTOR-003` | 한쪽 motor lifted/no-load + powered encoder noise 관찰 | `T-MOTOR-002`, `T-ESTOP-001~004 + T-ESTOP-005A`, dual motor-off count, 전원, 기구 안전 | `PARTIAL` — A/B 정·역·timeout、A active DISARM、A/B3초·정지 디지털 근거 있음. 단일 구동 소음은11/19 사용자 보고로 확보.11/20 T005A 정상 기능 PASS, 나머지 선행과 encoder 입력 전체 수용은 별도(MVP-007 공유). 반복 횟수 추가 없음, 정량 전류·온도 후속 |
| 14 | `T-ESTOP-007` | lifted single-motor Physical E-stop time/distance | `T-MOTOR-003`, `T-ESTOP-001~004 + T-ESTOP-005A` | BLOCKED — T005A 정상 기능 선행은 해소. 나머지 선행 수용·정량 정지 실측 미완료. [report32](32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md) A S0/PWM/엔코더 관측은 별도 보존 |
| 후속 | `T-ESTOP-005B` | S2 stuck-closed/6P pair-short single-fault extension | MVP nominal baseline 뒤 mitigation/fault-injection V-cycle | `DEFERRED / POST-MVP` |
| 후속 | `T-ESTOP-006` | dual-rail ADC plausibility, discrepancy fault와 정밀 rail transient | MVP baseline 뒤 별도 diagnostic V-cycle | `DEFERRED / POST-MVP` |
| 15 | `T-DRIVE-001` | 좌우 lifted/저속 지상 주행 | 실제 mapping·양 encoder·감독하 시험 조건 | `PASS` — 기존 기본 주행/놓음/DISARM +10/20 공중 UART 명령선 단절·timeout 정지/복구 기능 범위. 지상 fault-stop 거리·정밀 차단 시간은 미측정 |
| 16 | `T-PWR-004` | MVP 셀 알람 설정·정상 동작 확인과 경고 시 작업자 정지/시험 종료 운영 | 알람·작업자 감독; 자동 정지·과방전 유발은 범위 밖, 관측 ADC는 후속 T-MON | `PASS — USER-REPORTED 감독하 운영 범위` — 설정/표시와 과거 주행 중 설정값 미만 경고음→작업자 전원 차단 확인(10/23 보고). 반응시간 계측·자동 차단 수용 아님 |
| 17 | `T-ODO-001` | 1 m 직진 odometry | dual drivetrain와 telemetry PASS | `PASS — 10/23 run03/04 거리·오차 기록 범위` |
| 18 | `T-DOC-001` | 최종 추적성·증거 audit | 적용 MUST 판정과 기존 제외/후속 근거 대조 | `PARTIAL — 10/23 거리/정지·README/인수인계 갱신, 전체 인수 미완료` |
| 후속 | `T-MON-001` | 전압 입력 범위·보호·보정/기준 계측 대비 오차 | 회로·기준 계측 방법·수치 허용치 확정 | `DEFERRED / POST-MVP` |
| 후속 | `T-MON-002` | 실제 무전류 영점·비영점 전류 비교·보정/오차 | 전류 경로·모듈·ADC·기준 전류 방법·수치 허용치 확정 | `DEFERRED / POST-MVP` |
| 후속 | `T-MON-003` | 2채널 TEL/브라우저/로그·유효성·기존 정지 경로 영향 | `T-MON-001/002`, 수집/메시지 계약과 변경 영향 검사 | `DEFERRED / POST-MVP` |
| 후속 | `T-LOAD-001` | 선언한 주행의 GM-1312 외부 온도 관측 | 재개 시 온도계·프로브·프로파일·판정 근거 확정. 이번 MVP 선행 조건 아님 | `DEFERRED / NOT_RUN` — 10/23 사용자 결정 |

10/19 재판단: 이번 MVP는 외부 온도 관측과 잔여 실제 fault-stop·T-ODO-001을 준비하고 T-DOC-001에서 대조한다. T-MON-001~003은 MVP 이후 별도 계측 단계다. 기존 시험 번호는 재시험 지시가 아니다.

`T-MOTOR-001`의 MCU-pin 정적·timing·shutdown 시험과 `T-MOTOR-002`의 permanent MDD10A-input routing/continuity, CH1/CH2 19.049/19.058 kHz·약 10%, direction 전후 약 2 ms zero, MDD10A LED 순서와 hook-0 final all-LOW를 통과했다. 이 판정은 motor-disconnected input scope이며 MDD10A motor output과 실제 stop을 포함하지 않는다. 2026-08-18 최종 근거는 [`17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md`](17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md)에 있고 이전 timeout/fault/reset 근거는 [`16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md`](16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md)에서 추적한다. `T-ENC-002`의 TIM3/TIM5 dual motor-off independent hand-count, modular delta/counts/s, 50회전 `1560 counts/output rev`, mRPM 계산, production `TEL` -> ESP32 parse와 encoder-side vehicle/forward-positive sign subtest는 통과했지만 external tachometer/wheel-speed calibration과 powered-motor noise가 남아 있어 전체 Test ID는 `PARTIAL`이다. Physical E-stop 선행 gate 통과 후 powered-motor 시험으로 들어간다는 기존 조건은 유지한다. Report 31의 단발 구동은 전체 T005A가 PARTIAL인 상태에서 수행됐으므로 조건 충족으로 소급하지 않으며, 전체 T-MOTOR-003 PASS로 처리하지 않는다.

## 최종 인수 규칙

최종 MVP를 완료로 판정하려면 다음을 모두 만족해야 한다.

1. 모든 `MUST` 요구사항이 `PASS`여야 한다.
2. `CONDITIONAL PASS`, `PARTIAL`, `BLOCKED`, `NOT TESTED`가 남아 있으면 종료할 수 없다.
3. 각 `PASS`에는 저장소 안의 log, photo, screenshot, video index 또는 measurement table이 연결돼야 한다.
4. 안전 관련 요구사항은 정상 동작 영상만으로 대체할 수 없다.
5. 설계 변경 시 해당 requirement, test와 evidence 영향을 함께 갱신한다.
6. MVP-015/REQ-THERM/T-LOAD는 10/23 사용자 결정으로 후속 보류다. MVP-014/REQ-MON/T-MON과 함께 이번 종료를 막지 않으며, 미측정 전류·온도와 과거 미결을 PASS로 바꾸지 않는다. 최종 자료에는 적용 범위와 열 검증 미실시를 명시한다.

## 변경 관리

- 요구사항 ID를 재사용하거나 의미를 바꾸지 않는다.
- 수용 기준을 바꾸면 변경 이유와 날짜를 progress log에 남긴다.
- hardware revision과 firmware baseline을 시험 기록에 적는다.
- 같은 시험을 다시 했을 때는 이전 증거를 삭제하지 않고 새 결과와 판정을 연결한다.
- `SHOULD / POST-MVP` 항목은 최종 MVP 종료를 막지 않는다.


## 과거 검증 이력

아래는 개편 전 문서의 설명과 측정 기록을 당시 상태로 보존한 것이다.
여기에 있는 ‘현재’, ‘미실행’, ‘남아 있다’, 과거 좌우 배치는 **해당 기록 시점**의 표현이다.
9/29 최신 연결·완료 범위는 문서 앞의 현황·요구사항 표와 연결된 최신 보고서를 따른다.

<details>
<summary>2026-09-23~27: 납땜·실제 엔코더·손회전·수동 코드 준비 이력</summary>

> **2026-09-27 마감:** [report 30](30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)에 실제 입력 LOW/HIGH·손회전·warm reset169TEL과 전력단 관측을 보존했다.
> ESP M1 수동 시험 코드는 입력 중 WIP이며 빌드·플래시·실모터 시험은 미실행이다. 전체 T005A PARTIAL 유지.
>
> **2026-09-26 검사 / 9/27 정리:** [report 29](29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md).
> 현재 A=left/M1/JENC_1/TIM3, B=right/M2/JENC_2/TIM5. A 동력선 연결 확인, B 동력선은 분리 유지다.
> 엔코더 교환 후 채널 독립성·전진 양수/후진 음수·정지 0 사용자 보고 PASS. 전동 구동 방향·노이즈는 미검증이다.
> 아래 9/23의 실제 엔코더 미연결과 7월 A=right/B=left는 당시 이력이며 현재 연결 지시가 아니다.

> 2026-09-23 업데이트: T004 conditioned firmware/PWM PASS는 report 26에 보존했다.
> [report 27](27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md)의 T005A run01~06은
> 모터 분리 전력단/명령 유실 관측과 hook0 복구까지 완료, 전체 T005A는 수용 기준·release 미결로 PARTIAL이다.
> [report 28](28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md)의 영구 encoder 조정부는
> 납땜·저항·전원 검사 사용자 보고 PASS 및 양쪽 +5.05V. 실제 encoder 연결·A/B 전압·수동 회전은 미실행이다.
> 아래 날짜별 결과는 해당 시점의 이력이며 이 업데이트와 연결된 보고서가 현재 상태다.

</details>

<details>
<summary>2026-08-28~30: UART/PWM·P-03/P-04 상세 결과와 당시 열린 항목</summary>

2026-08-28 P-03 target runtime은 current default 300 ms에서 valid CMD 뒤 `DISARMED/zero`,
CMD-only `NOT_ARMED`, ARM-only old-command 미복원, new ARM+CMD recovery와 final DISARM을 실제
STM32+ESP32 UART로 확인했다. PB6/PB7에는 약 19.06 kHz/5% burst 2개가 관찰됐고 DIR1/DIR2는
LOW였다. All-hooks-`0U` 복구 뒤 별도 10 s capture에서 D0~D3 HIGH sample/transition 0을
확인했다. 이는 motor-disconnected control-net evidence이며 actual motor stop은 아니다.

같은 날 canonical `REQ-SAFE-004 timeout_ms=500` run03도 same-run D4/D5 UART와 D0~D3에서
PASS했다. 첫 PB6/PB7 active span은 `498.4085 ms`, timeout 뒤 `DISARMED/zero`, CMD-only 거부,
ARM-only old-command 미복원/default 300 ms expiry, 새 ARM+CMD recovery와 final 약 6.545 s
no-reactivation을 확인했다. Startup gate 전 단발성 `RX_DESYNC` 뒤 DISARM ACK/PONG/READY로
복구했으며 이후 transport error/drop은 없었다. 두 RST 동시 해제는 operator procedure이고
reset net은 계측하지 않았다. Post-run run04에서 source hook `0U`, host/static `26/26`, safe
build/flash, ARM/CMD TX 0 + `DISARMED/zero` UART와 D0~D3 10 s all-LOW도 PASS했다. ESP-only
restart의 startup partial-frame `BAD_TYPE` 1회 때문에 clean cold-boot/error-zero 증거는 아니다.

2026-08-29 P-04A는 TEL의 `left_pwm/right_pwm`를 motor-output software cache와 연결했다.
당시 host/static은 `23 + 2 + 2 = 27/27`, STM32 incremental build는 0 errors/0 warnings와
ELF `29428/172/2832`를 기록했다. Target UART run에서 active 7 TEL은 signed permille `50/50`,
ARM-only 5개와 DISARMED 37개 TEL은 `0/0`이었고, hook-0 restore의 50개 TEL도 모두
`DISARMED/0/0`이었다. 이는 software-cached target evidence이며 same-run physical PWM,
reverse/asymmetric sign, MDD10A output 또는 actual motor evidence는 아니다.

같은 날 P-04B는 `reason/command_age_ms`를 STM TEL과 ESP strict parser/log에 추가했다.
당시 host/static checkpoint는 `24 + 2 + 2 = 28/28`이다. [Run02](../../assets/logs/esp32_uart_bridge/2026-08-29_p04b_reason_command_age_clean_boot_runtime_run02.txt)의
99 TEL에서 no-CMD sentinel, successful CMD-only age reset과 age `485 -> 585 ms`의
`CMD_TIMEOUT/PWM 0/0`을 확인했다. [Run03](../../assets/logs/esp32_uart_bridge/2026-08-29_p04b_estop_active_latched_runtime_run03.txt)은
`ESTOP_ACTIVE` 보조 증거이며 latch sample은 없다. [Run04](../../assets/logs/esp32_uart_bridge/2026-08-29_p04b_estop_latched_runtime_run04.txt)의
55 TEL은 baseline 6, `ESTOP_ACTIVE` 23, `ESTOP_LATCHED` 26과 software-applied PWM
55/55 `0/0`을 보존했다. All-hooks-`0U` isolated build는 PASS했다. 2026-08-30에는 default-`0U`
reset closeout harness를 추가해 current canonical host/static `25 + 2 + 2 = 29/29`과
[current ESP32 isolated build](../../assets/logs/firmware_build/2026-08-30_p04b_reset_harness_default_off_esp32_isolated_build_pass.md)를
통과했다. 새 schema의 active reset `ERR`, release 뒤 reset `ACK` + `DISARMED/ESTOP_RESET/PWM 0/0`
및 `VECTOR DONE`, 변경 source의 target flash/runtime restore는 `OPEN`이다. 이 P-04B subset은 direct-PC7
UART/software-state evidence일 뿐 conditioned Physical E-stop, K1 rail-off, measured PWM,
MDD10A output 또는 actual motor stop을 증명하지 않는다. 정본 판정은
[report 23](23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md)를 따른다.

개편 전 상위 통신 요구사항의 요약도 보존한다. 이후 report 26에서 보완한 reset 경로를 현재 미실행으로 해석하지 않는다.

| ID | 수용 기준 | 우선순위 | 개편 전 설명 — 현재 판정 아님 |
| --- | --- | --- | --- |
| `MVP-001` | STM32가 UART command를 수신하고 ACK/ERR/TEL을 반환한다. | MUST | `PARTIAL` — normal sequence, Gate A/B, T-BRIDGE-007과 T-BRIDGE-008A/008B required runtime PASS; malformed/unknown command 8/8 ERR, TEL 200/200 safe, final matching PING/PONG, P-04A applied-output과 P-04B reason/command-age direct-PC7 software-state subset 확인. Default-`0U` reset closeout harness source/static과 current ESP32 isolated build도 PASS했지만 reset `ERR`/`ACK`/TEL/vector runtime과 target flash/runtime restore, exact runtime-to-artifact linkage와 log-embedded physical setup provenance pending |
| `MVP-002` | ESP32가 유일한 production command ingress로 동작하고, optional PC control은 ESP32 upstream client로만 연결돼야 한다. | MUST | `PARTIAL` — ESP32-to-STM32 exact startup, bounded loss, stale-seq/reset과 T-BRIDGE-007/008 required runtime PASS; P-03 300 ms/canonical 500 ms recovery, P-04A signed applied-output과 P-04B reason/command-age strict parser/log subset, hook-0 isolated build와 default-`0U` reset closeout harness current ESP32 isolated build PASS. P-04B reset `ERR`/`ACK`/TEL/vector runtime과 target flash/runtime restore, optional PC-to-ESP32 forwarding, exact controlled artifact linkage, electrically captured reset marker와 log-embedded physical setup provenance pending |

</details>

<details>
<summary>2026-07-30~09-05: E-stop 설계·부품·제어 경로와 당시 소프트웨어 상태</summary>

2026-07-30에는 hardware/software 이중 경로, NC fail-safe loop, explicit reset과 단계별 수용 기준을 설계했다. 2026-08-10에는 hazard/FMEA 결과를 반영해 `REQ-ESTOP-001~020`과 7개 TBR register item을 baseline으로 확장하고, K1/S0/S2/K2와 PC7/PA4/PB0 target의 Step 6 기능 회로를 고정했다. 이후 MVP 종료선을 15 MUST/5 SHOULD로 조정해 K1 independent cut, PC7 sense/latch, no-auto-restart, direct rail measurement와 lifted actual stop을 blocking 범위로 유지하고 PA4/PB0 automatic diagnostic은 post-MVP로 분리했다.

2026-08-24 현재 PC7 direct motor-disconnected runtime은 healthy LOW boot, open/HIGH `FAULT`, ARM/CMD와 active reset reject, physical release 뒤 latch 유지, explicit reset 뒤 `DISARMED` 복귀를 확인했고 host/static suites도 `18 + 2 = 20/20`을 통과했다. F1 holder/fuse와 K2 두 샘플의 unpowered incoming checks, `670.1 Ω`/`9.97 kΩ` resistor selection도 통과했다. 이 증거는 VO617A-3/S0-B conditioned path, active PWM-zero timing, K1 motor rail interruption, actual motor stop 또는 full Physical E-stop PASS가 아니다. K1/S0/S2/VO617A-3/P6KE16CA/F2/6P harness integration이 남아 있고, 현 three-wire topology는 S2 stuck closed 또는 6P S2 pair short에서 S0 release/power restore 시 K2/K1이 자동 재인가될 수 있는 `FM-ESTOP-014` gap이 열려 있다. Firmware `DISARMED`/PWM zero는 이 hardware acceptance를 대체하지 않는다.

2026-08-25 범위 재조정에서 nominal healthy-S2/harness rail-off/no-auto-motion을 MVP
`T-ESTOP-005A`, S2 stuck-closed/6P pair-short 단일고장 내성을 post-MVP `T-ESTOP-005B`로
분리했다. `FM-ESTOP-014`는 residual risk로 계속 추적하며 이 MVP는 single-fault-tolerant 또는
산업 안전 회로를 주장하지 않는다. 같은 날 source audit에서 normal production `CMD(vx,w)`
mapper, timeout recovery, 실제 TEL 확장, battery/low-voltage와 odometry 경로가 남은 pre-arrival
software work로 확인됐다.

2026-08-28 report 19에서 K1 exact components/`89.5 ohm` coil/de-energized NO/coil-contact gross-short,
S0 body/contact marking과 2NC/latch, VO617A-3 diode/input-output gross-short, F2 operator-reported continuity를
무전원 범위에서 통과했다. 6P는 완성 harness가 아닌 loose connector kit와 별도 18 AWG로
정정했으며 cavity map/crimp/6x6 continuity/open/retention은 열려 있다. `VH-30J` + `WX-03B`
crimp-tool set는 2026-08-30 사용자 보고로 도착했지만 exact set/visual inspection, spare-terminal
first-article crimp/pull/continuity와 housing retention은 아직 실행하지 않았다. S2 `ABW110G`와
`P6KE16CA-E3/54` x3의 exact `CA` marking과 양방향 gross-short screen도 이후 통과했다.
당시에는 6P assembly와 powered integration이 남아 있어 `PARTIAL/BLOCKED` 판정을 유지했다.

2026-09-05 report 24에서는 RevC 납땜 완료, 6P 18 AWG 압착/retention과
`1–2=S0-A NC`, `3–4=S0-B NC`, `5–6=S2 NO` truth table를 operator-reported 범위에서
통과했다. K1은 18 AWG coil/14 AWG main prototype assembly와 `P6KE16CA` 85–86 clamp로
조립됐고 `91~92.4 ohm`이었다. TX2 bottom-view/polarized-coil mapping 오류를 수정한 뒤 K2/K1
pickup/self-hold/dropout, S0 release-only no restart와 S1 power-cycle no restart도 통과했다.
MDD10A `B+`는 분리돼 있었으므로 conditioned PC7, active PWM와 direct downstream rail을
포함한 full `T-ESTOP-005A` 또는 actual motor stop PASS가 아니다.
Software 쪽은 P-02B mapper, P-02C-1 signed adapter와 P-02C-2 production caller의 historical
`25/25` checkpoint에 이어 P-03A/P-03B timeout recovery를 연결했다. P-03 checkpoint `26/26`과
report 20/21의 300/500 ms target recovery 및 run04 safe restore를 보존한다. P-04A는
software-applied signed PWM getter, STM TEL serialization과 ESP parser/log를 추가해 당시
host/static `27/27`, positive symmetric `50/50`과 safe-zero target UART runtime 및 별도
hook-0 restore를 PASS했다. P-04B는 reason/command-age와 direct-PC7 active/latch
UART/software-state subset을 추가한 당시 checkpoint는 `28/28`이었다. 2026-08-30 default-`0U`
reset harness 계약을 더한 current suite는 `25 + 2 + 2 = 29/29`이고 current ESP32 isolated build도
PASS했다. 새 schema reset 거부/성공 runtime과 target flash/runtime restore는 미실행이다. 이 결과는 Actual motor-side channel/polarity, measured PWM,
K1 rail-off 또는 motor evidence가 아니며 `batt_mv`는 계속 placeholder다.

</details>

<details>
<summary>2026-07월~09-23: 엔코더 임시 회로·보정·TEL·영구 납땜 이력</summary>

`REQ-ENC-001 CONDITIONAL PASS`는 MG540-A에서 관찰한 raw 약 0/5 V A/B를 직접 연결해도 된다는 뜻이 아니다. 최종 motor-off 시험은 채널별 `1 kΩ series + MCU-side 15 kΩ pull-down`, common GND 조건에서 수행했고 PB4/PB5 분리 상태의 HIGH는 MG540-A/B A/B 모두 3.06~3.07 V였다. 정확한 LOW, pulse shape, A/B phase timing, powered-motor noise와 회로형식은 아직 계측하지 않았다.

2026-09-23에는 같은 1kΩ+15kΩ 회로를 영구 만능기판에 납땜하고 저항 8곳·전원 6검사와
두 JENC +5.05V를 사용자 보고로 통과했다(report 28). TEL400 정지 CPS0은 STM 부팅 4.2초 이후다.
실제 엔코더 연결과 새 배선의 LOW/HIGH·수동 회전 검증은 남아 있으므로 기존 CONDITIONAL PASS를
새 영구 경로 또는 powered-motor 조건의 전체 PASS로 확대하지 않는다.

`REQ-ENC-002 PARTIAL`은 TIM3 `PB4/PB5`와 TIM5 `PA0/PA1`에 두 encoder를
동시에 연결한 motor-off 시험에서 독립 count, 양방향 부호와 출력축 1회전당
약 1560 count를 확인하고, 2026-07-29에는 16-bit/32-bit modular delta와
wrap-safe 누적 count를 runtime에서 확인한 범위다. 2026-07-30 방향별 50회전
보정은 `1559.96~1560.02 counts/output rev`로 수렴해 firmware 상수를 `1560`으로
확정했다. 같은 날 A=right/TIM5, B=left/TIM3를 encoder-side vehicle mapping으로 확정하고
전진 양수 규칙에 맞춰 TIM3/left production CPS만 부호 반전했다. Powered-motor
noise와 actual waveform/filter가 미검증이므로 요구사항 전체 상태는 계속
`PARTIAL`이다.

`REQ-ENC-003 PASS`는 nominal 100 ms 주기의 wrap-safe counts/s가 STM32 production
UART `TEL`의 `left_cps/right_cps`에 포함되고 ESP32 structured parser까지 도달한
범위다. Main power ON, output hook `0U`, commanded output zero의 독립 손회전에서 A -> TIM5/`right_cps`, B ->
TIM3/`left_cps`, clockwise positive, counter-clockwise negative, inactive field zero와
stop-to-zero를 확인했다. 2026-07-30에는 실제 vehicle side와 forward-positive
production sign도 별도 operator hand-rotation으로 확인했다. 이 PASS는 encoder
datasheet PPR/gear-ratio 분리 검증, wheel-speed calibration 또는 active
PWM/motor-current noise를 의미하지 않는다.
2026-07-30에는 `mRPM = trunc(CPS * 60000 / 1560)` self-test가 통과했고, 305개
dynamic dual row의 610 channel sample에서 formula와 direction mismatch가 0이었다.
External tachometer 기준 절대 RPM 정확도는 아직 검증하지 않았다.

</details>

## 관련 문서

- [현재 작업 현황](../handoff/CURRENT_SESSION_CONTEXT.md)
- [9/29 문서 개편 기록](../progress/2026-09-29_progress.md)
- [로직 전원 시험](25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md)
- [T004 시험](26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)
- [T005A 시험](27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md)
- [엔코더 조정부 검사](28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md)
- [좌우 배치·손회전 검사](29_Vehicle_Side_Mapping_Correction_and_Hand_Rotation_Check_2026-09-26_ko.md)
- [실제 엔코더·전력단 검사](30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md)
- [단일 모터 구동 시험](31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md)

- [`../plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`](../plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md)
- [`../progress/2026-08-30_progress.md`](../progress/2026-08-30_progress.md)
- [`../progress/2026-08-25_progress.md`](../progress/2026-08-25_progress.md)
- [`../plans/00_Project_Master_Plan_To_Final_MVP_ko.md`](../plans/00_Project_Master_Plan_To_Final_MVP_ko.md)
- [`01_UART_MVP_Requirements_ko.md`](01_UART_MVP_Requirements_ko.md)
- [`02_UART_MVP_Verification_Matrix_ko.md`](02_UART_MVP_Verification_Matrix_ko.md)
- [`03_UART_MVP_Test_Report_2026-07-09_ko.md`](03_UART_MVP_Test_Report_2026-07-09_ko.md)
- [`04_ESP32_STM32_UART_Bridge_Verification_Plan_ko.md`](04_ESP32_STM32_UART_Bridge_Verification_Plan_ko.md)
- [`18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md`](18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md)
- [`19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md`](19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md)
- [`20_P03_Command_Timeout_Disarmed_Rearm_Target_Runtime_Test_Report_2026-08-28_ko.md`](20_P03_Command_Timeout_Disarmed_Rearm_Target_Runtime_Test_Report_2026-08-28_ko.md)
- [`23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md`](23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md)
- [`24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md`](24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md)
- [`../../01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md`](../../01_System_Architecture/11_System_Block_Diagram_and_Interface_Map_ko.md)
- [`../../01_System_Architecture/12_Power_Distribution_and_Safety_Architecture_ko.md`](../../01_System_Architecture/12_Power_Distribution_and_Safety_Architecture_ko.md)
- [`../../01_System_Architecture/16_Control_Loop_and_State_Machine_ko.md`](../../01_System_Architecture/16_Control_Loop_and_State_Machine_ko.md)
- [`../../01_System_Architecture/18_Fault_Model_and_Safety_Cases_ko.md`](../../01_System_Architecture/18_Fault_Model_and_Safety_Cases_ko.md)
- [`../../02_Hardware_Validation/README.md`](../../02_Hardware_Validation/README.md)
- [`../../08_Mechanical_Design/README.md`](../../08_Mechanical_Design/README.md)
