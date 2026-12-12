# 1 m 지상 주행의 엔코더 오도메트리 재생

2026-10-23에 저장한 좌우 엔코더 카운트로 차체 이동량을 계산했다. 대표 회차의 [RViz 재생 화면](run04_rviz.gif)은 재생 중 움직임을 발췌한 것이다. 고정 프레임은 `odom`, 격자 한 칸은 10 cm다.

| 원본 | 고유 엔코더 표본 | 좌우 평균 누적거리 | 최종 x, y | 최종 yaw | 마지막 카운트 변화 이후 정지 구간 |
| --- | ---: | ---: | --- | ---: | ---: |
| [run03](../../wifi_link/2026-10-23_ground_1m_run03/browser_report.json) | 261 | 1.002640 m | 1.000751, −0.056818 m | −5.850° | 5.8초 |
| [run04](../../wifi_link/2026-10-23_ground_1m_run04/browser_report.json) | 279 | 1.000953 m | 0.999764, −0.043492 m | −4.680° | 9.1초 |

기존 거리 분석기가 수용한 ARM~DISARM 구간에서 중복 텔레메트리를 제외했다. 카운트 간 거리는 기존 기하 계수 1687/19500 mm/count로 환산했다. 좌우 이동량의 평균으로 전진 거리, 차이와 모델의 궤도 중심 간격 0.233 m로 회전각을 계산해 매 표본의 원호를 적분했다. ROS 시각에는 당시 STM32의 엔코더 측정 시각을 사용했다. 두 회차의 누적거리 결과는 [기존 실측 대조](../../wifi_link/2026-10-23_ground_1m_run04/repeat_comparison.json)와 일치한다. 사용자가 바닥에서 측정한 전진거리는 두 회차 모두 1.002 m였다. 횡이동과 각도의 독립 실측, 유효 궤간 보정, 공분산 추정은 남아 있다. 이 bag은 위치·속도와 TF 표시를 재현하는 용도다.

프로젝트 루트에서 다음 명령으로 [run04 bag](run04)을 다시 볼 수 있다. 27.8초 동안 표본별 `/odom`, `/tf`, `/joint_states`를 각 279건 재생한다. 주행 명령 토픽은 없다.

```bash
source /opt/ros/jazzy/setup.bash
ROS_DOMAIN_ID=179 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ros2 launch 05_ROS2_Integration/bench/encoder_odom/replay.launch.py
```

[변환기](../../../../05_ROS2_Integration/bench/encoder_odom/make_replay.py)는 첫 인자로 원본 `browser_report.json`, 둘째 인자로 새 bag 디렉터리 경로를 받는다.
