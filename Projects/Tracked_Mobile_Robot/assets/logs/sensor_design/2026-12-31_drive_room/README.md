# ROOM-02에 다른 주행 기록을 겹치면 얼마나 맞을까?

2026-12-31 KST · [지도와 주행 구간 비교](compare.html) · [구간별 수치](summary.json) · [ROOM-02 지도와 표시선](../2026-12-14_room_02/README.md) · [PC 분석 도구](../../../../05_ROS2_Integration/bench/room_localization/score_room.py)

**19회차 마지막 16개 스캔에서 지도와 겹친 점의 비율이 오도메트리만 썼을 때 69.45%에서 AMCL 보정을 더했을 때 97.40%로 높아졌다.** 지도에 거울과 신발장 가림막을 표시한 구역에서는 AMCL을 써도 44.09%까지 내려갔다. 전체 평균만으로 첫 목표 경로를 정하기 어렵다.

원본은 모두 12월 14일 실물 기록이다. 가림막을 설치하기 전에 얻은 세 기록은 저녁에 만든 ROOM-02의 지도 제작에 사용하지 않았다. 12월 29~31일 우회전 시험과 같은 주행의 LiDAR 기록은 확보하지 못했다. 이번 결과로 [우회전 영상과 EKF 사이의 변위 차이](../2026-12-31_drive_reference/README.md)를 확정할 수 없다.

## 결과를 읽는 방법

**일치율**은 유효한 LiDAR 거리점 중 가장 가까운 지도 점유 칸 중심까지 거리가 10 cm 이내인 점의 비율이다. 5 cm 격자 두 칸에 해당하는 기존 비교 기준을 썼다. 이 수치로 로봇의 위치 오차, 장애물까지의 여유, 자율주행 성공률을 판단할 수 없다. 모든 비율은 구간 전체 거리점 수로 가중했다. 지도 밖에 찍힌 점도 남겼다.

| 지도 제작과 별도인 기록 | 평가 스캔 | 거리점 | 오도메트리만 | AMCL 보정 포함 | AMCL 거리 중앙값 / 90백분위 |
|---|---:|---:|---:|---:|---:|
| [19 · 방 주행](../2026-12-14_sensor_link_19/README.md) | 2,165 | 770,904 | 86.59% | 91.55% | 2.27 / 8.25 cm |
| [24 · 정지](../2026-12-14_sensor_link_24/README.md) | 970 | 358,374 | 96.30% | 96.30% | 2.10 / 4.03 cm |
| [25 · 직진과 좌회전](../2026-12-14_sensor_link_25/README.md) | 1,336 | 490,343 | 95.26% | 95.27% | 2.17 / 3.49 cm |

- 19회차 전체에서 90백분위 거리가 12.94 → 8.25 cm로 줄었다. 마지막 16개에서는 중앙값이 6.43 → 2.57 cm로 줄었다. AMCL은 앞서 받은 스캔으로 누적된 위치 차이를 줄이는 데 도움이 됐다.
- 24회차에는 AMCL 직접 위치 출력이 최초 1회뿐이었다. 위치가 변하지 않아 두 결과가 같았다. 25회차는 정지 시간이 길어 [기존 조종 구간](../2026-12-14_sensor_link_25/metrics.json)을 따로 확인했다. AMCL 기준 직진 요청 중 13개는 94.95%, 좌회전 요청 중 12개는 96.44%, 좌회전 후 16개는 99.08%였다.
- [비교 화면](compare.html)에서 19회차의 ‘마지막 16개’와 ‘AMCL 일치율이 가장 낮은 16개’를 오가면 차이가 보인다. 지도 상단은 한 스캔, 구간 설명은 선택한 구간 전체의 값이다. 그래프에는 전체 스캔을, 지도에는 124개 대표 장면을 담았다. 스캔 번호는 각 기록의 `/c1_map/scan`을 1부터 센다.

## 거울과 가림막 부근에서 달라진 점

19회차에서 연속 16개 스캔의 AMCL 일치율이 가장 낮은 구간은 **1,236~1,251번**이었다. 가장 낮은 구간을 자료에서 고른 것이므로 다른 주행의 예상치로 쓸 수 없다.

| 같은 구간의 비교 조건 | 10 cm 이내 | 거리 중앙값 |
|---|---:|---:|
| 오도메트리만 사용 · 보정 지도 | 37.54% | 17.26 cm |
| AMCL 보정 포함 · 보정 지도 | 44.09% | 15.01 cm |
| 같은 AMCL 자세와 거리점 · 편집 전 지도 | 60.33% | 5.47 cm |

1. [점유 격자만 바꾼 대조](../2026-12-14_room_02/run02/grid/room.yaml)에서 총 5,493점 중 892점은 편집 전 지도에서만 10 cm 이내였다. 자세는 모두 보정 지도로 재생한 값을 유지했다. 반사가 의심되는 영역을 가린 목적과 거리점 일치율은 별개다. 이 차이를 근거로 지도에서 거울이나 가림막 표시를 지우지 않는다.
2. [표시선 교차 계산](../../../../05_ROS2_Integration/bench/room_localization/score_room.py#L34)에서 센서부터 거리점까지의 선이 거울 또는 가림막 표시 구간을 통과하고 10 cm 이상 더 나간 점이 1,276개였다. 이 중 1,274점은 불일치했다. 이 방향을 제외해도 나머지 4,217점의 일치율은 57.39%에 그쳤다. 표시선은 추정 자세에 따라 달라 보이므로 개별 반사나 원인을 확정할 수 없다.
3. **별도 참고**　가림막 설치 후 [지도 제작 때 기록한 스캔과 당시 PC 재생 결과](../2026-12-14_room_02_amcl/README.md)에서 19회차 1,243번과 방향 차가 15° 이내인 후보 중 가장 가까운 추정 위치는 1,750번이었다. 두 추정 위치 차이는 6.06 cm, 방향 차이는 6.61°였다. 주변 1,743~1,758번은 보정 지도에서 86.22%, 편집 전 지도에서 97.83%였다. 지도 제작에 쓴 입력이고 환경과 자세도 달라, 이 차이를 가림막 설치 효과로 해석할 수 없다.

## PC에서 무엇을 검증했나

- [센서 입력](../../../../05_ROS2_Integration/bench/room_localization/room_data.py#L73)은 [19](../2026-12-14_sensor_link_19/run02/bag/metadata.yaml)·[24](../2026-12-14_sensor_link_24/run01/bag/metadata.yaml)·[25](../2026-12-14_sensor_link_25/run01/bag/metadata.yaml)의 지도용 스캔 4,507개다. 각 스캔 시각을 감싸는 `odom → base_footprint` 두 변환 사이에서 X·Y와 연속화한 방향을 보간했다. 표본 간격 최대는 각각 36.29, 35.40, 33.46 ms였다. 장착 변환에서 센서 중심은 차체 기준 앞쪽 81.378 mm였다.
- [초기 위치](../../../../05_ROS2_Integration/bench/room_localization/room_data.py#L142)는 회차별 첫 12개 스캔을 오도메트리 좌표로 모아 [23회차의 지도 탐색 방법](../2026-12-14_sensor_link_23/seed.py)을 ROOM-02에 적용했다. 이 36개는 AMCL 재생과 점수에서 뺐다. 오도메트리만 쓴 경로도 같은 초기 위치를 쓴다.
- [로컬 Nav2 재생](../../../../05_ROS2_Integration/bench/room_localization/replay_room.py)은 검증한 루프백 전용 DDS 설정을 사용했다. 원본에서 지도용 스캔·장착 TF·오도메트리 TF만 전달했다. 기존 지도, SLAM 위치, 예전 AMCL 위치와 `map → odom`, 주행 명령은 전달하지 않았다. [ROOM-02 보정 지도](../2026-12-14_room_02/review/room.yaml)와 [기존 AMCL 설정](../2026-12-14_room_02_amcl/review/amcl.yaml)을 사용하고 각 시작 자세만 지정했다.
- [시각별 비교](../../../../05_ROS2_Integration/bench/room_localization/score_room.py#L25)에서는 현재 스캔으로 갱신한 위치가 그 스캔의 점수에 영향을 주지 않도록 직전 스캔까지의 지도 변환을 적용했다. 첫 평가에는 초기 정렬값을 썼다. 시간순 재생이며 실시간 통신 지연을 재현한 결과는 아니다. 거리점 채점에는 기존 [0.25~8 m 범위](../2026-12-14_room_02_slip/scan_delta.py#L10)를 사용했다.
- [19회차 변환](tf19.csv) · [24회차 변환](tf24.csv) · [25회차 변환](tf25.csv)　`scan_ns`는 AMCL 변환 시각에서 설정값 0.2초를 뺀 스캔 시각이다. `update`는 새 AMCL 자세 출력 여부다. 4,471개 모두 원본 시각과 일치했다. 직접 위치 출력은 각각 390·1·9건으로, 같은 시각의 변환을 합친 값과 위치 0.1 mm, 방향 0.0001 rad 이내에서 일치했다. 이 허용치는 두 출력의 일관성 검사에만 썼다.

## 재현

프로젝트 루트에서 실행한다. 저장한 변환만으로도 점수와 화면을 다시 만들 수 있다. [검사 코드](../../../../05_ROS2_Integration/bench/room_localization/test_room.py)와 기존 LiDAR·오도메트리 검사를 합쳐 119건 통과했다. Chrome 폭 390 px와 1,110 px에서 각각 45가지 조합과 점 분류를 검사했다.

```bash
source /opt/ros/jazzy/setup.bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
d=05_ROS2_Integration/bench/room_localization
e=05_ROS2_Integration/bench/encoder_odom
v=assets/logs/sensor_design/2026-12-31_drive_room
out=$(mktemp -d)
python3 -B "$d/score_room.py" "$v" "$out/score"
cmp "$out/score/summary.json" "$v/summary.json"
cmp "$out/score/compare.html" "$v/compare.html"
python3 -B -m pytest -q -p no:cacheprovider "$d" "$e" 05_ROS2_Integration/bench/rplidar_c1
```

AMCL부터 다시 실행할 때는 빈 로컬 ROS 도메인과 [전용 실행기](../../../../05_ROS2_Integration/bench/encoder_odom/local_dds.py)를 사용한다. 원본을 3배속과 5배속으로 각각 재생해 세 변환 CSV가 바이트 단위로 같았다. 저장한 결과와 재생한 결과에서 요약과 화면도 같았다.

```bash
for rate in 3 5; do
  for run in 19 24 25; do
    ROS_DOMAIN_ID=$((60 + run)) python3 -B "$e/local_dds.py" python3 -B "$d/replay_room.py" "$run" "$out/replay$rate" --rate "$rate"
    cmp "$v/tf$run.csv" "$out/replay$rate/tf$run.csv"
  done
done
```

**다음 작업**　기존 [89회차의 첫 목표 후보 경로](../2026-12-17_sensor_link_89/README.md)와 일치율 저하 구간을 지도에서 대조한다. 이 기록에는 절대 위치 실측값과 현재 배치의 정지 여유가 없다. 보드·지도·필터는 그대로 두고 이번 작업에서 실물 연결과 Nav2 목표 전송은 하지 않았다.
