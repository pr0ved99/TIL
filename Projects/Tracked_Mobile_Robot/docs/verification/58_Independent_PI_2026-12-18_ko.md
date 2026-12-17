# 검증 58 · 속도 보정 비교에서 좌우 독립 전진까지

2026-12-17~18 · SENSOR-LINK 71~105 · [105회차 그래프](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf) · [원본과 계산](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md) · [ROOM-02 계획](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)

**두 궤도가 같은 속도로 돌도록 보정할 수 있고, 한쪽만 목표 속도를 낮출 수도 있다.** 전진 5초씩 차체를 띄운 조건에서 확인했다. 궤도가 땅에 닿으면 미끄러짐과 부하가 달라진다. 이 기록으로 지상 회전 반경과 정지 거리는 결정할 수 없다.

## 같은 속도를 요청했을 때

[88회차 동일 빌드 비교](../../assets/logs/sensor_design/2026-12-17_sensor_link_88/README.md)에서 양쪽에 320 CPS를 요청했다. 각 시험의 중간 4초 평균이며 단위는 초당 엔코더 카운트(CPS)다.

| 방식 | 왼쪽 | 오른쪽 | 두 평균의 차이 |
|---|---:|---:|---:|
| OFF · 기본 출력 | 343.5 | 264.25 | 79.25 |
| P · 현재 오차 반영 | 329.25 | 286.5 | 42.75 |
| PI · 누적 오차도 반영 | 319.5 | 312.25 | 7.25 |

세 번 모두 보정 보고 47회와 완료 2/2를 확인했다. 각 방식은 한 번씩 측정했다. PI에서도 0.1초별 좌우 차이의 절댓값은 평균 28.25 CPS였다. [시간별 그래프](../../assets/logs/sensor_design/2026-12-17_sensor_link_88/speed_comparison_ko.pdf)

## 좌우에 다른 속도를 요청했을 때

[102회차](../../assets/logs/sensor_design/2026-12-18_sensor_link_102/README.md)에는 두 목표를 모두 500 CPS로 두고 중간 4초 평균 좌 507.5·우 500.25 CPS를 확인했다. 이때 오른쪽은 10% 출력에 한 번 닿았다.

104회차에는 STM32가 왼쪽 목표를 500으로 유지하고 오른쪽 목표를 보정할 때마다 15씩 내려 12회째 320에 도달하도록 했다. ESP32는 보정 순번과 오른쪽 목표를 대조한다. 일반 주행 명령은 계속 차단한다. 사용자가 두 보드를 빌드하고 적용했다. 이번 변경은 요청대로 새 PC 모의시험을 생략했다. [코드 위치와 빌드 해시](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md#104회차에서-바꾼-부분)

[105회차 속도표](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speeds.csv)에서 출발과 감속을 제외하기 위해 첫 엔코더 변화 후 2.0~4.5초를 선택했다. 왼쪽 500.8·오른쪽 318.4 CPS로 평균 차이는 182.4 CPS였다. 25개 구간 모두 왼쪽이 빨랐다. 양쪽 모두 10% 도달 0회였다. 오른쪽은 280~360 사이를 오갔다. 280 CPS를 목표로 유지한 기록은 없다.

[보드 PASS](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/end.jsonl)와 [화면](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/browser.txt)이 일치했다. 보정 47회·전환 2/2. 마지막 키 유지 요청은 완료 뒤 도착했다. 사용자가 실제 전진 후 정지·S0 잠금·S1 OFF·이상 없음을 확인했다. [상태 5건](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/finish_013723.jsonl)도 비상정지와 좌우 출력·속도 0이었다. 정지 요청 뒤 124·224 ms는 [두 보고의 수신 시점](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/stop_time.json)이다. 자이로 초기화가 실패해 엔코더만 사용했다.

## 중간에 멈췄던 이유와 증거 범위

- [71회차](../../assets/logs/sensor_design/2026-12-17_sensor_link_71/README.md)에서 7% 출발 실패와 보고 검사 중단을 구분했다. [73회차](../../assets/logs/sensor_design/2026-12-17_sensor_link_73/README.md)부터 5초 비교를 진행했다. [74회차](../../assets/logs/sensor_design/2026-12-17_sensor_link_74/README.md)의 9% 전진 성공과 7% 첫 응답 불일치는 별도 현상이다.
- [84회차 USB](../../assets/logs/sensor_design/2026-12-17_sensor_link_84/README.md)에서 출력 변경 직전 아직 처리할 1바이트를 확인했다. [86회차](../../assets/logs/sensor_design/2026-12-17_sensor_link_86/README.md)의 39회 뒤 중단을 PC에서 재현했다. [87회차](../../assets/logs/sensor_design/2026-12-17_sensor_link_87/README.md)는 정상 유지 명령의 수신이 끝날 때까지 해당 보정을 최대 5 ms 보류하고 취소·오류·기한 초과 시 폐기했다. 88회차 3회에서는 같은 중단이 재발하지 않았다.
- [93회차](../../assets/logs/sensor_design/2026-12-17_sensor_link_93/README.md)에서 9% 전후진과 좌우 회전 네 가지 부호가 맞았다. [94회차](../../assets/logs/sensor_design/2026-12-17_sensor_link_94/README.md)의 직접 버튼 동작과 배터리 선 전류 표시는 별도다. 짧은 기동 전류의 상한은 미확인이다. [100회차](../../assets/logs/sensor_design/2026-12-18_sensor_link_100/README.md)의 양쪽 전진 12% 고정 출력에서 중간 4초 평균은 좌 856.25·우 698.25 CPS였다. 독립 PI 전진은 9% 출발, 상한 10%다.

## 다음 판단

[89회차 가상 도착](../../assets/logs/sensor_design/2026-12-17_sensor_link_89/README.md) 오차는 2.82 cm였다. [103회차 경로 분석](../../assets/logs/sensor_design/2026-12-18_sensor_link_103/README.md)에서는 더 빠른 쪽을 최대 500 CPS로 제한하고 비율을 유지했다. 172개 요청 중 오른쪽 280 미만이 8건이다. 169번째 우 229.56 CPS는 80 ms로 엔코더 속도 보고 간격 100 ms보다 짧았다. 12/21에 이 8건에서 요청 지속 시간과 실제 필요한 감속량을 먼저 비교한다. 일정 속도 유지 능력과 짧은 명령을 따라가는 능력을 구분한다.

[12/18~20 휴식과 재개 일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md) · [변경한 마일스톤](../plans/2026-11-27_TMR_Milestone_Deadlines_ko.md) · [프로젝트 홈](https://www.notion.so/3bba7326f87b803db34afab526f55bf7)
