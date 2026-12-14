# 53 · 방 지도와 무선 상태 수신 검증

**12/15 후속**　21회차 두 연결 대조와 22회차 속도 0 해제 시험은 완료했다. 아래 재개 조건은 최초 계획이다. [ROOM-02 및 21~35회차 결과](54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md)

**12/14 저녁 후속 결과**　[ROOM-02](../../assets/logs/sensor_design/2026-12-14_room_02/README.md)에서 한쪽 수신 414.117 ms 공백에도 병합 최대 90.411 ms, 위치 출력 유지가 확인됐다. 정지 뒤 별도 HTTP 요청 직후 기록기 소켓이 종료된 경우는 따로 기록했다. 두 연결 사용 중 상태는 [로컬 조회](../../05_ROS2_Integration/bench/encoder_odom/local_status.py)로 읽는다. 아래는 첫 지도 당시의 판정이다.

2026-12-14　[실물 지도](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/room.png) · [Nav2 지도 ZIP](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/tmr_room_map.zip) · [그림 2쪽](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/TMR_WiFi_AMCL_ko.pdf) · [재현 절차](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/README.md)

**결론**　사용자가 직접 조종한 방의 첫 지도를 저장하고 Nav2에서 읽었다. 같은 주행으로 AMCL 위치 계산도 확인했다. 정지 뒤 상태 수신이 408.83 ms 끊기면서 위치와 지도 갱신이 중단됐다. 한 연결의 지연을 견디는 PC 수신기를 구현했으며 실물 효과는 미확인이다.

## 서로 달랐던 세 가지 증상

| 사용자에게 보인 일 | 근거와 판단 | 적용한 조치 |
| --- | --- | --- |
| W+D를 잡고 있을 때 조종 해제 | [노트북 오프라인 시험](../../assets/logs/sensor_design/2026-12-13_sensor_link_12/README.md)에서 두 키를 잡은 뒤 W 반복 0회, D 34회. W가 1,200 ms를 넘었다. | 사용자 선택대로 WASD 유지, 긴 곡선은 Q·E·Z·C로 개별 입력. [실물 E](../../assets/logs/sensor_design/2026-12-13_sensor_link_15/README.md) 2초 이상 유지와 해제 정지 확인. |
| ROS 처리 중 수신 정체 | [PC 재현과 호출 스택](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/latency/dds/README.md)에서 Fast DDS 공유 메모리 잠금 대기를 확인했다. | [로컬 UDP](../../05_ROS2_Integration/bench/encoder_odom/local_dds.py)와 독립 원본 기록기 적용. PC 7회 위치·TF 5,260쌍 일치. 실물 18회차 run05 스캔 414개 모두 앞뒤 위치 확보. |
| 지도 저장 뒤 위치 종료 | [19회차 원문 요약](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/run02/result.json)에서 수신 루프가 계속 도는 동안 TCP 순서 이탈 누계 0 → 3. | 250 ms 중단 기준 보존. PC의 두 연결을 병합하는 선택 기능과 C1 HTTP 계측 추가. 양쪽이 함께 늦으면 원본만 계속 기록한다. |

[18회차 run06](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/README.md)의 402.59 ms 공백에는 동일한 TCP 통계가 없다. 과거 연결 종료와 BNO085 기동 실패도 별도 문제다. 유튜브 재생이나 공유기 속도, 특정 부품을 원인으로 단정할 자료는 없다.

## 정지 후 409 ms 사이에 일어난 일

![ESP와 PC의 시간 차이](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/wifi.png)

| 한국 시각 | 실물에서 확인한 것 |
| --- | --- |
| 02시 38분 24.464초 | 조종 해제. 사용자 정지 보고와 출력 0 확인 |
| 34.384초 | 긴 공백 직전 마지막 상태. PC 수신 타이머가 이후 80회 돌았고 최대 간격은 5.32 ms |
| 34.547초 | 별도 C1 HTTP 연결에서 응답 헤더 시간 초과 |
| 34.562초 | 마지막 /odom. 새 센서 값이 오지 않아 250 ms 제한으로 위치 발행 종료 |
| 34.793초 | 상태 처리 재개. ESP에서 58~63 ms 간격으로 생성한 7건을 PC가 1.002 ms에 처리 |

당시 TCP가 먼저 와야 할 데이터를 기다렸다가 묶어서 전달한 현상과 맞는다. 순서 이탈 누계 증가량 3을 유실 패킷 수로 해석하지 않는다. PC의 수신 관측만으로 ESP 무선 송신, 공유기, PC 무선 구간의 지연을 분리할 수 없다. [원문](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/run02/status.ndjson.gz)에 공백 뒤 상태 215개, [MCAP](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/run02/bag/metadata.yaml)에 마지막 위치 뒤 스캔 125개가 남았다.

[HTTP 분석](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/timing.json)에서 두 회차 시간 초과 8건 중 7건의 요청 직전·직후 상태 간격은 정상이었다. 재사용 연결 대기 한도를 500 ms에서 120 ms로 줄이고 새 연결로 다시 받자 실물 02회차의 시간 초과 6건에서 각 0~1스캔을 놓쳤다. 전체 5개, 조종 중 2개가 빠졌다. 원인 제거와 모든 스캔 보존은 미확인이다.

## 조종 화면과 기록기의 기존 연결을 함께 쓰기

- 두 연결은 같은 ESP와 공유기를 거친다. 한쪽이 제때 받는 경우만 이득이 있다. 첫 일치 검증 뒤 원래 관측 시각과 상태가 보존된 한 건만 센서 수신기로 전달한다. 직접 수신과 브라우저 원본은 각각 남긴다.
- [세 조건을 세 번씩](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/README.md) 재현했다. 한쪽 지연 6회에서 최대 병합 공백은 71.7~72.9 ms였다. 양쪽 지연 3회는 위치가 중단됐다. 아홉 회 모두 상태 184개가 원문과 일치했다. [두 전체 기록](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/full_replay.json)에서도 887개와 3,898개의 동작을 확인했다.
- 이 기능은 선택 사항이다. 실물에서 자동으로 적용되거나 기존 조종 탭을 감시하지 않는다. PC의 위치 출력 중단은 모터 정지를 보장하지 않는다. 가짜 위치 발행, 자동 조종, 끊긴 지도 이어 붙이기를 하지 않는다.

## 지도를 만든 주행을 AMCL로 다시 읽기

![실물 지도와 AMCL 경로](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/amcl.png)

[직진 대조](../../assets/logs/sensor_design/2026-12-14_sensor_link_18/forward.json)에서 EKF 20.1 cm, LiDAR 단독 정합 20.4 cm였다. 이어서 [첫 방 지도](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/README.md)에 스캔 2,177개를 넣었다. SLAM 추정 경로 9.65 m, 5 cm 격자 9,512칸은 Nav2에서 다시 읽어 모두 일치했다. 미관측 4,326칸이며 방 전체를 확인한 상태는 아니다.

[AMCL 1배속](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/realtime/result.json)에서 기존 SLAM 위치를 제외하고 스캔 2,177개와 EKF TF로 위치 390개를 계산했다. 같은 시각 160쌍에서 위치 차이 중앙값 2.27 cm, 95백분위 3.95 cm, 방향 차이 중앙값 1.00°였다. [출발점을 변경](../../assets/logs/sensor_design/2026-12-14_sensor_link_20/offset/result.json)하자 위치 차이 95백분위가 20.09 cm였다. 독립 주행과 실측 위치가 필요하다.

## SENSOR-LINK-21 · 재개 조건과 판정

1. 마지막 전원 상태는 [인수인계](../handoff/CURRENT_SESSION_CONTEXT.md)에서 먼저 확인한다. 새 검증은 사용자와 함께 정지 상태에서만 시작한다. 이미 확인한 수동 주행은 반복하지 않는다.
2. 이전 조종 탭과 자동 재연결이 겹치지 않도록 전원이 꺼져 있을 때 정리한다. 새 시험에서는 [전용 조종 창](../../05_ROS2_Integration/bench/encoder_odom/status_view.py) 하나와 [실행기](../../assets/logs/sensor_design/2026-12-14_sensor_link_19/room.py)의 직접 연결 하나만 쓴다. 전용 창의 새 로그를 실행기의 `--browser-log`로 지정한다. S0 잠금·S2 미조작, 실제 정지와 출력 0을 확인한 뒤 센서만 기록한다. 헤드리스 실물 사용과 제3 연결은 허용하지 않는다.
3. [사후 대조](../../05_ROS2_Integration/bench/encoder_odom/audit_pair.py)에 회차 폴더와 전용 창 로그를 전달한다. 직접 수신·창·병합의 최대 공백, 250 ms 초과 횟수, 동일 JSON과 원래 시각, /odom·TF와 C1 순번을 확인한다. 한쪽만 긴 공백이 실제로 발생했고 병합에는 누락·역행이 없으며 위치가 유지될 때에만 해당 경우의 실물 개선을 인정한다. 지연이 없으면 미재현으로 기록한다.
4. 양쪽 동시 지연, 재부팅, 데이터 충돌이나 위치 중단이 생기면 시험을 중단하고 남은 원본과 HTTP 소켓 통계를 대조한다. 문제를 재현하려고 주행 중 고의로 통신을 끊지 않는다. 조종 창 전환·연결 유실 시 정지 검증과 독립 기록 AMCL을 거친 뒤 실물 목표·취소를 검토한다.
