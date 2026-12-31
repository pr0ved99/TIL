# Portfolio Notes

**12/31 · [공통 PI의 실물 근거](../verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　브라우저와 ROS 2가 같은 설치판을 사용했다. 단독 우회전 5차에서 2초 출력·정지와 PC의 정상 반납 확인까지 마쳤다. 6·7차는 feedback 정지 후 추가 PWM이 없었다. 8차는 우회전 중 버튼 해제로 정지하고 제어권을 반납했다. 9차는 ROS 2 제어 소켓 종료 후 정지했고 재출발하지 않았다. 실물 Nav2 목표 도착은 미확인이다.

**12/30 · [제어기 기록과 영상 비교](../verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[직진 그래프](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/straight_video/straight.png)에서 이동량과 두 정지 표본을 볼 수 있다. 영상의 잔여 이동량은 제동 여유로 확정하지 않았다.

**12/29 · [검증 69](../verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[좌회전 14%와 15% 비교 그림](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/left_turn.png)과 [통합 시험 화면](../../03_Firmware/tests/track_183/preview.png). 그림은 실측, 화면은 오프라인 예시다. 8,000 CPS는 입력 범위다.

**12/28 · [검증 68](../verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　[실측 원시 ADC](../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html), [PC 모의 화면](../../assets/logs/pcb_design/2026-12-22_first_board/monitor_c84/simulation.html), [과거 구동과 정지 비교](../../assets/logs/pcb_design/2026-12-22_first_board/drive_windows_c85/review.html)로 자료의 출처를 구분한다. C-88의 4,200개 값은 PC 검증 자료다.

**12/27 · [검증 67](../verification/67_RevA3_C69_2026-12-27_ko.md)**　[미기동 분석](../../assets/logs/pcb_design/2026-12-22_first_board/air_start_c66/README.md)과 [오른쪽 구동 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c68/monitor.html), [왼쪽 JSON](../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c69/README.md)을 함께 본다. 증상이 재현되지 않은 범위는 좌우 각 한 번이다.

## 12/24 · 실차 센서 기록을 읽는 순서

[장착 후 정지 기준](../../assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/README.md) → [재기동 전후 화면 재생](../../assets/logs/pcb_design/2026-12-22_first_board/air_recovery_c49b/monitor.html) → [판정과 한계](../verification/65_RevA3_C49_2026-12-24_ko.md). 모터 전원선을 분리한 정지 시험으로 표시한다.

## 12/23 · PCB 1호 실측 자료

[전압 전환과 직류 부하 비교](../verification/60_RevA3_Board1_C31_2026-12-23_ko.md) · [전류 방향을 바꾼 구간과 영점 복귀](../../assets/logs/pcb_design/2026-12-22_first_board/current_c31/README.md). 두 센서에 같은 직류를 흘려 부호와 표시 차이를 대조했다. 모터 PWM 측정과 전 범위 정확도는 후속이다.

## 12/21 · 실측 자료

공중 회전의 좌우 속력과 카펫 직진 변위를 비교할 수 있다. 지면 회전각이나 실물 자율주행 성공으로 해석하지 않는다.

[검증 59](../verification/59_Pivot_PI_2026-12-21_ko.md) · [실측 10건](../../assets/logs/sensor_design/2026-12-21_sensor_link_161/README.md) · [직진 영상 분석](../../assets/logs/sensor_design/2026-12-21_sensor_link_143/README.md)

이 폴더는 Tracked Mobile Robot 프로젝트를 포트폴리오 관점에서 정리하는 공간이다.

목적은 단순히 구현 목록을 나열하는 것이 아니라, 로봇 시스템 통합 엔지니어 관점에서 어떤 역량을 보여줄 수 있는지, 현재 프로젝트가 어떤 강점을 갖고 있는지, 앞으로 어떤 증거를 더 쌓아야 하는지를 추적하는 것이다.

## 문서 목록

| 문서 | 목적 |
| --- | --- |
| [`01_Robotics_System_Integration_Engineer_Strengths_ko.md`](01_Robotics_System_Integration_Engineer_Strengths_ko.md) | 로봇 시스템 통합 엔지니어 포트폴리오에서 강조할 수 있는 역량 요소 정리 |
| [`02_Tracked_Mobile_Robot_Portfolio_Strengths_and_Next_Additions_ko.md`](02_Tracked_Mobile_Robot_Portfolio_Strengths_and_Next_Additions_ko.md) | 현재 Tracked Mobile Robot 프로젝트의 포트폴리오 강점과 추가 보강 항목 정리 |
| [`03_Engineering_Basis_and_Standards_Traceability_ko.md`](03_Engineering_Basis_and_Standards_Traceability_ko.md) | 계획·설계·구현·검증에 사용한 공학적 근거 ID, 적용 수준, 표준 주장 경계와 요구사항 연결 정본 |
| [GitHub 프로필·TIL·TMR README 수정안](04_GitHub_to_TMR_README_Proposal_2026-11-25_ko.md) | 직무 포지셔닝, 첫 화면 문안과 근거 링크 |

## 사용 방식

- README를 작성하거나 수정할 때 이 문서의 표현을 가져간다.
- 면접 답변을 준비할 때 `내가 맡은 범위 -> 구현 방식 -> 검증 -> 한계/개선` 순서로 재구성한다.
- 새로운 실험 증거가 생기면 두 번째 문서의 `추가하면 좋은 것` 항목을 완료 상태로 업데이트한다.
- 새 요구사항이나 주요 설계 결정을 추가할 때 세 번째 문서의 Basis ID와 적용 수준을 함께 연결한다.
