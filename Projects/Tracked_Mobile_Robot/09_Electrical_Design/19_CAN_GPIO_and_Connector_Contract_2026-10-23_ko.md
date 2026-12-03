# CAN GPIO와 커넥터 계약 초안

2026-10-23. 설계2단계의 ESP CAN 핀·전원/신호 연결 검토안이다. 기존 UART를 유지하며 [전체 구성](16_Expansion_PCB_System_Blocks_and_Interfaces_2026-10-23_ko.md)과 [공급 구조](18_Expansion_3V3_Supply_Structure_and_Assembly_2026-10-23_ko.md)를 구체화한다. **아래 핀 순서는 설계 제안이며 보유 모듈의 핀 순서나 즉시 배선 지시가 아니다.**

## 핀 후보와 기존 기능 보존

| 기능 | MCU 접점 후보 | 연결 방향 | 상태 |
| --- | --- | --- | --- |
| ESP CAN TX | GPIO4 / 공식 DevKitC-1 J1-4 | ESP → ESP 트랜시버 D/TXD | 신규 예약 제안 |
| ESP CAN RX | GPIO5 / 공식 DevKitC-1 J1-5 | ESP 트랜시버 R/RXD → ESP | 신규 예약 제안 |
| STM CAN TX | PA12 / CN10-12 | STM → STM 트랜시버 D/TXD | 기존 예약 유지 |
| STM CAN RX | PA11 / CN10-14 | STM 트랜시버 R/RXD → STM | 기존 예약 유지 |

ESP TWAI는 GPIO Matrix를 통해 TX/RX를 배정할 수 있다. 현재 저장된 `esp32_wifi_link/main/wifi_link_main.c`는 GPIO17 TX/GPIO18 RX의 UART를 사용하며 해당 main 디렉터리에 GPIO4/5·TWAI 설정은 없다. `esp32_uart_bridge`도 GPIO17/18이다. GPIO4/5는 기존 UART와 분리되고 공식 헤더에서 인접한 I/O라 후보로 선택했다. 전용 CAN 핀이 원래 GPIO4/5로 고정되어 있다는 뜻은 아니다.

보유 보드는 **HG ESP32-S3 DevKitC-1**, RGB LED는 실습에서 GPIO38을 확인했다. 공식 v1.1 헤더 번호는 대조 기준이며 HG 보드와의 실물 동일성·남은 연결/납땜 접근은 미확인이다. 외출 중에는 실제 도통/배선을 주장하지 않는다. 현재 ESP는 USB 포트 간섭 때문에 만능기판 밖에 있고 UART3선이 연장된 상태라는 기록을 반영한다.

GPIO17/18 UART, GPIO19/20 USB, GPIO38 LED와 기존 디버그/부트·메모리 관련 접근을 보존한다. BUS_OFF/CLKOUT은 초기 필수 하네스에서 제외한다. RS/STB 제어 GPIO는 트랜시버/보유 모듈의 실제 모드 회로 확인 후 필요하면 추가하며 지금 임의 배정하지 않는다. STM 기존 IMU·구동·엔코더·E-stop·SWD 예약도 유지한다.

## 트랜시버 위치와 신호 경로 제안

**2026-11-28 배치 결정.** STM32용 트랜시버 1개는 모니터 쉴드 RevA에, ESP32-S3용 1개는 ESP32 가까운 만능기판에 배치한다. 각 MCU의 TXD·RXD 배선을 짧게 두고 두 트랜시버 사이로 CANH·CANL과 기준 GND를 연결한다. 쉴드 풋프린트는 보유 MCU-230의 단자 표기·배열·피치와 기판 외형을 대조한 뒤 정한다. [쉴드 배치 검토](KiCAD/TMR_Monitor_Shield_RevA/README.md)

**보유 MCU-230 실측.** 사용자 보고 기준 기판은 약 16 × 14 mm이며 16 mm 변을 따라 한 줄에 `3V3 · GND · CTX · CRX · CANH · CANL`이 적혀 있다. 12/01 양 끝 핀 중심 간 약 12.7 mm(5칸, 피치 약 2.54 mm), 핀열에서 가까운 긴 변까지 약 1.0x mm를 실측했다. 사용자가 핀헤더 미납땜 상태에서 칩 면을 위로, 6개 구멍을 오른쪽으로 두고 USB 쪽 끝이 CANL임을 확인했다. 세로 후보 J9의 1번 패드는 USB 쪽에 있으므로 실물 표기 순서를 대조한 배선 기준은 1 CANL, 2 CANH, 3 CRX, 4 CTX, 5 GND, 6 3V3이다. J9에 쓸 보유 1×6 암소켓의 플라스틱 몸체 높이는 사용자 실측 8 mm다. 정식 RevA.2에서 이 순서로 배선했다. 모듈 결합 후 전체 높이는 실물 조립 때 확인한다. [세로 소켓 가배치와 치수](../docs/progress/2026-12-01_progress.md#mcu-230-소켓-피치와-몸체-방향) [기존 헤더 후보와 모듈 외형 비교](../assets/logs/pcb_design/2026-11-28_can_header_fit/mcu230_body_fit.pdf)

**STM 트랜시버는 새 쉴드, ESP 트랜시버는 ESP 가까이** 두는 안을 우선한다. 후자는 보유/선정 모듈과 짧은 하네스로 구현할 수 있으며 별도 MCU나 새 제작 PCB를 자동 추가하지 않는다. 긴 구간은 CAN 차동 배선으로 연결한다. 실제 거리·고정 위치는 기구 검토에서 정한다.

### RevA의 J9 전원 후보 · 12/01

**실차 설계 기준은 배터리 단독, JP5=E5V, JP6 장착이다.** 배터리 → F1 → S1 → +버스바 → XL4015 #1의 5 V가 두 개의 2핀으로 갈라져 NUCLEO E5V와 ESP32에 공급된다. NUCLEO의 U4가 E5V에서 3.3 V를 만든다. #2는 엔코더와 S0-B 감지용 AUX5V다. 10/23에 #1을 재조정한 뒤 두 보드가 연결된 상태에서 사용자가 보고한 공급 전압은 **5.02 V**다. 이 값의 최종 프로브 위치는 기록되지 않았다. 두 보드 동시 공급에서 핀별 측정값이 남은 9/8 기록은 NUCLEO E5V 4.94 V, STM 3V3 3.30 V다. 두 시험 모두 J9 추가 전 구성이다. [10/23 원본 관측](../assets/logs/wifi_link/2026-10-23_power_adjusted_drive_run01/session_observations.json) · [실차 전원도](../01_System_Architecture/12_Power_Distribution_and_Safety_Architecture_ko.md#3-현재-전원-경로와-초기-설계-이력) · [9/8 측정표 §4](../docs/verification/25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md)

ST UM1724 Rev 17의 E5V 입력 조건은 CN7-6에서 4.75~5.25 V, 최대 500 mA다. U4의 500 mA는 보드와 쉴드가 공유하는 레귤레이터 출력 상한이다. 설계 검토 순서는 ① ESP 분기를 포함한 #1 전체 부하와 NUCLEO 입력 전압 강하 ② U4의 기존·추가 3.3 V 부하와 발열 ③ 전원 투입·차단 때 신호핀 상태다. 현재 쉴드 부분 예산 125 mA를 모두 U4에서 공급하면 5.0 V 입력에서 추가 손실은 약 0.21 W다. 기존 보드 부하와 기동 피크는 별도다. USB 단독 5.03 V·0.04 A는 개발 조건의 관측으로 보관한다. [ST UM1724 21~24쪽 §7.5 표 6·7, §7.8](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf#page=22)

STM용 MCU-230은 NUCLEO의 3.3 V로, ESP용 MCU-230은 ESP 쪽 전원으로 공급하는 안을 우선 검토한다. 두 보드 사이 하네스에는 CANH·CANL·GND 세 선을 둔다. NUCLEO 기본 구성에서 CN7-16은 3.3 V 레귤레이터의 출력 쪽이고, CN7-5는 JP6를 거친 STM32 VDD다. JP6를 개방하고 전류계도 연결하지 않으면 상위 3.3 V가 살아 있어도 STM32의 주 공급 경로는 끊긴다. [MB1136 회로도 2쪽·5쪽](../assets/datasheets/mb1136-default-c04_schematic.pdf) · [ST UM1724 §7.5.4·§7.8](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf#page=23)

#### JP6 장착 시 J9 직접 연결 검토

**RevA 회로도에는 STM32와 STM용 MCU-230의 송수신 신호를 직접 연결하는 안을 권고한다.** 주행·디버깅·CAN 시험 중 JP6는 장착하고, ESP 쪽에서 J9로 전원을 공급하지 않는다. J9-6은 J1-16을 통해 U4의 3.3 V를 받고 J9-5는 GND다. F446RE의 PA11·PA12에 전원을 공급하는 VDDUSB는 이 보드의 LQFP64 패키지 안에서 VDD와 연결된다. 따라서 JP6가 닫혀 있으면 STM32의 두 신호핀과 트랜시버가 같은 전원에서 동작한다. [MB1136 회로도 2·5쪽](../assets/datasheets/mb1136-default-c04_schematic.pdf) · [ST DS10693 Rev 11, 72쪽 그림 18 주 2·3](https://www.st.com/resource/en/datasheet/stm32f446re.pdf#page=72)

| 조건 | 송수신 경로와 예상 동작 |
| --- | --- |
| S1 투입 | U4가 양쪽에 전원을 공급한다. SN65HVD230은 공급 전압이 낮은 동안 CANH·CANL을 고임피던스로 두어 기동 중 버스를 점유하지 않는다. |
| 전원 유지, STM32 리셋 | PA12(J2-12) → J9-4 CTX → D(칩 1번). 리셋 기본값에서 PA12는 입력이므로 송신선을 구동하지 않는다. 다른 회로가 CTX를 LOW로 당기지 않는 조건에서 TI 표 3의 D 개방 행이 적용되어 이 노드는 버스를 놓는다. 반대 방향은 R(칩 4번) → J9-3 CRX → PA11(J2-14)이며, 전원이 유지된 수신 핀으로 버스 상태가 들어간다. 펌웨어도 CAN 초기화 전에 PA12를 LOW 출력으로 설정하지 않는다. |
| S1 차단 | U4 공급이 함께 내려간다. TI의 저전압 고임피던스 사양은 CANH·CANL에 적용된다. PA11·PA12의 실제 하강 파형은 시제품에서 확인할 항목이다. |

리셋 기본값은 [ST DS10693 Rev 11, 45쪽 표 9 Notes·53쪽 표 10 PA11/PA12](https://www.st.com/resource/en/datasheet/stm32f446re.pdf#page=45), 저전압 버스 동작은 [TI SN65HVD230 Rev O, 20쪽 §10.3](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf#page=20), D 개방 시 송신과 R의 수신 상태는 [같은 자료 23쪽 표 3·4](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf#page=23)에서 확인할 수 있다.

쉴드와 ESP 쪽 만능기판을 잇는 세 선의 접속점은 J10이다. 조립 후에는 다른 노드가 송신하지 않는 조건에서 기동·리셋·차단 시 STM 쪽이 버스를 dominant로 계속 점유하는지 확인하고, 재기동 후 프레임 송수신을 검증한다.

**J9 소켓 디커플링 (RevA.3).** 두 MCU-230 앞면에서 확인되는 `103`과 `121`은 각각 10 kΩ과 120 Ω 저항이다. ESP용 뒷면은 사진에서, STM용(S 표시) 뒷면은 사용자 실물 확인에서 실장 부품이 없었다. 칩 옆에 실장된 별도의 100 nF 커패시터는 식별되지 않았다. [두 모듈의 앞면](../assets/logs/pcb_design/2026-12-01_can_module_fit/IMG_3299.JPG) · [ESP용 모듈 뒷면](../assets/logs/pcb_design/2026-12-01_can_module_fit/IMG_3300.JPG)

쉴드 윗면에서 C9(100 nF, 0805)를 J9-6(3.3 V)과 J9-5(GND) 사이에 연결했다. 두 경로 모두 패드 중심을 따라 3.13 mm이며, 소켓 접점과 모듈 배선은 이 수치에서 제외한다. 부품은 모듈 아래에 위치하므로 모듈을 꽂기 전에 C9를 실장한다. 조립 때는 두 트랜시버 각각의 칩 VCC와 GND 사이에 짧은 경로로 100 nF를 확보한다. ESP 모듈은 ESP 쪽 전원에서 별도로 디커플링한다. 칩 핀의 실제 전원 변동과 송수신은 조립 후 확인한다. [CAN 배선 확대도 2쪽](KiCAD/TMR_Monitor_Shield_RevA/exports/TMR_Monitor_Shield_RevA_can_routing.pdf) · [TI SN65HVD230 데이터시트 §12, 32쪽](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf#page=32)

#### J10 버스 하네스 가배치

J9에는 MCU-230을 꽂고 J10에서 CAN 케이블을 분리한다. J3·J4의 보유 XH 3핀은 1번에 3.3 V를 공급한다. CAN에 같은 XH 3핀을 쓰면 CAN의 GND 자리에 센서 전원이 연결될 수 있어, J10 후보는 걸쇠가 있는 **JST PA 3극 수직 헤더 B03B-PASK-1**로 골랐다. J7·J8은 같은 PA 계열의 2극이다. 쉴드 한 장당 J10 헤더 1개, 하네스 한 개당 표준 하우징 PAP-03V-S 1개와 SPHD-001T-P0.5 접점 3개가 후보다. ESP 쪽은 CANH·CANL·GND를 각 동명 접점에 연결하고 만능기판에서 케이블을 고정하는 안이다. [JST PA 카탈로그 3쪽 윗면 구멍 배치·결합 높이, 5쪽 하우징·접점 표, 6쪽 3극 With a boss 행](https://www.jst.com/wp-content/uploads/2021/08/ePA-F-new.pdf#page=3)

| J10 기판 핀 | 쉴드에서 이어지는 곳 | ESP 쪽 MCU-230 |
| --- | --- | --- |
| 1 GND | J9-5, 공통 GND | GND |
| 2 CANL | J9-1 | CANL |
| 3 CANH | J9-2 | CANH |

USB 쪽을 위로 둔 윗면 기준으로 J10은 J9 오른쪽, J3 위에 놓인다. J10 핀 1 중심은 (158.50, 68.00) mm이고 핀 2와 3은 각각 왼쪽으로 2 mm씩 떨어진다. 헤더 몸체와 J9 모듈 예상 외곽의 간격은 약 4.5 mm, J3 헤더 몸체까지는 3.55 mm다. 표준 하우징 결합 높이 9.9 mm는 전선이 꺾이는 높이를 제외한 값이다. 사용자가 1:1 대조에서 J9·J3 옆으로 J10 하우징을 위로 뺄 공간이 있다고 확인했다. 걸쇠를 눌러 분리하는 동작은 부품 조립 후 확인한다. [J10 위치 대조 1:1 PDF](../assets/logs/pcb_design/2026-12-01_can_module_fit/j10_harness_fit_1to1.pdf)

회로도 복사본에서 PA12(J2-12) → J9-4 CTX, J9-3 CRX → PA11(J2-14), 위 표의 J10 세 핀과 J9-6의 STM_3V3를 네트리스트로 대조했다. ERC 오류·경고 0건이며 기존 161핀의 네트 배정을 유지했다. 이후 동일한 핀 계약으로 정식 RevA.2를 배선했다. 윗면에 CAN_TX·CANH·CANL, 아랫면에 CAN_RX를 놓고 J9-6을 STM_3V3에, J9-5·J10-1을 공통 GND에 연결했다. [정식 배선 확대도](KiCAD/TMR_Monitor_Shield_RevA/exports/TMR_Monitor_Shield_RevA_can_routing.pdf) [검토 회로도](../assets/logs/pcb_design/2026-12-01_can_module_fit/schematic_review/j9_j10_schematic_review.pdf) · [대조 결과](../assets/logs/pcb_design/2026-12-01_can_module_fit/schematic_review/netcheck.json)

**12/03 첫 벤치 하네스.** J10의 2번 CANL과 3번 CANH는 보유 26 AWG 연선을 꼬아 한 쌍으로 쓰고, 1번 GND를 나란히 보낸다. 조립 때 SPHD-001T-P0.5에 들어가는 개별 피복 지름과 압착 상태를 확인한다. 이 선의 특성 임피던스와 실차 통신 성능은 미검증이다. [12/03 마감 기록](../docs/progress/2026-12-03_progress.md)

#### J10 과도전압 보호와 RevA.3 발주 조건

**12/01 판단.** 평상시 J10은 차체 안의 STM32 쉴드와 ESP32 만능기판을 잇는다. CANable을 얼마나 자주, 어디에서, 전원이 켜진 채로 연결할지는 사용자가 아직 정하지 않았다. 시제품은 아래와 같이 나눠 준비할 수 있다.

| 사용 조건 | 보호 판단 |
| --- | --- |
| 차체 내부 고정 하네스. 개발 때는 벤치에서 로봇 전원과 CANable USB를 분리한 뒤 CAN 배선을 바꾼다. | 이 조건을 발주 기준으로 삼으면 RevA.3 J10에 추가 TVS(순간 과전압을 제한하는 다이오드) 없이 기존 제조 ZIP을 사용할 수 있다. CANH·CANL은 한 쌍으로 묶고 모터선·K1의 스위칭 전류 경로에서 떨어뜨린다. |
| 차체 외부에서 반복해서 꽂는 서비스 포트나 긴 외부 케이블이 필요해진다. | ESP 쪽 CAN_EXT 하네스에 별도 보호 어댑터를 둘 수 있다. 케이블이 차체로 들어오는 커넥터 바로 옆에서 CANH·CANL을 보호하고 방전 전류의 귀환 경로를 짧게 잡는다. 외부 케이블을 J10에 직접 꽂는 것이 요구사항이면 쉴드 발주 전에 J10 옆에서 이 설계를 검토하고 CAD·제조 파일을 다시 검사한다. |

정식 네트리스트에서 CANH는 J10-3과 J9-2, CANL은 J10-2와 J9-1만 잇는다. J10-1은 J9-5와 공통 GND다. C9는 J9 전원 디커플링용이고 모듈의 120 Ω 두 개는 신호 반사를 줄이는 종단이다. 어느 쪽도 J10에 유입된 정전기의 전류를 우회시키는 경로를 제공하지 않는다. [정식 네트리스트](KiCAD/TMR_Monitor_Shield_RevA/reports/netlist.xml)

TI SN65HVD230의 CANH·CANL·GND에는 부품 인체 모델(HBM, JS-001) ±16 kV 등급이 있다. 조립된 로봇의 외부 포트가 견디는 방전 세기는 IEC 61000-4-2 방식의 별도 시스템 시험으로 확인해야 한다. 무전원 착탈은 접점이 순서대로 닿는 동안의 전위차 문제를 줄여 주지만 정전기 방전은 무전원에서도 생긴다. CANable의 USB 측과 CAN 측 사이 절연도 실물 검증 전이다. 전원이 켜진 채로 착탈해야 한다면 TVS 선정에 더해 공통 GND가 닿는 순서와 양단 전위차를 검토한다. [TI SLOS346O, 6쪽 §8.2 HBM 행](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf#page=6) · [33쪽 §13.1 버스 커넥터 보호, 34쪽 그림 44의 D1](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf#page=33)

시제품에서는 STM↔ESP 양방향 프레임을 확인하고, 모터 정지·기동 때 오류 카운터 증가나 bus-off가 발생하는지 비교한다. 이는 실제 하네스의 통신 동작 시험이다. 현재 판단은 회로와 사용 조건 검토까지이며, 실차 통신과 포트 내성은 미검증이다.

#### STM32와 모듈 전원을 따로 켜는 경우의 대안

향후 전원 구조를 바꾸거나 모듈에 전원이 들어온 상태로 JP6를 개방해야 한다면 아래 신호 보호 대안을 다시 검토한다.

**부하 스위치 검토 결과.** J1-16에서 전력을 받고 J1-5(VDD)를 TPS22919의 ON에 직접 연결하는 안은 제외한다. JP6 개방 시 상위 전원이 3.3 V이면 STM32 VDD가 1.2 V까지 내려가도 ON은 보장 HIGH다. 이때 모듈의 CRX가 PA11을 계속 구동할 수 있다. ON의 보장 LOW 범위는 0~0.35 V, 보장 HIGH 범위는 1.0 V 이상이다. 반대 방향도 중요하다. 모듈 전원이 0 V인 동안 PA12에서 CTX에 3.3 V를 인가하면 트랜시버 D핀 절대최대 상한 0.5 V를 초과한다. [TI TPS22919 Rev B 4쪽 §6.3 VIH·VIL](https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=4) · [TI SN65HVD230 Rev O 5쪽 §8.1 D/R](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf#page=5)

USB가 유일한 전원이고 이를 분리하면 J1-16도 내려간다. TPS22919의 출력 방전은 부하와 커패시턴스에 따라 달라진다. TI의 전형값 6 µs는 입력 1.8~5.0 V, 부하 100 Ω·0.1 µF에서의 스위치 꺼짐 시간이다. 보유 모듈의 전압이 0 V에 도달하는 시간과 두 전원의 하강 순서는 실측 대상이다. [TI TPS22919 Rev B 5~6쪽 §6.6 및 14쪽 §8.3.3.1](https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=5)

**TXU0202를 쓰는 대안.** ST가 확장 전원 출력으로 지정한 J1-16으로 J9-6을 공급하고 TXU0202 한 개를 STM32와 모듈의 두 논리 신호 사이에 배치한다. A측 전원은 J1-5, B측 전원은 J1-16, GND는 공통이다. 이 안에서 JP6를 열어도 상위 전원이 살아 있으면 모듈은 켜져 있고, 모듈의 부하 전류는 JP6 측정 경로 밖에 있다. CANH·CANL과 두 모듈의 실장 종단은 기존 버스 경로를 따른다. [ST UM1724 Rev 17 23~24쪽 §7.5.4·§7.8](https://www.st.com/resource/en/user_manual/um1724-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf#page=23)

| 방향 | 후보 신호 경로 | 확인 기준 |
| --- | --- | --- |
| 송신 | STM PA12 → A1 → B1Y → J9-4 CTX | STM 리셋 중 TX가 미구동이어도 모듈이 버스를 계속 점유하지 않아야 한다. A1에는 J1-5로 10 kΩ 풀업을 검토한다. |
| 수신 | J9-3 CRX → B2 → A2Y → STM PA11 | STM 전원이 꺼져도 켜진 모듈의 CRX가 PA11에 3.3 V를 인가하지 않아야 한다. |

TXU0202는 반대쪽 전원이 권장 범위일 때 한쪽 전원이 100 mV 미만이거나 분리되면 두 출력을 고임피던스로 둔다. 정상 공급에서 OE가 LOW여도 같은 상태가 된다. 100 mV는 완전히 꺼진 경우의 보장 조건이다. 전압이 떨어지는 도중에는 기존 U1의 전원 감시 출력 `V_SENSE_EN`으로 OE를 제때 끌 수 있는지 따로 확인한다. U1이 보는 전원은 필터 뒤의 `STM_AVDD`다. 리셋 때 송신선을 HIGH로 두려는 이유는 트랜시버 D 입력이 HIGH 또는 개방이면 버스를 유휴 상태로 놓고, LOW면 버스를 구동하기 때문이다. TXU0202 입력의 내부 풀다운은 전형값 5 MΩ이다. [TI TXU0202 Rev A 4쪽 표 6-1, 21쪽 §9.3.1.1·§9.3.4, 23쪽 표 9-1](https://www.ti.com/lit/ds/symlink/txu0202.pdf#page=21) · [TI SN65HVD230 Rev O 23쪽 표 3](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf#page=23) · [RevA 네트리스트](KiCAD/TMR_Monitor_Shield_RevA/reports/netlist.xml)

독립 전원 대안을 채택할 경우에는 OE의 기동·차단 시점과 리셋 중 TX 풀업을 검토하고, 조립 후 PA11·VDD의 잔류 전압을 확인한다.

### 10/23 별도 확장 전원 구상

아래 그림과 기능 커넥터 표의 `EXP_3V3`·`ESP_CAN_PWR`는 당시 두 모듈을 공통 확장 전원으로 공급하던 안이다.

```mermaid
flowchart LR
    STM["STM PA12 TX / PA11 RX"] <-->|"짧은 논리 신호"| ST["쉴드 STM 트랜시버"]
    ST <--> BUS["CANH / CANL / CAN_GND"]
    BUS <--> ET["ESP 가까운 트랜시버"]
    ET <-->|"GPIO4 TX / GPIO5 RX / GND"| ESP["ESP32-S3"]
    BUS <-->|"개발 시 짧은 분기"| PC["CANable / 노트북"]
    P["#2 → 확장 3.3V"] --> ST
    P -->|"별도 전원 하네스"| ET
```

MCU TX는 자기 트랜시버 TXD 입력으로, MCU RX는 자기 트랜시버 RXD 출력으로 연결한다. **STM TX와 ESP RX를 직접 잇는 방식은 기존 UART이며 CAN 연결이 아니다.** 두 MCU의 논리 TX/RX를 서로 공유하지 않는다. 트랜시버 R/T 표기는 모듈 자료와 대조해 방향으로 판정한다.

## 기능 커넥터와 핀 순서 제안

이름은 기능 식별자다. 현재 CAD의 J1~J6 및 기존 배선 커넥터 번호와 동일하지 않다. 제품·피치·압착 단자·락·PCB 풋프린트는 미선정이다. 번호는 최종 **기판 측 커넥터 핀 번호** 기준으로 문서화하며 케이블 쪽 정면 사진을 보고 좌우를 추정하지 않는다.

| 기능 식별자 / 위치 | 핀 순서 제안 | 연결 상대·주의 |
| --- | --- | --- |
| EXP_5V_IN / 쉴드 | 1=GND, 2=AUX5V | XL4015 #2 출력 병렬 분기. #1 또는 S0 감지 루프 뒤와 연결하지 않음 |
| ESP_CAN_PWR / 쉴드 출력·ESP 트랜시버 입력 | 1=GND, 2=EXP_3V3 | ESP 트랜시버만 공급. ESP 보드3V3 출력과 합치지 않음. 양 끝 동일 넷끼리 연결 |
| ESP_TWAI / ESP↔ESP 트랜시버 | 1=GND, 2=ESP_CAN_TX, 3=ESP_CAN_RX | GPIO4→D, R→GPIO5. MCU 전원 공급용 핀 없음 |
| CAN_BUS / STM·ESP 측 | 1=CAN_GND, 2=CANL, 3=CANH | 모든 노드 H끼리/L끼리/기준끼리 연결. 버스 포트에5V/3.3V를 싣지 않음 |
| CAN_EXT / ESP 측 버스 연장 | CAN_BUS와 동일 | 개발 시 CANable 접속용. IN/OUT은 같은 버스 넷이며 방향성 없음 |

CAN_EXT는 작은 어댑터나 인라인 하네스로 구현할 수 있다. ESP 모듈에 이미 두 포트가 있다고 가정하지 않는다. 보유 MCU-230 소켓의 실제 핀 배열은 위 계약과 별개로 대조하고 풋프린트를 정한다. MKS CANable V2.0 Pro 앞면에서 USB가 왼쪽일 때 녹색 단자대는 위부터 GND, CANH, CANL이다. USB 측과 CAN 측 GND의 절연 상태는 별도 확인 대상이다.

- CANH/CANL은 같은 차동 쌍으로 배선하고, 기준 GND는 별도 도체로 함께 관리한다. CAN_GND는 모터 전류의 귀환 경로가 아니다. 초기 공통 기준 연결안은 절연 완료를 뜻하지 않는다. PC USB의 접지 귀환도 후속 대조한다.
- 두2P 전원 포트는 서로 맞물리지 않는 하우징/키를 요구한다. ESP_TWAI·CAN_BUS·기존 UART 등 같은3P 포트도 상호 오접속을 막을 형식/키 구분이 필요하다. 색/라벨만으로 방지 완료라고 하지 않는다.
- 실크에는 핀1·전압·입출력 방향을 표시한다. 전원 도체/접점 정격은300mA 정상 예산 외에도 분기 고장 보호 조건과 맞춘다. 실제 AWG·길이·커넥터 정격은3단계/기구 검토에서 정한다.

## 버스 끝점과 종단 선택

12/01 무전원 단품의 CANH–CANL 저항 측정에서 첫 번째 MCU-230(STM32용)은 119.2 Ω, 두 번째(ESP32용)는 118.3 Ω로 해석했다. 두 모듈 모두 현재 상태에서 120 Ω 종단에 해당하는 값이 측정되어, 두 모듈을 양 끝에 놓는 기본 구성에는 추가 종단저항을 실장하지 않는다. 두 모듈 앞면에 각각 `121` 저항이 있고, ESP32용은 양면에서 종단 전환용 점퍼가 보이지 않았다. MKS CANable V2.0 Pro 단품의 무전원 CANH–CANL 실측값은 `120R` 점퍼 장착 시 119.3 Ω, 분리 시 30.1 kΩ이었다. 이 측정으로 CANable의 120 Ω 종단을 점퍼로 해제할 수 있음을 확인했다.

| 운용 구성 | STM 종단 | ESP 종단 | CANable 종단 |
| --- | --- | --- | --- |
| STM — ESP, 일반 무선 운용 | ON | ON | 분리 |
| STM과 ESP를 양 끝에 두고 중간에서 CANable로 짧게 분기하는 개발 배선안 | ON | ON | OFF |
| STM — CANable, ESP 노드/하네스 제외 시험 | ON | 분리 | ON |

이 개발 배선안에서는 CANable을 빼도 STM과 ESP의 종단이 유지된다. CANable 분기 길이는 실제 배치에서 정한다. 단품 측정값을 병렬로 계산하면 STM과 ESP만 연결한 경우 약 59.4 Ω, 점퍼를 뺀 CANable까지 연결한 경우 약 59.3 Ω이다. 두 값 모두 조립 후 무전원 CANH–CANL 측정을 위한 예상값이다.

## 부팅·리셋·독립 전원 OFF 계약

| 조건 | 하드웨어/논리 요구사항 |
| --- | --- |
| MCU 리셋 또는 TXD 미구동 | 버스가 recessive를 유지하도록 트랜시버 입력/모드 기본 상태 설계. 저항 값과 RS 회로는3단계에서 대조 |
| 확장3.3V ON·ESP/STM OFF | 해당 RXD 출력이 무전원 MCU를 역급전하지 않도록 차단/Ioff 경로 검토. 단순 직렬 저항이나 RS standby만으로 해결됐다고 하지 않음 |
| 확장3.3V OFF·MCU ON | MCU TXD와 모드 제어 핀의 무전원 허용 조건·버스 핀 비부하 조건 대조 |
| 버스 단절·bus-off·부팅 중 | STM 최종 안전 판단과 timeout 유지, 자동 ARM/동작 재개 금지. 기존 UART/CAN 동시 명령 권한 금지 |

SN65HVD230의 RS HIGH에서도 수신기는 동작하므로 MCU OFF의 RXD 역급전은 전원 경로에서 검토한다. IC 자료의 무전원 버스 고임피던스 특성과 MCU측 RXD/D의 허용 조건은 별개다. 12/01 무전원 단품에서 RS(칩 8번)–GND 실측은 STM용 10.15 kΩ, ESP용 9.98 kΩ였다. RevA는 두 모듈의 약 10 kΩ 풀다운을 사용하는 안이며 외부 RS 제어 핀은 배정하지 않는다. STM용은 CTX–D(1번), CRX–R(4번) 도통도 확인했다. [측정 기록](../docs/progress/2026-12-01_progress.md#mcu-230-신호-핀과-rs-저항)

## 단계 결과와 다음 작업

이번 결과는 GPIO4 TX/GPIO5 RX 예약 후보, ESP 가까운 트랜시버 배치안, 기능 커넥터 핀 순서·종단/전원 상태 계약이다. 사용자 검토 전 제안이며 MCU/CAD/BOM·실물 배선·빌드/플래시는 변경하지 않았다.

2단계 세부 미결은 HG 헤더/MCU-230 실물, 전원 OFF 보호와 기준 전압, 전체 #2 여유, 센서/감지 포트의 최종 계약이다. 후속 [ADC6채널 계약·2단계 종합 검토본](20_Analog_6Ch_Contract_and_Stage2_Review_2026-10-23_ko.md)을 작성했다. 다음3단계 첫 작업은 ADC 기준·NTC 여기·무전원 보호 방식 비교/계산이다. 그 뒤3단계에서 실제 보호/전원 회로 계산·부품 선정으로 진행한다. 현재 단계에서 모르는 실물 값은 집에서 확인할 목록으로 남긴다.

## 근거

- [Espressif 공식 DevKitC-1 v1.1 헤더 표](https://documentation.espressif.com/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html): J1-4/5와 USB/LED 참고. HG 보드 실물 동일성 증거와 구분.
- [ESP-IDF v5.4.4 TWAI 문서](https://docs.espressif.com/projects/esp-idf/en/v5.4.4/esp32s3/api-reference/peripherals/twai.html): 현재 프로젝트 도구 버전과 맞춰 GPIO Matrix·외부 트랜시버 확인. 최신v6 API를 현재 코드에 적용하지 않음.
- [TI SN65HVD230 RevO](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf): D/R 방향, RS 모드·무전원 버스 특성, 종단 구조 참고. 모듈 실물 배선 보증이 아님.
- [현재 Wi-Fi main](../03_Firmware/esp32_wifi_link/main/wifi_link_main.c), [UART bridge](../03_Firmware/esp32_uart_bridge/main/uart_bridge_main.c), [보유 ESP 기록](../01_System_Architecture/07_ESP32S3_Features_and_Project_Role_ko.md), [보드 배치 이력](VeroRoute/README.md), [정식 CAN 계획](../01_System_Architecture/14_CAN_Bus_Integration_Plan_ko.md).
