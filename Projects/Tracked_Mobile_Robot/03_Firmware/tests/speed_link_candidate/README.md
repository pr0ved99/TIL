# SENSOR-LINK 69 · 목표 속도와 좌우 출력 보고

[검증 결과](../../../assets/logs/sensor_design/2026-12-17_sensor_link_69/README.md) · [한 장 설명](../../../assets/logs/sensor_design/2026-12-17_sensor_link_69/speed_p_69_ko.pdf) · [67회차 계산](../speed_control_candidate/README.md) · [68회차 전환](../speed_handoff_candidate/README.md)

PC에서 ESP32와 STM32의 C 코드를 한 프로그램 안에 연결해 시험한다. 기존 듀티 시험은 양쪽에 같은 출력을 기대한다. 속도 제어에서는 왼쪽과 오른쪽의 오차가 다르면 출력도 달라진다. 이 때문에 P 시험에서만 별도 요청을 받고 두 출력과 측정 속도를 각각 확인한다.

## 재현

프로젝트 루트 `Projects/Tracked_Mobile_Robot`에서 Python 3, GCC와 UBSan 런타임을 사용한다. PC 검사는 임시 디렉터리에 두 실행 파일을 만들고 종료 때 정리한다. 보드, 직렬 포트, 외부 네트워크, 실제 웹 브라우저는 쓰지 않는다. `--out`을 생략하면 저장한 결과 파일을 갱신한다.

```bash
trial=$(mktemp -d)
python3 -B 03_Firmware/tests/speed_link_candidate/check_p69.py --out "$trial"
for file in cases.csv updates.csv reopen.csv checks.txt example.log; do
    cmp "$trial/$file" "assets/logs/sensor_design/2026-12-17_sensor_link_69/$file" || break
done
```

PDF만 다시 만들 때는 저장한 CSV를 둔 채 `python3 -B 03_Firmware/tests/speed_link_candidate/brief69.py`를 실행한다. 이때만 로컬 Chrome의 인쇄 기능과 한글 글꼴이 필요하다.

## 각 코드가 담당하는 일

| 위치 | 역할 |
|---|---|
| [stage69.py](stage69.py) `build`, `stm`, `esp`, `fixture` | [기존 PC 시험](../duty_bench_candidate/verify.py)에서 만든 원래 버전을 비교용으로 보관한다. 임시 복사본에 68회차 제어 전환과 이번 통신 규칙을 연결한다. 주요 교체 위치가 정확히 한 곳인지 검사한다. |
| [check_p69.py](check_p69.py) `Client.message` | 브라우저 역할을 맡아 ESP32의 상태 메시지에서 부팅 번호, 연결 번호와 일회용 허가 번호를 읽는다. 선택 후 정상 시험에서는 120 ms마다 허용된 HOLD를 보낸다. |
| [wire69.h](wire69.h) `target69`, `prefix69` | 양쪽의 공통 목표를 부호 있는 ±280, ±300, ±320 CPS로 제한한다. 후진은 내부에서 음수다. |
| [stm69.inc](stm69.inc) `reply69`, `report69` | STM32가 목표와 ARM 번호를 기억한다. 보정값을 적용하고 모터 출력 함수가 돌려준 좌우 듀티를 확인한 뒤 속도와 함께 보고한다. |
| [esp69.inc](esp69.inc) `unwrap69`, `drive69`, `output69` | ESP32가 목표, 순번, ARM 번호, 시각, 부호, 출력 범위를 검사한다. 같은 엔코더 시각의 TEL에서 두 속도와 두 듀티가 일치해야 다음 보정이나 완료로 넘어간다. |
| [lanes69.inc](lanes69.inc) `pc_write`, `transmit_reply` | 가상 UART 양방향의 바이트를 바꾸거나 빠뜨린다. 양쪽 내부 판정은 원래 함수를 거친다. |
| [check_p69.py](check_p69.py) `replay`, `reopen` | 별도 산술 계산, 모의 타이머 출력, 보고 내용, 정지 기록을 대조한다. 프로세스를 유지하면서 새 연결의 회차 분리도 검사한다. |

## 한 번의 요청이 지나가는 경로

[전진 예시 원문](../../../assets/logs/sensor_design/2026-12-17_sensor_link_69/example.log)의 일부다. 각 줄 앞의 숫자는 모의 실행 시각이다.

```text
WEB 860 BV,SPEED,b=123,s=1,q=1,k=2,d=F,cps=320
TX 860 P,320,DUTY_LIFTED,seq=72,arm=73
RX 863 P,320,0,ACK,seq=72,type=DUTY_LIFTED,t_ms=1863
TX 867 ARM,seq=73
TX 871 CMD,seq=74,vx_mmps=0,w_mradps=0,timeout_ms=300
TX 923 P,320,DUTY_START,seq=75,arm=73,mode=DOWN,dir=F,lo=70,hi=70,step=1
RX 1698 P,320,1,DRIVE,arm=73,lc=300,rc=320,lp=72,rp=70,t_ms=2700
OUTPUT 1698 72 70
```

1. 웹 요청에서 `d`가 방향, `cps`가 크기다. `q`는 이 연결의 요청 번호이며 선택한 요청의 번호가 `sel`이 된다. 기존 `BV,SELECT`는 고정 듀티 시험에 그대로 쓴다. P 시험의 출발 듀티와 이득은 PC 후보에서 고정했다.
2. STM32가 `P,320,0`으로 받은 목표와 보정 횟수 0을 회신한다. 이 값이 맞아야 ESP32가 ARM을 보낸다. ARM, 초기 속도 0 명령, DISARM은 기존 형식을 유지한다. START와 KEEP에는 목표를 다시 붙인다. HOLD로 목표를 바꿀 수 없다.
3. 양쪽에 70‰를 적용한다. 두 궤도 모두 회전이 확인된 뒤 온전한 100 ms 구간의 속도로 [P 계산](../speed_control_candidate/speed_p67.c)을 시작한다. Kp는 0.10‰/CPS, 절댓값 상한은 100‰, 구동은 첫 출력부터 1초다. 이 값들은 모의 시험 조건이다.
4. `DRIVE`의 `lc/rc`는 좌우 CPS, `lp/rp`는 좌우 부호 있는 듀티(‰)다. 같은 출력이 반복돼도 매 계산마다 순번이 증가한다. ESP32는 보정 전 시각의 TEL이 뒤늦게 오면 최대 50 ms 범위에서 직전 출력과만 비교한다. 이 보고로 새 보정 확인을 대신할 수 없다. 같은 시각의 TEL을 요구하므로 실제 스케줄 차이에 따른 오판 가능성은 남는다.
5. 모의 웹 상태의 `goal`은 목표 CPS, `updates`는 받은 보정 보고 수다. `left/right`와 `lc/rc`는 가장 최근 TEL이다. 수신 중 두 보고의 도착 시차가 있을 수 있다. `level`은 출발 단계 요청이고 `proposed`는 완료한 첫 듀티다. 두 필드가 현재 적용 중인 보정 출력으로 표시되면 안 된다.
6. 마지막 출력 해제와 정지 관찰, 같은 회차의 RESULT, DISARM 응답과 [62회차 정지 판정](../duty_bench_candidate/SENSOR_LINK_62.md)까지 유효해야 완료다. 정상 종료 중에도 탭의 통신 유지가 필요하다. 사용자가 키를 놓으면 RELEASE가 먼저다. 중단 후 정지가 확인되면 `ABORTED`, 정지 근거가 부족하면 `UNCONFIRMED`다.

## 판정 범위

출발 전 잘못된 입력은 UART로 나가지 않아야 한다. 정상 시험의 보정 7회는 보고된 값과 별도로 계산한 값, 모의 출력, 같은 표본의 TEL이 모두 일치해야 한다. 고정 듀티 시험에는 P 접두어와 속도 목표 필드가 없어야 한다. 중단 시에는 재구동이 없어야 하며 모의 실행 종료 시 양쪽 타이머 비교값이 0이어야 한다.

두 경로에 같은 계산기를 중복 구현하지 않고 STM32가 계산하고 ESP32가 보고의 일관성을 확인하도록 했다. 추가 보고의 전송 부하와 실제 표본 시각 차이는 장치에서 검증할 항목이다. 번호와 목표 비교로 우발적인 누락과 혼선을 찾으며 통신 인증을 제공하지 않는다. 모터 응답 모델이나 무선망은 포함하지 않았다. PC 전용 코드라 보드에 붙여 넣을 블록은 없다.
