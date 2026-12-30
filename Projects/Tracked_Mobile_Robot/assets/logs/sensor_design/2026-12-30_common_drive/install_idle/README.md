# DV1 두 보드 설치 후 대기 상태 대조

2026-12-30 KST · [구현과 PC 검증](../../../../../03_Firmware/tests/common_drive/drive_runtime.md) · [두 보드 빌드와 화면 지문](artifacts.json) · [상태 원본](status.jsonl) · [두 연결의 수신 내용](views.jsonl)

**사용자가 두 보드 빌드와 STM32 Run, ESP32 Flash 성공을 보고했다.** 소스는 `249fbff8`, PC 어댑터는 `a91322f0`이다. 사용자가 설치한 뒤 소스를 커밋했다. 빌드 산출물의 내장 Git 번호와 이 커밋이 같다고 가정하지 않는다.

## 확인한 근거

| 대상 | 관측 |
|---|---|
| STM32 | 22시 31분 Debug ELF에 dv_open, dv_set, dv_applied, dv_observe_stop과 drive_format_feedback이 있었다. UART 오브젝트의 의존 파일에서 drive_runtime.inc와 공통 수신 헤더를 확인했다. |
| ESP32 | 22시 32분 ELF에서 drive_input_locked, drive_exchange_locked, drive_feedback_line, ws_ros_receive를 확인했다. Ninja 의존 정보에 입력·회신·상태와 화면 소스가 있었다. |
| 빌드 설정 | STM32 Debug와 ESP32의 wifi_link_main.c 모두 TMR_TRACK183_ENABLED=1, TMR_AIR48_ENABLED=0이다. 작업공간의 임시 빌드 옵션 및 기존 생성물은 소스 커밋에서 제외했다. |
| 실제 HTTP 응답 | ESP32 루트 화면 46,863바이트 전체가 ESP32 BIN의 84,312바이트 위치부터 일치했다. ELF에서도 동일했다. |
| 상태 100건 | 22시 35분 53.479초~36분 08.271초에 GET /api/status로 읽었다. ESP 기동 3555739928, STM 기동 611635278, TEL 누계 367~515로 매번 증가했다. |
| 보드 상태 | 전부 TRK183, MATCH, ESTOP_ACTIVE, BOTH_LOW였다. J7은 14,354~19,357 µV, J8은 10,707~15,180 µV였다. 좌우 PWM·CPS·카운트, err, drop은 모두 0이고 encoder_arm_valid는 거짓이었다. |
| 연결 두 개 | 22시 36분 19.309초~20.729초에 /ws와 /ws/ros2를 순서대로 열었다. 각각 HELLO만 한 번 전송했다. 각 경로의 pv_state 12건은 모두 fresh, WAIT, owner 0, ticket 0이고 k44 표는 없었다. 추가 상태 24건도 같은 기동과 정지 신호였고 마지막 명령 번호는 452723896으로 유지됐다. |
| 화면 | HTTP로 받은 원문을 PC Chrome에서 실행하고 네트워크 소켓을 모의 객체로 바꿔 /ws 수신 순서 그대로 재생했다. 12개 상태 모두 준비 잠금, 준비 버튼 비활성, ready() 거짓이었다. |

## 판정 범위

두 연결의 **대기 상태와 입력 잠금**을 확인했다. 소켓의 출처별 연결은 순차로 관측했다. 제어 시작, SET, END, ROS 2 노드 실행, 스위치 조작, 모터 구동은 하지 않았다. 저전압 표시는 물리적인 전원선 분리 여부를 증명하지 않는다.

기존 MATCH는 두 보드의 기동 대조 결과다. 현재 펌웨어는 입력 표를 제공할 수 있는 조건에서 DV1 지원을 화면에 알린다. 잠금 상태로 관측한 프레임에는 이 값이 없었다. STM32 플래시 전체를 읽어 비교하지 않았고, 실제 DV1 승인·주행·종료와 두 주체 간 제어권 이전도 남아 있다.
