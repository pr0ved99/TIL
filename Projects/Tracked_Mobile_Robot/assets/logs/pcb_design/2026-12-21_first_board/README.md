# RevA.3 1호 기판의 도통·개방 검사 위치 대조

[번호별 위치도](../../../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_probe_map.html) · [A4 한 장](../../../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_probe_map.pdf) · [실측 시험표 51 A](../../../../docs/verification/51_RevA3_First_Board_Inspection_ko.md)

## 이번에 확인한 것

1호 기판에 부품을 달기 전에 J7·J8이 접지를 공유하면서 각자 다른 전압을 읽을 수 있게 배선됐는지, 두 전원선이 각각 해당 핀에 닿고 접지와 분리되는지 확인한다. PC에서 확인한 것은 검사 위치와 기대 결과까지다. 실제로 측정한 결과는 시험표에만 기록한다.

- [발주 기록](../../../../docs/progress/2026-12-08_progress.md)과 제조 ZIP의 SHA-256이 일치한다. ZIP 내부 파일 무결성 검사도 통과했다.
- KiCad 10.0.8에서 설계 사본을 검사했다. 프로젝트 규칙 기준 ERC 위반, DRC 위반, 미배선, 회로도와 PCB 불일치가 각각 0건이었다.
- 회로도에서 새로 내보낸 연결 정보와 PCB, 발주 ZIP의 앞면 구리층에서 11개 패드의 연결 이름을 대조했다. PCB와 구리층 패드 중심, 앞면 솔더마스크 개구 중심의 좌표도 전부 일치했다. [좌표표](probe_nets.csv)는 외곽의 왼쪽·위쪽 기준선 교점을 원점으로 오른쪽·아래쪽이 양수인 mm 단위다.
- 시험표의 11쌍 중 도통 6쌍은 같은 연결, 개방 5쌍은 별개 연결이다. 개방은 이 빈 기판의 멀티미터 검사 조건에 한정한다. 검사 범위 밖의 배선이나 전압을 걸었을 때의 절연 성능은 미확인이다.
- Chrome에서 11개 행을 순서대로 선택해 각 행의 두 번호가 선택 색상에 연결되고 재선택으로 강조가 해제되는지 확인했다. 인쇄본은 A4 가로 한 쪽으로 확인했다. 도면은 위치 안내용이며 실물 크기 인쇄용으로 쓸 수 없다.

## 재현 방법

이 폴더에서 `/usr/bin/python3 make_map.py`를 실행한다. KiCad의 pcbnew와 kicad-cli가 필요하다. 12월 1일 RevA.3 PCB와 발주 ZIP을 기준으로 한다. 원본이나 검사 대상의 연결·위치가 달라지면 기존 안내를 재생성하지 않고 중단한다. HTML은 오프라인으로 열며, 행을 클릭해도 실측값이 입력되지는 않는다. PDF는 생성한 HTML을 Chrome에서 머리글·바닥글 없이 A4 가로로 인쇄한다.

설계 폴더의 임시 사본에서 아래 명령을 실행한 뒤 ERC의 각 시트와 DRC의 위반·미연결·회로도 대조 목록을 확인했다. 기존 설계나 제조 출력은 바꾸지 않았다.

```sh
kicad-cli sch erc --severity-all --format json -o erc_now.json TMR_Monitor_Shield_RevA.kicad_sch
kicad-cli pcb drc --schematic-parity --severity-all --format json -o drc_now.json TMR_Monitor_Shield_RevA.kicad_pcb
```

## 다음 조립 전 위치 대조

[U1·U2를 같은 방향으로 확대한 그림](../../../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_IC_orientation.svg)은 위치도 생성 후 이 폴더에서 `/usr/bin/python3 make_ic_view.py`로 만든다. 부품면을 위에서 본 시점으로 고정했다. U1·U2·C7·C8의 23개 패드 중심과 연결을 회로도·PCB·발주 ZIP의 구리층과 대조하고 앞면 마스크 개구도 확인했다. U1·U2의 가배치와 납땜 후 확대 확인 결과는 [1호 시험표](../../../../docs/verification/51_RevA3_First_Board_Inspection_ko.md)에 기록했다.

- U1은 5핀 TPS3840PL30DBVR로, 3개 패드가 있는 왼쪽 열의 맨 위가 1번이다. C7은 220 nF다.
- U2는 14핀 TMUX1511PWR로, 오른쪽 열의 맨 아래가 1번이다. C8은 100 nF다. [입고 품명 대조표](../2026-12-15_parts_receipt/README.md)
- 설계상 U1.1과 U2.1·4는 같은 신호선이며 U2.7~13은 모두 GND다. 조립 후 이 핀들의 도통만으로 납이 이어졌는지 판별할 수 없다.

## 표면실장 저항·커패시터 13개

[품번별 위치 선택](../../../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_SMD.html) · [A4 인쇄본](../../../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_SMD.pdf) · [부품 입고표](../2026-12-15_parts_receipt/README.md)

이 폴더에서 `make_map.py`를 실행한 뒤 `/usr/bin/python3 -B make_smd_view.py`로 위치도를 생성한다. 부품면의 큰 홈을 위쪽에 둔 방향이다. 행이나 기판 번호를 누르면 그 봉투에서 꺼낼 부품의 위치가 함께 강조된다. 선택은 실장 완료로 기록되지 않는다. PDF는 Chrome에서 머리글·바닥글 없이 A4 가로로 인쇄한다.

- C7~C9와 R7~R16의 값·크기·제조사 품번을 PCB와 부품표에 대조하고 입고표에서 상품번호와 한 장분 수량을 확인했다. 26개 패드의 연결과 좌표는 회로도·기판·발주 ZIP의 앞면 구리층과 마스크에서 일치했다. Chrome에서 6개 행과 13개 위치의 선택·전체 보기, 한 쪽 인쇄를 확인했다.
- C7은 C224(220 nF), C8·C9는 C104(100 nF)다. 봉투가 섞이지 않도록 한 종류씩 끝낸다. R9·R14는 4.7 kΩ(1206), R11·R16은 47 kΩ(0805)이다. R10·R15는 1 kΩ(2512)이며 R10은 세로, R15는 가로로 놓는다.
- 각 부품의 두 금속 끝이 각각 패드에 닿고 들뜸·납 연결이 없는지 확대해 확인한다. 품번이나 위치가 불명확하면 해당 번호에서 멈춘다. 기판에 전원·NUCLEO·하네스를 연결하지 않는다.

## 관통형 저항·커패시터 12개

[앞뒷면 위치도](../../../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_THT.html) · [A4 인쇄본](../../../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/exports/RevA3_THT.pdf) · [전류 입력 필터 검토](../../../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/README.md) 10/24 전류 입력 검토 절

큰 홈을 위로 유지하고 좌우로 뒤집으면 아래쪽 나사 구멍은 오른쪽에서 왼쪽으로 옮겨간다. 색 띠 양끝이 한 부품의 구멍이다. 먼저 낮은 축형 저항 R1~R6을 값별로 구분하고, 그 다음 세라믹 커패시터 C1~C6을 끼운다. R5와 R6은 나란히 있지만 값이 각각 10 kΩ과 1 kΩ이다. R1·R2는 기존 12 kΩ 후보를 1호 전류 필터 시험값으로 제안한다. 측정 정확도와 양산값은 미확정이다.

이 폴더에서 `/usr/bin/python3 -B make_tht_view.py`로 생성한다. 발주 당시 기판과 부품표에서 12개 위치의 값·패키지, 구멍 사이 간격(저항 7.62 mm, 커패시터 5 mm)을 확인했다. 회로도·PCB·제조 ZIP의 앞면 구리층과 마스크, 도금 홀 가공 파일에서 24개 핀의 연결과 위치 및 구멍 지름 0.80 mm를 대조했다. Chrome에서 네 품목 및 양면 위치 24개를 각각 선택하고, 대칭 좌표와 전체 보기 복귀를 검사했다. 인쇄본은 Chrome A4 가로 한 쪽이다. 실장 결과는 [1호 시험표](../../../../docs/verification/51_RevA3_First_Board_Inspection_ko.md)에 별도로 기록한다.
