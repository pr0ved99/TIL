# SENSOR-LINK-19 · 무선 조종과 실시간 실내 지도

> **12/14 오후 추가 · 신발장 단차 주의**　사용자가 신발장 바닥이 방 바닥보다 5cm 낮다고 확인했다. 이 원본 지도에서 신발장 쪽 기존 목표는 빈 칸으로 표시된다. 아래 지도와 ZIP에 금지 구역은 없다. [26회차 수정 경로](../2026-12-14_sensor_link_26/README.md)는 PC 시험용이다. 실제 단차 경계는 아직 모른다.

**2026년 12월 14일 · 첫 실물 지도 저장과 Nav2 재로딩 확인**  
[지도 묶음](tmr_room_map.zip) · [지도 설정](run02/grid/room.yaml) · [점유 격자](run02/grid/room_7c5a86cb14c47730.pgm) · [계측](run02/result.json) · [주행 중 RViz](run02/second.png) · [정지 화면](run02/end.png)

![실물에서 얻은 지도와 SLAM의 위치 추정](room.png)

## 결과를 읽는 법

| 확인 항목 | 결과 |
| --- | --- |
| 조종 | 사용자가 기존 Chrome 화면으로 전진과 방향 전환을 직접 수행하고 정지 후 Space로 해제했다. ARM부터 DISARM까지 152.059초다. PC 기록기는 센서만 요청했다. |
| 이동 | [SLAM 위치](run02/poses.csv) 302개를 순서대로 이은 길이 9.649 m, EKF 위치를 이은 길이 9.516 m. 표본 주기와 좌표계가 다르다. 실측 거리는 없다. |
| 지도 | 지도 입력 2,177스캔. 저장 해상도 5 cm, 원본 82 × 116칸. 그림은 정면을 위로 돌렸다. 5.80 × 4.10 m는 표시 범위다. 방 전체의 실측 치수와 가려진 곳은 확인하지 않았다. |
| 검증 | 저장 파일과 [Nav2 map_server 재로딩](run02/reload.json)의 9,512칸이 일치한다. 빈칸 4,178, 점유 1,008, 미관측 4,326이다. ZIP을 풀어 다시 같은 결과를 확인했다. |
| 지나간 위치 | [현재 Nav2 설정](../../../../05_ROS2_Integration/src/tmr_sim/config/nav2_params.yaml)의 270 × 268 mm 사각형을 SLAM 위치마다 회전시켰다. [302개 표본](run02/path_check.json) 모두 점유·미관측 칸과 겹치지 않았다. 표본 사이의 경로, 동적 장애물, 여유 폭, 자율주행 안전성은 별도 검증이 필요하다. |

지도는 현재 관측한 영역의 **첫 후보**다. SLAM Toolbox의 루프 폐쇄는 이전 검증과 동일하게 껐다. AMCL 재위치 추정과 목표점 주행은 수행하지 않았다. [RViz 로그](run02/rviz.log)에 초기 셰이더 오류와 초기 TF 표시 누락이 남았다. 사용자와 화면 기록에서 실제 지도와 거리 갱신을 확인했고 저장 격자는 화면을 거치지 않는다.

## 수신이 멈춘 곳

| 구간 | 관측과 조치 |
| --- | --- |
| [PC 재생](replay/grid/status.json) | 이전 직진 기록의 188스캔을 실시간 속도로 재생했다. 모두 전달하고 [이전과 같은 5,368칸](replay/reload.json)을 복원했다. |
| [01회차 정지](run01/check.json) | 배터리 단독, S2 미조작. [C1 HTTP](run01/scan.log) 헤더를 약 501 / 518 ms 기다리다가 각각 5개씩 빠졌다. 지도는 16번째 스캔 뒤 멈췄고 원본과 위치 30 Hz는 계속 들어왔다. |
| [02회차 실물](run02/scan.log) | 같은 부팅, 새 지도. 재사용 연결에서 응답을 120 ms 이상 기다리면 연결을 닫고 한 번 새로 요청했다. 새 연결의 대기 한도는 500 ms다. 헤더 시간 초과 6회, 각 사건에서 누락 0~1개. 모든 시간 초과의 원인이 같은지는 알 수 없다. |
| 기록 범위 | 원본 스캔 2,320개는 발행 로그의 순번과 전부 일치했다. 시작 18개는 지도 입력 구독 전에 저장됐다. 지도에 전달한 660~2839번 사이의 수신 스캔 2,177개 모두에 앞뒤 위치가 있었다. ARM 동안 1,520개 수신, 2개 순번 누락. |
| 정지 후 | 02시 38분 24.464초에 DISARMED. 9.92초 뒤 상태 처리 간격이 408.83 ms로 벌어졌다. [위치 수신기](run02/launch.log)가 250 ms 기준으로 종료했고 [지도 입력](run02/mapping.log)도 멈췄다. 마지막 위치 뒤 스캔 125개를 별도 보관했다. [실행 실패 기록](run02/failure.json)은 위치 종료를 감지한 시각이다. |

[상태 원문](run02/status.ndjson.gz)에서 그 공백 동안 PC 타이머는 80회 실행됐고 가장 긴 간격은 5.32 ms였다. 상태 소켓의 TCP 수신 순서 이탈 누계는 0 → 3, 데이터 유휴 시간은 최대 408 ms였다. ESP의 상태 작성 간격 58~63 ms에 해당하는 7건을 PC에서 1.002 ms 동안 처리했다. C1의 별도 HTTP 연결에서도 같은 시간에 헤더 대기가 발생했다. 이번 정지 후 현상은 TCP에서 앞선 데이터를 기다리다가 한꺼번에 전달한 상황과 맞는다. 무선 구간·공유기·송신 보드 중 어느 지점에서 지연이나 유실이 생겼는지는 특정할 수 없다. 18회차 공백의 원인도 소급해 단정하지 않는다.

## 구현과 다음 작업

- [실행기](room.py)는 [원본과 위치 분리 기록](../2026-12-14_sensor_link_18/run_split.py)에 [실시간 지도 입력기](../../../../05_ROS2_Integration/bench/rplidar_c1/room_mapper.py), [SLAM 설정](../../../../05_ROS2_Integration/bench/rplidar_c1/c1_room.yaml), [RViz](../../../../05_ROS2_Integration/bench/rplidar_c1/C1_room.rviz)를 연결한다. 입력기는 TF로 차체 안쪽 반사점만 지도용 복사본에서 제외하고 앞뒤 위치를 확인한다. 스캔 공백 300 ms 초과, 위치 공백 250 ms 초과 시 지도 전달을 중단한다. PC 소프트웨어가 로봇을 정지시키지는 않는다.
- 원본은 [MCAP](run02/bag/metadata.yaml)에 저장한다. 각 격자 파일을 먼저 쓰고 해당 YAML을 교체한다. [이전 격자 202개](run02/prior_grids.zip)는 별도 보존했다. 이전 위치나 지도를 끊어진 구간과 이어 붙이지 않았다.
- 실물 종료 뒤 [C1 HTTP 브리지](../../../../05_ROS2_Integration/bench/rplidar_c1/live_esp_frame.py)에 지도 입력기와 기록기 양쪽의 구독을 기다리는 옵션을 추가했다. [PC 모의 시험](join.json)과 [검사 52개](tests.txt)를 통과했다. 양쪽 동시 대기는 실물 미검증이다. 보드 펌웨어는 바꾸지 않았다.
- 다음은 실물 전원 없이 이 지도와 주행 기록으로 AMCL 위치 추정을 확인하는 것이다. 새 주행 전에는 상태 수신 장기 공백 대책과 위치 중단 시 조종 중단 절차가 필요하다. 250 ms 제한은 유지한다.

## 전원 없이 재검증하기

ROS 2 Jazzy에서 이 폴더를 기준으로 실행한다. 재생은 비어 있는 PC 전용 도메인을 사용한다.

```bash
export ROS_DOMAIN_ID=110 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
dds=../../../../05_ROS2_Integration/bench/encoder_odom/local_dds.py
out=$(mktemp -d)
python3 "$dds" python3 room.py "$out/replay" --replay
python3 "$dds" python3 verify.py "$out/replay/grid"
python3 "$dds" python3 verify.py run02/grid
python3 analyze_room.py
python3 check_path.py
python3 plot_room.py
```

[기동](locked.json)과 [S0 해제](released.json) 이후 B2 재시작을 확인했다. 사용자가 02회차 뒤 S0 잠금, S1 OFF, 두 보드 소등, LiDAR·궤도 정지, LiPo·셀 알람·USB 허브 분리를 확인했다. JP5 E5V, 보드용 2핀 두 개 연결 상태를 유지한다.
