# ROOM-02 정지 녹화분을 RViz에 표시한 PC 검사

2027년 1월 2일 22시 34분 KST · PC 코드 `bcfd21fc` · [원본](../../2027-01-02_room02_cable/bag/) · [수치](report.json) · [Nav2 결과](preview.json)

![21시 55분 녹화분을 사용한 RViz 화면. 파란 차체에서 주황색 경로가 이어지고 청록색 점이 주변 벽에 겹친다.](rviz.png)

21시 55분의 정지 녹화에서 첫 스캔 2초 전부터 센서 토픽과 차체 TF를 원래 간격대로 내보냈다. 고정 TF는 별도로 제공했다. [재생 코드](../replay_sources.py)는 PC 시계에 맞춰 동적 헤더에 같은 시간을 더하고 기존 차체 모델을 발행했다. 센서 수집 당시의 지연과 PC에서 재생할 때의 지연은 다를 수 있다.

- [검사기](../verify.py)로 승인·속도 목표 10건·해제·취소 확인 시점의 네 센서 헤더 52개를 원본과 대조했다. 원본과의 공통 시각 차이는 [재생 로그](source.log)와 일치한다.
- 출발 추정점과 목표점 간 직선거리 0.561 m, 계획 경로점 24개다. 전역·지역 시작 비용은 136·138이며 기존 정적 비용 지도와 비교해 추가된 장애물은 35·36칸이다. 둘 다 출발점 반경 23 cm 안에 추가된 장애물은 없다.
- Nav2는 PC 전용 토픽에서 속도 목표 10건을 만든 뒤 의도대로 취소했다. 제어권과 보드 응답은 모의했다. 이 검사는 실물 주행 거리·절대 위치 오차·장애물 회피 성능을 측정하지 않는다.
- [RViz 로그](rviz.log)에 초기 변환 대기 중 표시 큐 누락, GLSL 샘플러 오류와 자세 공분산 경고가 있다. 저장한 화면에서 지도·차체·스캔·주황색 경로가 함께 보인다. 지역 비용 지도는 기본적으로 숨겨져 있고 [저장한 배열](before.npz)로 대조했다. 공분산의 신뢰도는 판정하지 않았다.

## PC에서 재현하기

ROS 2 Jazzy가 설정된 셸 두 개에서 `05_ROS2_Integration/bench/nav2_first_goal` 폴더를 연다. 두 셸은 같은 빈 로컬 도메인을 사용한다. 이 재생과 실제 센서 수집을 한 도메인에서 동시에 실행하지 않는다.

첫 번째 셸에서 미리보기를 시작한다.

```bash
output=$(mktemp -d)/room
ROS_DOMAIN_ID=189 python3 -B ../encoder_odom/local_dds.py python3 -B room_live_preview.py "$output" --costmaps c1 --rviz --sensor-wait-s 240
```

`Waiting for local stationary sensors`가 뜨면 두 번째 셸에서 재생한다.

```bash
ROS_DOMAIN_ID=189 python3 -B ../encoder_odom/local_dds.py python3 -B ../../../assets/logs/sensor_design/2027-01-02_room02_rviz/replay_sources.py
```

수신 시점에 따라 비용 지도에 추가되는 칸 수는 달라질 수 있다. [저장된 결과](preview.log)에 대한 검산은 위 두 명령과 별개로 이 문서의 폴더에서 `python3 -B ../verify.py`로 실행한다.
