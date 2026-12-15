# SENSOR-LINK-54 · 첫 회전 탐색의 PC 검사

[검증 56과 8회 실물 계획](../../../../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [검사 실행 방법](../../../../03_Firmware/tests/duty_bench_candidate/README.md) · [판정 그림](../../../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

**두 보드에는 53회차가 설치돼 있다.** 54회차의 모터 구동 자료는 아직 없다.

| 근거 | 내용 |
|---|---|
| [수정 전 수신](before_usb.jsonl) | 기존 USB 전원 상태에서만 읽은 약 2초. TEL 34행, STM 시각 21개, ESTOP_ACTIVE와 양쪽 PWM·CPS 0. 화면 WAIT 33행. 이후 사용자가 허브를 분리하고 보드 소등과 정지를 확인했다. |
| [기존 동작 재현](before.txt) | 가상 엔코더 고정, 좌우 각각 UP과 RESTART에서 −40‰ → 0. 498~500 ms. 수정 전 비교 4건은 아래 합계에서 제외했다. |
| [후진 탐색과 전진 양쪽 비교](seek.txt) | 신규 32건. 계획 거부 3묶음, 가상 브라우저와 두 보드 간의 시나리오 29건. 61단계 전부 미출발, 마지막에만 회전, 출발 성공 사이의 미출발, 회전 중 멎음, 한 카운트 변화, 잘못된 응답과 정지 조건 포함. |
| [기존 구동과 중단](verify.txt) | 65건. 호스트에서 실제 C 소스와 모의 타이머·UART·엔코더, 격리된 브라우저 사용. |
| [준비](ready.txt) · [수신 지연](state_gap.txt) · [다음 화면](next_screen.txt) | 11 + 5 + 9건 |
| [종료 화면](finish.txt) · [왕복 순서](finish_pair.txt) · [종료 응답](finish_board.txt) | 28 + 4 + 5건 |
| [선택 대조](target.txt) · [이전 정지 이력 재생](stop_replay.txt) | 8 + 2건. 53회차 02·03 기록으로 화면 분기를 재현했다. |

수정 후 32 + 137 = **169건이 예상과 일치**했다. 중단이나 정지 미확인을 기대한 결함 주입도 포함한다. 출력의 PASS는 모든 단계가 회전했다는 뜻으로 해석하지 않는다. 예를 들어 seek_retry는 61단계 중 58회 회전, 3회 미출발이다. seek_none은 61개를 기록하고 no_start로 끝난다.

[소스 지문](sources.sha256)은 프로젝트 최상위에서 확인한다. [자료 지문](evidence.sha256)은 이 폴더에서 확인한다. 실물 빌드와 전기적 측정은 하지 않았다.
