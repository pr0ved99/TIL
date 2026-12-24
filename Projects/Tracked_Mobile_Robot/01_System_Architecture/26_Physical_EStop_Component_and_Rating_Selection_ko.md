# Physical E-stop Component And Rating Selection

**12/24 · S0 판정 범위**　[전단 단독 시험](../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/README.md)에서 S0 해제 후 STM32 잠금 유지, 두 보드 재기동과 S0 재잠금 신호를 확인했다. 모터 B+선을 분리했으므로 이 시험으로 부하 차단 시간이나 정지 거리를 판정하지 않는다.

**12/23 · 1호 시험 배선**　11월의 87번 직결 구성을 변경했다. K1 87번과 후단 감지 퓨즈선이 와고에 남고, MDD10A B+선의 와고 쪽 끝은 C-15부터 분리·절연했다. F1 10 A, F2 1 A, J7·J8 각 분기 1 A다. [위치도](../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_K1_preflight.html#mount) · [검증 60](../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md). 변경 후 모터 부하 상태의 차단 동작과 보호협조는 미확인이다.

**11/20 비실물 대조:** [결과46](../docs/verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md) — 부품/선재 기록과 계산·기존 시험 대조 완료. 현재 남은 설계/기록 수용과 실물 증거를 구분하며 이전 날짜의 다음 작업을 재실행하지 않는다.


**11/20 사용자 범위 변경:** 배선 길이 측정과 그 길이에 따른 전압강하 계산을 이번 MVP/T001 필수 설계 검토에서 삭제했다. 미실시/미완료 항목이나 구동 선행 조건으로 남기지 않고, 다른 이름의 추가 측정·자동 후속 과제로 복원하지 않는다. 기존1m 예시 계산과3% 목표는 과거 참고 자료이며 현재 합격 기준이 아니다. XT60 음극→GND 버스바는11/20 사용자 확인16AWG, GND 버스바→MDD B−도 기존 기록16AWG다. 굵기 확인을 길이·온도·전압강하 시험 완료로 확대하지 않는다.

**11/19 기존 압착부 고정 관측:** 기존 K1 압착부 손당김 시 미분리 사용자 보고를 보존한다. 앞선14AWG 적용은 아래 최신 양쪽12AWG 확인으로 정정한다. 같은 검사를 반복하거나 새 공구 구매 근거로 쓰지 않는다. [관측 기록](../docs/progress/2026-11-19_progress.md).

**11/19 공구 실물 식별 갱신:** 사용자 첨부3장으로 **STAREXON SR-CP5220 본체/WX-03B 다이**, 홈 표기0.5–1/1.5–2.5/4–6을 확인했다. 아래 `VH-30J`는 당시 주문/기록상의 명칭으로 보존하며 현재 공구 식별 미결을 반복하지 않는다. 특정 K1 단자의 압착 적합성은 별도이고 새 공구 구매·재촬영·새 시험은 지시하지 않았다. [구매안 §9.6](../docs/plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md#96-최신-사용자-요청--k1-추가-구매안-비교).

**11/19 당시 구성 정정:** **+버스바→K1 30번은12AWG, K1 87번→MDD10A B+도 중간 접속 없는12AWG**로 사용자 확인됐다. 새 배선 변경이 아니다.280756-4 지정 도체 범위12–10AWG에 포함되므로14AWG 불일치 지적과 이에 따른 선재/단자/압착기 추가 구매·교체 요구를 철회한다. 기존 손당김 미분리 보고는 보존하고 반복하지 않는다. 아래14AWG 상품·외경3.1~3.2mm·교체 검토는 정정 전 이력으로 현재 두 구간에 적용하지 않는다. 전체 접속부 수용 PASS로 확대하지 않는다. [최종 정정 §9.9](../docs/plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md).

**2026-11-19 제한적 재검토 승인:** 사용자는 “두 묶음만 다시 검토하자”라고 답했다. K1 전력 접속부의 단자·선재 적합성과 전원 차단·실제 정지 판정 기준만 재개한다. [현재 실행안](../docs/plans/2026-11-19_to_20_MVP_Closeout_Plan_ko.md#9-남은4항목을-pass로-닫기-위한-실행안). 아래10/17 제외는 당시 이력이며 이번 두 범위 외에는 유지한다. TE 공식 제품 항목에서280756-4의12–10AWG와962835-3의17–13AWG를 재확인했으나 후자의 VCF7 소켓 호환/압착 적합성·구매는 미확정이다.

**11/19 선재 정보 추가:** 사용자 보고는 실리콘14AWG/직경1.78mm/단면적2.07(원문 mm)/0.02Ω/m/55.6A/−60~+200°C다. 도체 단면적2.07mm²로 해석하면 후보962835-3의1.03–2.62mm² 안에 있지만, 직경1.78mm의 의미는 미확인이다. TE 제품 페이지의 `Dimensions → Compatible Insulation Diameter Range`는962835-3에서2.4–3.7mm,280756-4에서3.4–5.1mm로 재확인했다. 실제 피복 외경·소켓 잠금·압착 조건의 수용이나55.6A 설치 정격 채택은 아니다. 현재 해소안과 다음 입력은 위 실행안 §9.4를 따른다.

**11/19 외경 추정 반영:** 사용자 “3.1~2mm”를 피복 포함 약3.1~3.2mm라는 뜻으로 해석했다. 이 가정에서14AWG/약2.07mm²·외경은962835-3의 도체/피복 지정 범위에 포함된다. 기존280756-4는 도체 범위와 피복 하한3.4mm 모두에 맞지 않는다. 판단은 선재 치수 대조 범위이며 소켓/압착 수용이나 설치 완료가 아니다.14AWG 유지+적합 단자 검토를 우선하며 추가 외경 캡처를 필수로 요구하지 않는다.

**도면 동기화 · 2026-11-07:**

이 문서와report18/19/24/25/30에기록된부품정체성을MVP RevB기능도면에반영했다. [설계29 대조표](../09_Electrical_Design/29_MVP_Drawing_Identity_Reconciliation_2026-11-07_ko.md). 새부품선정/실물/정격판정변경은없으며기능핀과실물핀의차이를유지한다.

> 문서 역할·상태 대조: **2026-09-30** — 부품 선정·정격 근거·잔여 수용 조건. 조립/제한 시험 완료와 정격 release를 구분한다.
> [현재 구현·검증 범위와 문서 안내](README.md) · [최신 검증 판정](../docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md). 날짜별 과거 수치·판정은 당시 기록이다.

**11/20 T001 재개:** [대조45](../docs/verification/45_T001_Design_Prerequisite_Closure_2026-11-20_ko.md)를 기준으로 기존 선행 조건을 순서대로 닫는다. Littelfuse PCN A0039B Attachment A(2012-10-15,p.1)는257/287 시리즈의257 하우징 각인이 공통이라고 명시한다. 각인 차이만으로 주문 불일치라고 보는 사유는 해소했다. 정확한 납품 SKU·보호협조 전체 수용은 별도이며 아래 날짜별257/287 의심 기록은 당시 이력이다. K1 양쪽12AWG 정정과 정량 전류/열의 후속 분리도 유지한다.

## 목적

이 문서는 Step 6 기능 회로를 실제 부품과 정격으로 구체화하는 Step 7 정본이다.

```text
REQ-ESTOP-001~020
-> CD-ESTOP-001~007
-> 이 문서의 SD-ESTOP-001~006
-> Step 8 KiCad RevB/ERC
-> T-ESTOP-001~007
```

Step 7의 목표는 catalog 제목의 전류값만 보고 부품을 고르는 것이 아니다. 각 부품에 대해
최대 부하, 최소 적용 부하, DC make/break, coil voltage, 온도, 배선과 fuse coordination을
같이 검토한다.

## 현재 판정

2026-09-30: 부품 선정·조립/제어 subset에 더해 report 25 conditioned 전압 기능과 [report 26 T004](../docs/verification/26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md)가 있다.
전체 T005A PARTIAL, K1 단자/AWG 편차·clamp timing·부하/열·실모터 S0 정지 등 잔여 조건은 유지한다.
F1=10 A/F2=1 A는 사용자 확인이며 exact physical marking·정격 coordination 전체 수용과 구분한다.
부품별 완료 증거는 [검증 매트릭스](../docs/verification/05_Final_MVP_Requirements_and_Verification_Matrix_ko.md)와 해당 보고서를 연결한다.

### 2026-09-05까지의 선정·조립 판정 기록

```text
Step 7 overall: PARTIAL / ASSEMBLED UNPOWERED AND MOTOR-DISCONNECTED CONTROL-ONLY SUBSETS PASS / FORMAL POWERED GATES OPEN
S0 emergency-stop actuator: RECEIVED AUTONICS SF2ER-E2R2B-A / 2NC-LATCH + ASSEMBLED 6P TRUTH TABLE PASS / POWERED S0-B OPEN
S2 manual re-enable switch: IDEC ABW110G / ASSEMBLED 6P MOMENTARY-NO + NOMINAL K2/K1 CONTROL-ONLY PASS; FM-ESTOP-014 POST-MVP RESIDUAL RISK
K2 control/seal-in relay: PANASONIC TX2-12V / BOTTOM-VIEW COIL POLARITY CORRECTED / 9-COM->8-NO HOLD + 4-COM->5-NO K1 ENABLE CONTROL-ONLY PASS / TIMING AND LOW-VOLTAGE GATE OPEN
S0-B sense conditioner: VO617A-3 DIODE/ISOLATION UNPOWERED SCREEN PASS / POWERED CONDITIONED PATH OPEN / DIRECT PC7 PARTIAL ONLY
K1 motor-power relay: TE V23134J1052D642 / 18 AWG COIL + 14 AWG MAIN + P6KE ASSEMBLED / 91~92.4-OHM COIL AND MOTOR-DISCONNECTED CONTROL-ONLY PASS / AWG DEVIATION, LOAD, THERMAL AND TIMING OPEN
F2 control fuse: RECEIVED 0287001.PXCN 1 A ATOF + FHAC0001ZXJA / OPERATOR-REPORTED UNPOWERED CONTINUITY PASS / MARKING AND COORDINATION OPEN
F1/main wire/connectors: F1 HOLDER/FUSE NO-POWER SCREEN PASS / POWERED MEASUREMENT GATE OPEN
K1/K2 coil clamps: P6KE16CA-E3/54 RECEIVED / K1 85-86 PARALLEL ASSEMBLY AND CONTINUITY PASS / CLAMP ENERGY AND RELEASE-TIME OPEN
6P operator connector kit/18 AWG: FIRST ARTICLE + FULL ASSEMBLY / CAVITY PAIRS, CONTINUITY, ISOLATION AND RETENTION OPERATOR-REPORTED PASS
Crimp tooling: VH-30J/WX-03B / 18 AWG FIRST-ARTICLE AND 6P ASSEMBLY USE PASS / K1 MAIN-TERMINAL RELEASED-WIRE RANGE OPEN
ADC divider/clamp/bleed values: NOT SELECTED
Motor-energy release: NOT APPROVED
```

이 판정은 부품 선정과 2026-09-05까지의 assembled unpowered/control-only subset을 구분해
기록한 것이다. Formal powered sense/firmware test, full `T-ESTOP-005A`, load/thermal/timing 또는
motor 시험을 통과했다는 뜻은 아니다.

2026-08-28의 received-component 판정은 report 19에 적힌 무전원 항목만 통과했다는 뜻이다.
통전, 실제 회로 통합, 부하, rail-off 또는 motor-energy PASS가 아니다. S2 `ABW110G`와
`P6KE16CA-E3/54` x3는 도착·선별됐다. 당시 미실시였던 `VH-30J + WX-03B`의 18 AWG
first-article과 6P 조립/continuity/isolation/retention은 이후 operator-reported PASS로
갱신됐다. K1 14 AWG main termination 편차와 powered/load evidence는 별도 OPEN 항목이다.

## 근거와 주장 경계

- Emergency-stop actuator와 contact block은 제조사 공식 lineup/specification을 사용한다.
- Relay는 AC 또는 resistive headline current를 motor interrupt rating으로 대체하지 않는다.
- Manufacturer motor current, fuse curve, DC motor-load relay data와 installed harness 근거를
  함께 닫기 전 K1, F1, main wire와 terminal을 최종 승인하지 않는다.
- 이 설계는 ISO 13850, IEC 60204-1과 IEC 60947-5-5의 원칙을 참고하지만 산업 안전 인증,
  PL, SIL, Category 또는 표준 전체 적합성을 주장하지 않는다.
- K2와 optocoupler는 no-auto-restart와 진단 신호를 구현하는 일반 부품이며 safety relay 또는
  safety-rated input이 아니다.

사용한 제조사 공식 자료:

- [Omron A22NE lineup](https://www.ia.omron.com/products/family/1111/lineup.html)
- [Omron A22NE specifications](https://www.ia.omron.com/products/family/1111/specification.html)
- [Schneider XB4/XB5 contact-block selection](https://www.se.com/us/en/faqs/FA321024/)
- [Schneider ZBE1016 low-power contact block](https://www.se.com/kr/ko/product/ZBE1016/)
- [Panasonic TX2-12V product page](https://na.industrial.panasonic.com/products/relays-contactors/mechanical-signal-relays/signal-relays/series/11597/model/12000)
- [Vishay VO617A datasheet](https://www.vishay.com/docs/83430/vo617a.pdf)
- [TE Connectivity V23134J1052D642 / 1393304-9 product page](https://www.te.com/en/product-1393304-9.html)
- [TE Connectivity F7 relay datasheet, Rev.2607](https://www.te.com/commerce/DocumentDelivery/DDEController?Action=srchrtrv&DocFormat=pdf&DocLang=English&DocNm=V23134X0000A002&DocType=Data+Sheet&PartCntxt=1393304-9)
- [Panasonic ACA14535 product page](https://industry.panasonic.com/global/en/products/control/relay/vehicle/number/aca14535)
- [Littelfuse ATOF 287 series datasheet](https://www.littelfuse.com/assetdocs/littelfuse_datasheet_287_atof_r2.7.pdf?assetguid=43dcdce8-8ca2-426f-8998-7e566f048d40)
- [Cytron MDD10A official FAQ](https://www.cytron.io/index.php?back=aHR0cHM6Ly93d3cuY3l0cm9uLmlvL2MtaW5kdXN0cnkvYW1wcC0xMGFtcC01di0zMHYtZGMtbW90b3ItZHJpdmVyLTItY2hhbm5lbHMjcHJvZHVjdC1mYXFz&product_id=35006&route=amp%2Fproduct%2Ffaq)
- [Alpha Wire conductor resistance chart](https://cdn.belden.com/-/media/Project/AlphaWire/AlphaWire/Content/Part-Number-Color-Codes/AWG-Conversion.pdf)
- [Panasonic ACW212 product page](https://na.industrial.panasonic.com/products/relays-contactors/mechanical-power-relays/lineup/automotive/series/2926/model/3108)
- [Schneider RPF2AJD product page](https://www.se.com/us/en/product/RPF2AJD/)
- [Schneider RSB2A080JD datasheet](https://iportal.se.com/Contents/docs/SQD-RSB2A080JD_DATA%20SHEET.PDF)

## Step 7에서 발견한 구조 문제

### 대전류 K1 접점은 저전류 자기유지 접점이 아니다

Step 6 초기안은 K1의 두 번째 NO 접점으로 K1 coil을 자기유지하려 했다. 그러나 검토한
대전류 relay의 최소 switching load가 실제 coil current보다 컸다.

| Candidate | Relevant official data | Step 7 interpretation |
| --- | --- | --- |
| Schneider `RPF2AJD` | 12 V coil, 2NO, 1.7 W, minimum switching current 500 mA | Coil current 약 142 mA가 500 mA보다 작아 두 번째 pole의 자기유지를 공식 조건으로 지지하지 못함 |
| Panasonic `ACW212` | 12 V, 2 Form A, coil 117 mA, minimum switching load 1 A at 14 VDC | 117 mA 자기유지 load가 최소 switching load보다 작음 |

Maximum contact current를 넘지 않는 것만으로는 충분하지 않다. 너무 작은 부하는 접점막을
안정적으로 파괴하지 못해 접촉 불량이 생길 수 있다. 따라서 K1의 두 번째 power pole을
자기유지용으로 사용하지 않는다.

### S0-B의 3.3 V direct dry-contact도 공식 최소 부하를 만족하지 못한다

Omron A22NE의 minimum applicable load는 `1 mA at 5 VDC`다. Step 6 초기안의
`3.3 V pull-up -> S0-B -> GND`는 전압 조건이 공식 최소 적용 조건보다 낮다. 그래서
S0-B에는 5 V에서 약 5 mA가 흐르는 contact-wetting loop를 사용하고, PC7은
optocoupler transistor로 level translation한다.

## Selection decisions

### `SD-ESTOP-001`: K2가 자기유지와 K1 coil permission을 분리한다

```text
VBAT_PROTECTED
  -> F2
  -> S0-A NC
  -> ESTOP_CONTROL_PERMISSION
       +-> [S2 NO OR K2-HOLD-NO]
       |    -> K2 coil
       |    -> PWR_GND
       |
       +-> K2-K1-ENABLE-NO
            -> K1 coil
             -> PWR_GND
```

현재 offboard/as-built control entry는
`S1 OUT -> F2 -> 6P.1 -> S0-A NC -> 6P.2 -> board JESTOP.2`다. Board-side JESTOP.1은
사용하지 않으며 JESTOP.1-2 jumper도 없다. K2의 actual contact mapping은
`9(COM) -> 8(NO) = seal-in`이고 actual pin 8은 `K2_COIL_P`,
`4(COM) -> 5(NO) = K1 enable`이고 actual pin 5는 `K1_COIL_P`다.

동작은 다음과 같다.

1. S2가 정상 해제/open이고 S2 loop에 cross-short가 없는 initial power-up에서는 K2가 OFF라 K1도 OFF다.
2. S2를 누르면 K2 coil이 energize된다.
3. K2 pole 1이 S2를 우회해 K2 자신을 hold한다.
4. K2 pole 2가 K1 coil을 energize한다.
5. S0-A가 열리면 K2와 K1 coil의 공통 permission이 제거된다.
6. 같은 nominal 조건에서는 S0를 release하거나 전원이 복구돼도 K2가 OFF이므로 다시 S2를 눌러야 한다.

이 구조는 `REQ-ESTOP-011`의 “documented equivalent preserving the same behavior”에
해당한다. MCU는 K2 또는 K1을 energize하는 경로에 포함되지 않는다.

그러나 S2 stuck-closed 또는 `J_S2` 5-6 short이면 S0 release/initial power/power restore에서
K2/K1가 자동 energize될 수 있다. 이는 `FM-ESTOP-014`의 current-RevB design gap이다.
Firmware가 `DISARMED`에서 PWM zero를 유지하는 것은 별도 motion-inhibit layer일 뿐 motor
rail의 hardware no-auto-reenable PASS 근거가 아니다.

### `SD-ESTOP-002`: S0 actual procurement는 Autonics `SF2ER-E2R2B-A`다

2026-08-19 실제 주문품은 Autonics `SF2ER-E2R2B-A`다. 2026-08-28 사진에서 본체
`SF2ER-E2R2B`, actuator `AE21R`, contact block `SFEA-CB`, `NC`, terminal `.1/.2` 두 개를
확인했다. Released 상태에서 두 NC pair 모두 도통, button press/latch 상태에서 두 pair 모두
open이었고 deliberate release 뒤 원상복귀까지 무전원 기능 screen을 통과했다. 주문 suffix
`-A`는 본체 각인에서 직접 확인되지 않았으므로 포장/주문 trace 대조가 남는다. 이후 6P를 통한
S0-A/S0-B released/pressed truth table와 pair isolation은 operator-reported PASS했지만 powered
S0-B conditioner와 loaded DC 동작은 아직 release하지 않는다. 아래 Omron 표는 초기 Step 7 비교
benchmark로 보존하며 actual build part를 뜻하지 않는다.

| Item | Official value | 판단 |
| --- | --- | --- |
| Actuator | Red, 40 mm, latching, turn reset | Emergency-stop 조작과 deliberate release 구분에 적합 |
| Contacts | 2NC | S0-A hardware cut와 S0-B monitoring 분리 가능 |
| Direct opening | NC model certified direct opening | 일반 pushbutton보다 목적 적합성이 높음 |
| Standards | EN 60947-5-1 direct opening, EN 60947-5-5 listed | 표준 원칙을 반영한 actuator 근거로 사용 |
| DC rating | DC-13 1 A at 30 VDC; DC-12 2 A at 30 VDC | 약 0.15 A 이하 control loop 후보에 충분한 여유 |
| Minimum load | 1 mA at 5 VDC | S0-B를 5 V/약 5 mA loop로 변경해야 함 |
| Protection | IP65 oil-resistant | Prototype enclosure의 기본 환경 저항 근거 |

Autonics 입고 후에는 판매처 제목이 아니라 actual marking과 official 자료로 두 NC terminal,
panel cutout와 rear depth를 다시 확인한다.

### `SD-ESTOP-003`: S2 actual procurement는 IDEC `ABW110G`다

2026-08-19 실제 주문품은 IDEC `ABW110G`다. 입고품 terminal `3-4`는 released-open,
pressed-closed와 release 뒤 momentary-return 무전원 선별을 통과했다. 6P pin 5/6을 통한
assembled truth table와 motor-disconnected K2/K1 deliberate re-enable도 operator-reported PASS했다.
DC low-current contact drop, bounce와 formal full `T-ESTOP-005A`는 계속 미검증이다. 아래 Schneider 조합은
초기 Step 7 저전력-contact 비교 benchmark이며 actual build part가 아니다.

우선 조합은 `ZB5AA3` green flush spring-return head, `ZB5AZ009` fixing collar와
`ZBE1016` gold-flashed screw-clamp 1NO low-power contact block이다. Standard contact가 포함된
complete `XB5AA31`보다 약 9~13 mA K2 coil load에 목적 적합성이 높다.

Schneider의 공식 contact-block selection은 `ZBE1016`을 “special contact block for low
power switching”으로 분류한다. 다만 현재 확보한 공개 자료에서 exact minimum switching
capacity 수치까지 닫지 못했으므로, 해당 수치가 K2 worst-case coil load보다 낮다는 공식
자료를 확보하거나 actual contact-drop/반복 동작을 검증하기 전에는 구매 승인하지 않는다.

현재 병렬 seal-in topology에서 S2 stuck-closed 또는 `J_S2` 5-6 short는 S0 release/전원 복구
시 K2/K1 자동 재인가를 일으킬 수 있다. 이 known failure는 `FM-ESTOP-014`로 유지하고
post-MVP `T-ESTOP-005B`에서 mitigation/fault injection으로 닫는다. MVP `T-ESTOP-005A`는
무전원 검사로 healthy/released가 확인된 S2와 short 없는 harness의 nominal 기능만 승인한다.
따라서 `005A PASS`는 single-fault tolerance나 산업 안전 적합성을 의미하지 않는다. Green
colour는 “run command”가 아니라 “motor-rail hardware re-enable request”라는 panel label과
함께 사용한다.

### `SD-ESTOP-004`: K2는 Panasonic `TX2-12V`를 우선 후보로 한다

| Item | Official value | Circuit use |
| --- | --- | --- |
| Contact arrangement | 2 Form C | NO pole 1 self-hold, NO pole 2 K1 coil permission |
| Coil | 12 V, 140 mW | Nominal current 약 `11.7 mA` |
| Pick-up | Nominal의 75% 이하 | 최대 9.0 V에서 pickup |
| Contact capacity | 2 A at 30 VDC resistive | K2/K1 coil current보다 큼; inductive clamp 검토는 별도 |
| Minimum switching capacity | 10 uA at 10 mVDC | K2 self-hold current보다 충분히 낮음 |
| Construction | Sealed, PCB terminal | Control PCB/perfboard footprint와 mechanical retention 필요 |

계산:

```text
I_K2_NOM = 0.140 W / 12 V = 11.7 mA
R_K2_EQ  = 12 V / 11.7 mA ~= 1.03 kohm
I_K2_AT_9V ~= 8.75 mA >> 10 uA minimum switching capacity
```

다만 battery, F2, S0-A와 harness drop를 포함한 `V_K2_COIL_MIN`이 9.0 V 이상인지 아직
입증하지 않았다. System undervoltage stop threshold가 확정되기 전까지 K2는
powered-use release `HOLD`다.

2026-08-24 입고한 두 샘플의 coil resistance는 `1.025 kOhm`, `1.035 kOhm`으로 official
`1.028 kOhm +/-10%` 범위 안이었다. Bottom-view 기준 두 샘플 모두 무전원 `3-4`, `10-9`
closed, `4-5`, `9-8` open이었고 coil-contact isolation도 확인했다. 따라서 incoming
no-power screen은 `2/2 PASS`지만 powered pickup/dropout, K1 coil switching, clamp와 release
time은 `NOT TESTED`다.

2026-09-05 통합 시험에서 datasheet pin diagram이 **bottom view**인데 frozen perfboard
reference를 component-side pin 번호처럼 읽어 K2 polarized coil pin 1/12가 반대로 연결된 것을
확인했다. Actual component side는 상단 좌→우 `12, 10, 9, 8`, 하단 좌→우
`1, 3, 4, 5`이며 dimple 쪽 좌하단이 pin 1(+)다. Coil을 actual pin 1(+)=`K2_COIL_P`,
pin 12(-)=GND로 수정했다. Contact Net은 정확히 `9(COM)->8(NO)=seal-in`, actual pin 8
`C41,R19`=`K2_COIL_P`; `4(COM)->5(NO)=K1 enable`, actual pin 5
`C41,R21`=`K1_COIL_P`다.

수정 후 S2 press/release에서 `JK1COIL.1` 약 `12.19 V` 유지, S0/S1 cut에서 drop,
release/power restore만으로 재인가되지 않는 motor-disconnected nominal control-only subset을
통과했다. 이는 nominal-voltage functional evidence이며 `V_K2_COIL_MIN`, pickup/dropout margin,
contact drop, clamp stress와 release time을 닫지 않는다.

검토 후 제외/보류한 대안:

| Part | 판정 | 이유 |
| --- | --- | --- |
| Schneider `RSB2A080JD` | 보류 | 2CO/12 V coil은 적합하지만 공식 minimum switching voltage가 12 V여서 방전 중 3S 조건을 직접 지지하지 못함 |
| Schneider `RPF2AJD` | K2/K1 자기유지용 제외 | Minimum switching current 500 mA가 coil load보다 큼 |

### `SD-ESTOP-005`: S0-B는 5 V optocoupler conditioner를 사용한다

```text
ESTOP_SENSE_5V
  -> R_OPTO_LED
  -> S0-B NC
  -> VO617A-3 LED
  -> LOGIC_GND

STM32 3V3
  -> R_PC7_PULLUP
  -> ESTOP_SENSE / PC7
  -> VO617A-3 transistor
  -> LOGIC_GND

healthy/closed = PC7 LOW
pressed/open, wire break or 5 V loss = PC7 HIGH
```

Vishay `VO617A-3` DIP-4를 prototype 우선 후보로 한다. `-3` CTR group은 5 mA input에서
충분한 transistor sink margin을 제공하는 방향으로 선택했다.

초기 계산 후보:

```text
V_SENSE_5V_MIN = 4.75 V        # 5 V rail tolerance assumption, 아직 측정 필요
V_F_MAX_DESIGN = 1.6 V         # datasheet worst-case design input
R_OPTO_LED      = 680 ohm
I_LED_MIN       = (4.75 - 1.6) / 680 = 4.63 mA

R_PC7_PULLUP    = 10 kohm
I_PC7_SINK      = 3.3 / 10k = 0.33 mA
```

`I_LED_MIN`은 A22NE의 1 mA at 5 V minimum-load current보다 크다. 그러나 5 V rail tolerance,
VO617A exact suffix/CTR/temperature, PC7 threshold, RC/debounce와 measured LOW/HIGH voltage를
Step 8/9에서 확인하기 전까지 `680 ohm`과 `10 kohm`은 회로도 후보값이다.

2026-08-24 실제 후보 저항 한 개씩은 `670.1 ohm`, `9.97 kohm`으로 측정돼 nominal
`680 ohm`, `10 kohm` 5% 범위에 들어왔다. Direct PC7 jumper 시험은 open 약 `3.3 V`, GND
연결 LOW와 firmware latch/reject/reset을 확인했다. 2026-08-28 VO617A-3는 diode mode
pin 1->2 표시 `955`, reverse 2->1 OL/no-beep였고 input 1/2와 output 3/4 사이 모든 조합이
무전원 open이었다. 이는 LED polarity와 기본 isolation screen일 뿐 CTR, 5 V/680 ohm LED
current, transistor saturation, external 10 kohm pull-up과 PC7 LOW/HIGH margin을 검증하지 않는다.

이 channel은 S0-B open/wire break/5 V loss를 safe direction인 HIGH로 만든다. Optocoupler
transistor short, PC7 short-to-GND와 S0-B stuck-closed는 false healthy 잔여 고장으로 남으며
session press test와 K1 downstream rail comparison으로 관리한다.

### `SD-ESTOP-006`: K1/F1/main path는 manufacturer current와 보호협조로 좁힌다

K1는 두 motor의 전류를 동시에 make/carry/break한다. 필요한 최소 입력은 다음과 같다.

```text
I_MOTOR_CONT_TOTAL = I_LEFT_CONT + I_RIGHT_CONT
I_MOTOR_START_TOTAL = I_LEFT_START + I_RIGHT_START
I_MOTOR_STALL_TOTAL = I_LEFT_STALL + I_RIGHT_STALL
I_MOTOR_WORST = max(documented simultaneous start/stall/current-limit case)
```

K1 승인에는 최소 다음이 필요하다.

```text
K1 continuous DC current after temperature derating > I_MOTOR_CONT_TOTAL
K1 motor-load make capability >= I_MOTOR_START_TOTAL
K1 DC break capability >= declared E-stop break current
K1 terminal/wire/fuse coordination documented
K1 release/clamp timing <= T_K1_OPEN_MAX
```

현재 비교 benchmark:

| Part | Useful official evidence | Current disposition |
| --- | --- | --- |
| TE `V23134J1052D642` / `1393304-9` | 1 Form A NO, 12 V/90 ohm coil, 16 VDC maximum switching, continuous limiting 70 A at 23 C/50 A at 85 C/30 A at 125 C, 240 A make/70 A break | 18.9 A envelope numerical PASS. 18 AWG coil/14 AWG main/P6KE assembled, `91~92.4 ohm` coil and motor-disconnected control-only operation PASS; 14 AWG vs `280756-4` AWG 12~10 deviation, motor-load waveform, voltage-drop/thermal and timing OPEN |
| Panasonic `ACA14535` | 1 Form A, 12 V, internal resistor, 20 A continuous at 80 C; 12 V motor load 120 A inrush/20 A steady for 100k operations | 두 motor 18.9 A 보수 envelope에 수치상 적합한 preferred electrical benchmark. 20 A 대비 여유가 작고 개인 판매 제한이 있어 procurement/bench hold |
| Panasonic `ACW212` | 2 Form A, 10~16 V coil range, 120 A/5 s carrying; high-output motor failsafe application | Carry evidence는 강하지만 published switch-off line이 200 A resistive 3회이고 welding terminal; 현재 K1 확정 근거로 부족 |
| Schneider `RPF2AJD` | 2NO, 12 V, nominal 30 A class | Official motor-load make/break evidence가 없고 minimum load도 자기유지와 불일치; K1에서 제외 |

Motor label `MG540P30_12V`와 encoder pinout 사진만으로는 current rating을 확정할 수 없었다.
그러나 2026-08-17 WHEELTEC 기술지원 회신으로 motor당 rated `1.44 A`, stall `9 A`,
rated power `15 W`, rated speed `280 rpm`, rated torque `2.6 kgf·cm`, stall torque
`10 kgf·cm`와 PWM `5~20 kHz`를 확보했다. 이 회신은 정식 데이터시트 원본이 아니라
제조사 지원 답변이며 starting current, terminal resistance, temperature/duty-cycle 상세는
여전히 없다. 근거 정본은
[`../assets/vendor/wheeltec/2026-08-17_mg540p30_12v_support_reply_ko.md`](../assets/vendor/wheeltec/2026-08-17_mg540p30_12v_support_reply_ko.md)다.

따라서 two-motor steady benchmark는 `2 x 1.44 A = 2.88 A`, simultaneous stall envelope는
`2 x 9 A = 18 A`로 계산을 시작할 수 있다. 다만 이 두 값만으로 K1을 구매 승인하지 않는다.
Starting pulse, MDD10A current limiting, fuse time-current, DC motor-load make/break, harness
temperature rise와 실제 current-limited bench evidence를 함께 닫아야 한다.

3S full-charge `12.6 V`에서 정지 DC motor 전류가 전압에 비례한다고 보수적으로 추정하면
motor당 `9 x 12.6 / 12 = 9.45 A`, 두 motor 합은 `18.9 A`다. 이 값은 실측이나 제조사
보증 상한이 아니라 K1 break와 main-path transient 평가에 사용하는 1차 설계 envelope다. MDD10A의
official `10 A continuous / 30 A peak per channel`는 9.45 A보다 높으므로, driver가 이 motor의
locked-rotor current를 더 낮게 제한한다고 가정하지 않는다.

Panasonic `ACA14535`는 20 A continuous at 80 C와 motor-load 120 A inrush/20 A steady life
test를 제공하는 비교 benchmark다. 실제 주문품은 TE `V23134J1052D642`다. TE의 가장 엄격한
listed temperature point인 125 C에서도 continuous limiting current가 30 A이므로 18.9 A는
63% utilization이며 수치상 통과한다. 12.6 V도 12 V version의 16 VDC maximum switching 아래다.

다만 TE 공개 endurance 예시는 주로 resistive load이고 프로젝트의 MDD10A input, 실제 motor
start/stall waveform과 배선 transient를 그대로 보증하지 않는다. 따라서 판정은
`UNPOWERED INCOMING PASS / NUMERICAL PASS / ASSEMBLED CONTROL-ONLY SUBSET PASS /
POWERED LOAD VALIDATION REQUIRED`다. Terminal/socket retention과 nominal control-only 30-87
동작은 확인했지만 released AWG coordination, clamp/drop-out timing, loaded voltage drop,
temperature와 actual motor rail-off를 확인하기 전 최종 release하지 않는다.

상세 계산 정본은
[`../09_Electrical_Design/10_K1_F1_Main_Path_Coordination_2026-08-18_ko.md`](../09_Electrical_Design/10_K1_F1_Main_Path_Coordination_2026-08-18_ko.md)다.

2026-08-16에는 WHEELTEC가 공개한 `R1/R3/R3X/TT` chassis 자료 묶음도 로컬에서 전수
검색했다. PDF 59개, 문서명 71개, ZIP 27개의 member/source text와 STP/DWG 등 loose
CAD/text 파일에서 `MG540`, `540P30`, rated/start/stall-current 계열 근거가 0건이었다.
미완료 표시가 남은 파일 2개는 serial terminal과 waveform-viewer 실행 파일이므로 이
결론에 영향을 주지 않는다. 이 자료 묶음 자체는 MG540 식별·전류 정격의 1차 근거로
채택하지 않는다. 이후 별도로 받은 2026-08-17 기술지원 회신이 rated/stall current 입력을
제공했지만, K1/F1 승인에는 위의 coordination 계산이 계속 필요하다.

## F2 control fuse preliminary calculation

K2 구조에서 F2가 정상적으로 운반하는 최대 steady current는 K2 coil과 K1 coil의 합이다.
K1 benchmark 중 더 큰 `ACA14535` coil을 사용하면:

```text
I_K2_12V  ~= 11.7 mA
I_K1_12V  = 130.9 mA
I_F2_NOM  ~= 142.6 mA
I_F2_AT_12V6 ~= 150 mA order
```

초기 계산에서는 `0.5 A time-delay`를 비교 후보로 두었다. 2026-08-24 prototype 구매
후보는 Littelfuse `0287001.PXCN` 1 A/32 VDC ATOF와 `FHAC0001ZXJA` holder로 변경해
주문했고 수령했다. 2026-08-28 operator-reported fuse/holder continuity와 가벼운 movement
screen은 통과했지만 exact 실물 marking 사진/원시 측정값은 저장소 evidence로 확보하지 못했다.
1 A는 약 0.15 A nominal coil load에 여유를 두고 control
harness short를 제한하는 후보이지, 아래 coordination을 이미 통과했다는 뜻은 아니다.
최종 선택은 다음을 동시에 만족해야 한다.

- 3S full charge와 coil tolerance에서 nuisance opening이 없다.
- K1/K2 clamp short, coil/harness short에서 control wire보다 먼저 제한한다.
- 제조사 time-current curve와 interrupt rating이 battery fault current에 적합하다.
- Fuse holder와 lead/terminal 정격이 fuse nominal current보다 작지 않다.

S0-A는 ON 상태에서 K1+K2 coil current를, S2/K2-HOLD는 K2 coil current를,
K2-K1-ENABLE은 K1 coil current를 운반한다. Step 8에서는 각 contact에 이 load label을
표시한다.

## F1, main wire와 connector provisional decision

2026-08-18 계산에서는 `18.9 A`를 two-motor worst-current amplitude 후보로 사용한다.

| Item | Provisional decision | Remaining release evidence |
| --- | --- | --- |
| F1 | 입고 fuse marking `LITTELFUSE / 257 / 32V / 10`, holder Littelfuse marking과 `GXL 12AWG SCL -LF-` lead; no-power screen PASS | Ordered `0287010.PXCN`과 actual `257` marking/curve identity 대조, start waveform, nuisance opening, battery prospective short current와 thermal test |
| K1 main terminal | TE socket/terminal identity PASS; coil 18 AWG와 main 14 AWG crimp/retention operator-reported PASS | `280756-4` documented AWG 12~10 대비 14 AWG 편차 해소, loaded contact resistance와 temperature rise |
| Main wire | AWG 14는 전기 계산 minimum baseline. 주문한 `280756-4`가 AWG 12~10용이므로 released common path는 AWG 12 우선 | Exact wire insulation/temperature/ampacity, bundling와 ambient. 왕복 길이/길이 기반 전압강하는11/20 사용자 결정으로 MVP 필수에서 삭제 |
| Per-motor branch | AWG 16 minimum candidate | Exact wire와 termination. Installed length는11/20 사용자 결정으로 MVP 필수에서 삭제 |
| Battery/K1/MDD10A connector | Common path 20 A 이상 DC-carry class를 출발 gate로 사용 | Exact official current/contact-resistance data, mating, keying와 strain relief |

10 A ATOF의 정상-load ratio는 `2.88/10 = 28.8%`이고, 18.9 A simultaneous-stall은
정격의 189%다. 공식 curve의 160% 지점은 0.25~50 s, 200% 지점은 0.15~5 s이므로
189%의 정확한 trip time을 임의 보간하지 않는다. F1은 downstream short/harness protection
후보이지 즉시 locked-rotor protection이라는 주장을 하지 않는다. 15 A로 올리면 18.9 A가
126%에 불과하므로, 10 A nuisance-opening 실측 원인을 규명하기 전 rating을 높이지 않는다.

Alpha Wire 예시 저항 `9.08 mΩ/m`를 사용하면 AWG 14 common 1 m 왕복 loop의 18.9 A
전압강하는 약 `0.172 V`, 손실은 약 `3.24 W`다. 12 V의 임시 3% drop target으로 계산한
최대 왕복 길이는 약 `2.10 m`다. 이 계산은 exact wire ampacity 또는 인증을 대신하지 않는다.

## Coil clamp MVP item과 post-MVP ADC open item

K1/K2 coil마다 coil 바로 옆에 독립 suppression function을 둔다. Plain diode를 자동 채택하지
않는다. Relay에 internal resistor/diode가 있으면 그것을 suppression function으로 기록하고
외부 clamp를 중복 장착하지 않는다. K1/K2 내부 suppression 유무, coil energy와 release-time
자료를 바탕으로 none, diode, diode+zener 또는 TVS를 선택하고 `T_K1_OPEN_MAX`를 scope로
확인한다.

Prototype external clamp 후보 `P6KE16CA-E3/54` 3개는 도착했고 exact `CA` marking,
polarity stripe가 없는 외관과 양방향 gross-short 무전원 선별을 통과했다. K1 85-86에는
bidirectional P6KE16CA를 병렬 설치하고 continuity/control-only drop subset을 확인했다. 이는
breakdown/clamp voltage, pulse energy, K2 suppression 또는 release-time 시험이 아니므로 clamp
전기적 release는 계속 OPEN이다.

PA4/PB0 divider는 post-MVP diagnostic option이다. 구현할 때는 `12.6 V`만 맞추고 끝내지
않으며, 다음 입력이 닫혀야 exact resistor, capacitor와 clamp를 승인한다.

- 3S full-charge tolerance와 rail transient design maximum
- STM32 absolute maximum과 ADC input range
- Divider Thevenin resistance와 selected ADC sample time
- Series/protection current under resistor short/open faults
- Filter settling time와 `T_RAIL_DECAY_MAX`
- USB/logic power가 있을 때 ADC clamp를 통한 backfeed

## Step 7 부품별 closure 추적

아래는 9/5까지의 선정·조립 기준점과 요구 증거다. S0-B 전압 기능은 report 25, firmware/PWM은 report 26으로 후속 보완됐다. 표에 남은 powered 항목 전체가 미실시라는 뜻은 아니며 부하·열·정격·전체 rail 수용은 별도다.

| Gate | 선정·조립 기준점 및 후속 확인 | 요구 증거·잔여 조건(이미 완료한 subset은 최신 보고서 참조) |
| --- | --- | --- |
| S0 exact model/contact topology | Received `SF2ER-E2R2B-A`; body/contact 2NC-latch와 assembled 6P S0-A/S0-B truth table/isolation PASS | Order suffix trace, powered S0-B와 loaded DC evidence |
| S2 exact assembly | IDEC `ABW110G`; 6P momentary-NO와 nominal K2/K1 control-only integration PASS | Formal `T-ESTOP-005A`; stuck-closed/5-6 short mitigation is post-MVP `005B` |
| K2 exact model | No-power screen 2/2, polarity-corrected nominal seal-in/drop/no-auto control-only PASS | `V_K2_COIL_MIN >= 9.0 V`, clamp-installed pickup/dropout timing과 contact drop |
| S0-B conditioner | report 25 conditioned voltage-function; report 26 T004 PWM/latch/reset/wire-open PASS | 전류·계측 근거 및 전체 전력단/실모터 정지 수용은 별도 |
| K1 | Exact contents/numerical PASS; 18 AWG coil/14 AWG main/P6KE assembly, `91~92.4 ohm` and control-only operation PASS | 14 AWG terminal-range deviation, clamp/dropout timing, motor-load/thermal/rail-off bench |
| F2 | Received 1 A ATOF/holder; operator-reported unpowered screen PASS | Exact physical marking capture and time-current/drop/thermal coordination |
| F1/main wire/connectors | F1 no-power screen PASS / powered conditional | Actual 257-vs-ordered identity, AWG 12 common/per-motor AWG 16, connector and start/thermal measurement |
| Coil clamps | `P6KE16CA-E3/54` identity screen; K1 85-86 assembly/continuity and control-only drop subset PASS | Clamp voltage/energy, K2 suppression and release-time capture |
| 6P connector kit/18 AWG | First article, full assembly, S0-A/S0-B/S2 intended pairs, isolation과 terminal retention operator-reported PASS | Permanent labels와 powered wire-open/cross-wire evidence |
| Crimp tooling | `VH-30J`/`WX-03B` 18 AWG first article와 6P assembly use PASS | K1 14 AWG main-terminal deviation closure and released common-path tooling/termination evidence |
| ADC networks | Deferred / post-MVP | Transient/input/source-impedance calculation and bench sweep; MVP blocker 아님 |

## 2026-10-17 제조사 자료 재검토

**이 절은 당시 검토 이력이다. 11/19 추가 구매안 비교가 사용자 요청으로 재개됐으며, 현재 선택/미결은 위 §9.6 링크를 따른다. 아래 과거 수용 조건 전체를 새 필수 시험으로 복원한 것은 아니다.**

- 기존 [280756-4](https://www.te.com/en/product-280756-4.html)는 12–10 AWG, 탭 9.53×1.22mm용이다. 현재 14 AWG는 단자의 지정 도체 범위를 벗어난다. 이는 압착 조합의 미결 사항이며, 14 AWG 자체의 허용 전류 부족을 확정한 것은 아니다. 사용자 14 AWG 유지 선택은 보존한다.
- 대체 검토 후보 [962835-3](https://www.te.com/en/product-962835-3.html)는 17–13 AWG, 탭 9.53×1.22mm, 피복 외경 2.4–3.7mm, 길이 27mm다. 기존 280756-4는 길이 29mm·피복 외경 3.4–5.1mm다. 탭 치수 일치만으로 VCF7-1000 소켓 호환을 승인하지 않는다. 소켓 도면의 삽입 깊이·랜스 걸림, 실제 선재 피복 외경, 지정 압착 공구/압착 조건과 전류 조건 대조가 남았다. **구매·교체 확정 부품이 아니다.**
- [Cytron 제품 페이지](https://sg.cytron.io/p-10amp-5v-30v-dc-motor-driver-2-channels)에서 연결한 [MDD10A User's Manual V2.0](https://docs.google.com/document/d/1ol8nICCTTw5dAHHE_hju08cCVH2GN5_Y3cGC6B4Gbas/edit)은 Rev2.0 입력 범위 5–30V를 제시한다. 이 범위를 전원 차단 수용 임계값으로 전용하지 않는다. 검토한 자료에서 `V_RAIL_OFF_MAX`를 정할 수 있는 수치화된 출력 차단·방전 보증은 확보하지 못했다. 웹 FAQ의 저전압 보호 설명도 구체적인 차단/복귀 임계값을 제공하지 않는다.
- 따라서 10/17의 30초 0.58V를 사후 임계값으로 PASS 처리하지 않는다. 전압 관측은 마감하고 전체 T005A PARTIAL을 유지한다. 다음 설계 조치는 단자 호환성 대조와 rail-off 수용 근거 확정이며, 같은 DMM 관측의 자동 반복은 아니다. 정밀 과도 파형/시간 T006과 단일고장 확장 005B는 기존 post-MVP 범위를 유지한다.

## 다음 단계

2026-08-13 Step 8 KiCad RevB functional schematic/ERC `0/0` 뒤, 2026-09-08까지 18 AWG
6P assembly, perfboard, K1/K2 motor-disconnected control-only, S0-A/S0-B wire-open independence,
XL4015 logic/AUX power와 conditioned sense voltage-function subset을 완료했다. 다음은 다음 순서다.

1. [Report 25](../docs/verification/25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md)의
   완료 결과와 evidence 한계를 보존하고 같은 기능 시험을 반복하지 않는다.
2. `T-ESTOP-004`의 모터 분리 conditioned firmware/PWM/latch/reset PASS를 보존한다. 현재 배선 변경 없이 같은 기능 검사를 반복하지 않는다.
3. K1 main `280756-4`의 AWG 12~10 범위 대비 as-built 14 AWG 편차를 해소하고 P6KE clamp,
   K1/K2 pickup/drop-out/rail-decay, F1/F2와 loaded voltage-drop/thermal Gate를 닫는다.
4. Healthy/released S2와 검증된 6P harness로 full `T-ESTOP-005A` direct rail-off,
   firmware/PWM와 nominal no-auto-motion을 정식 evidence로 검증한다.
5. `T-ESTOP-001~004 + T-ESTOP-005A` PASS 뒤에만 첫 lifted single motor에서 start current,
   voltage drop, holder/terminal 온도와 encoder noise를 계측한다.
6. `FM-ESTOP-014` mitigation과 S2 stuck/6P pair-short `T-ESTOP-005B`, PA4/PB0 divider/protection은
   MVP 뒤 별도 V-cycle에서 설계·실장·검증한다.

현재 overall은 PARTIAL이다. 모터 분리 T004는 PASS이고, 전체 direct-rail 수용·부하/열·구동 중 S0 정지 및 정격 release 조건은 남아 있다.
