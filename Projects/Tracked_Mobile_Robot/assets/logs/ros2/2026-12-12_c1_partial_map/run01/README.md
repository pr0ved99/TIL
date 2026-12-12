# 실물 C1 손회전 bag으로 만든 첫 부분 지도

12/12 Wi-Fi C1 스캔과 실물 EKF를 함께 기록한 두 번째 회차를 ROS 2 Jazzy의 `slam_toolbox` 동기 매핑 모드로 재생했다. 로봇을 손으로 왼쪽으로 돌렸고 차체 위치도 조금 바뀌었다는 사용자 관찰이 있다. 실제 이동 거리나 방 치수는 계측하지 않았다. [입력 회차](../../2026-12-12_c1_wifi_ekf/run02/README.md) · [저장한 지도 YAML](partial_map.yaml) · [격자 이미지](partial_map.pgm) · [RViz 화면](rviz_map.png)

## 생성 및 확인 결과

- 1배속 재생에서 `/c1_live/scan` 290개를 관측했다. 스캔 시각의 `odom → base_footprint → c1_live_laser`는 bag의 TF를 사용했고, SLAM에서 `/map`과 `map → odom`이 발행됐다. 스캔 시각에 대응해 SLAM이 내보낸 `/pose` 메시지는 18개였다. [자세 기록](poses.csv)
- 최종 격자는 **86 × 62셀**, 한 셀은 **5 cm**다. 관측된 빈 공간 1,535셀, 점유 220셀, 미상 3,577셀이다. 가로 4.30 m × 세로 3.10 m는 이미지가 담는 범위다.
- 이전 회차의 오른쪽 긴 반사면이 나타나는 `map` 좌표 구간(x 1.60~2.45 m, y −0.45~+0.55 m)을 저장된 격자에서 확인했다. 20개 행 모두 점유 셀이 한 줄에 1~3개 연속으로 나타났고, 이들은 대각선 이웃을 포함해 한 덩어리로 연결됐다. 이 결과는 해당 구간에서 회전 전후 관측이 분리된 두 벽으로 그려지는 현상을 보이지 않았다는 뜻이다. 벽의 실제 위치 정확도와 전체 방의 형태는 후속 주행에서 확인한다.
- Nav2 `map_saver_cli`로 저장한 뒤 별도 ROS 도메인의 `map_server`에서 YAML을 다시 읽었다. 재발행된 `/map`, PGM을 ROS 행 순서로 읽은 값, 저장 직전 원래 지도에서 **5,332셀 전체가 일치**했다. YAML 원점은 저장기의 소수점 세 자리 정밀도로 기록됐다. [입력·출력 해시와 검증 수치](verification.json)

## 재생 조건

`slam_toolbox` 2.8.5, Nav2 지도 서버 1.3.14를 사용했다. 동기 매핑 기본 설정을 바탕으로 실물 토픽과 거리 범위(0.05~15 m)를 맞췄다. 회전 중심의 짧은 기록이므로 이동 0.05 m 또는 회전 0.05 rad, 최소 시간 간격 0.15초를 설정하고 루프 폐쇄를 껐다. 아래는 프로젝트 루트에서 실행하는 절차다. [실제 매핑 설정](mapper.yaml)

각 터미널에서 Jazzy 환경을 불러오고 같은 로컬 ROS 도메인을 쓴다.

```bash
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=89 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
run_dir="$PWD/assets/logs/ros2/2026-12-12_c1_partial_map/run01"
```

첫 터미널에서 매퍼를 기동한다.

```bash
ros2 launch slam_toolbox online_sync_launch.py use_sim_time:=true slam_params_file:="$run_dir/mapper.yaml"
```

매퍼가 활성화되면 두 번째 터미널에서 당시 시각과 TF를 함께 재생한다.

```bash
ros2 bag play assets/logs/ros2/2026-12-12_c1_wifi_ekf/run02/bag --clock 50 --delay 2 --rate 1 --disable-keyboard-controls --topics /tf_static /tf /odom /c1_live/scan
```

재생이 끝난 뒤 매퍼가 실행 중일 때 새 출력 경로로 저장할 수 있다.

```bash
ros2 run nav2_map_server map_saver_cli -t /map -f /tmp/tmr_partial_map --fmt pgm --mode trinary --free 0.25 --occ 0.65 --ros-args -p save_map_timeout:=10.0 -p map_subscribe_transient_local:=true
```

저장본만 보려면 다음 명령을 실행한다. 지도 서버와 RViz는 함께 실행되고 RViz 창을 닫으면 종료된다. 이 보기에는 고정 프레임 `map`과 저장된 격자가 표시된다. 로봇 TF를 재생하지 않아 RViz의 전역 TF 상태가 경고로 표시될 수 있다.

```bash
ROS_DOMAIN_ID=90 ros2 launch 05_ROS2_Integration/bench/rplidar_c1/show_saved_map.launch.py map_file:="$run_dir/partial_map.yaml"
```
