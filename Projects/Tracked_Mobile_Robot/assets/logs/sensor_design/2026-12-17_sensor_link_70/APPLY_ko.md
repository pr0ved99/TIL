# SENSOR-LINK-70 교체 파일 안내

두 보드의 **공중 시험용 후보**다. PC에서 시험했다. MCU 빌드, 플래시, 실제 회전 및 Nav2 목표 주행 검증은 남아 있다. 적용은 사용자가 맡는다.

## 1. 원본 확인

ZIP을 프로젝트 밖의 빈 폴더에 풀어 둔다. 아래 명령은 파일을 읽기만 한다. 예시는 압축을 푼 위치를 ~/Downloads/TMR_70 으로 가정한다. APPLY_ko.md가 있는 폴더에 맞춰 경로를 바꾼다.

```bash
cd ~/workspace/github-repos/TIL/Projects/Tracked_Mobile_Robot
bundle="$HOME/Downloads/TMR_70"
sha256sum -c "$bundle/inputs.sha256"
git apply --check -p1 "$bundle/review.diff"
```

4개 모두 OK이고 두 번째 검사가 성공해야 준비 당시 원본과 맞는다. 기준은 당시 작업 폴더의 저장된 내용이다. 저장하지 않은 편집, 달라진 파일, 이미 존재하는 신규 파일이 있으면 먼저 차이를 검토한다. Git HEAD로 되돌리면 기존 작업도 사라질 수 있다. 현재 원본을 별도 백업한다.

## 2. 파일 단위로 비교하고 반영

replacement/ 아래의 03_Firmware/부터 프로젝트 안의 같은 상대 경로에 대응한다. 아래 여섯 파일만 다룬다. review.diff는 비교용이며 파일을 복사한 뒤 다시 적용하지 않는다.

| 구분 | 03_Firmware/ 아래 경로 | 담당 |
|---|---|---|
| 교체 | stm32_uart_mvp/Core/Src/main.c | encoder_speed_log_process에서 양쪽 측정 시각 전달 |
| 교체 | stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h | 시각 전달 함수 선언 |
| 교체 | stm32_uart_mvp/Core/Src/uart_mvp_protocol.c | 시험 선택, 회전 확인, 좌우 출력 적용과 보고 |
| 추가 | stm32_uart_mvp/Core/Inc/speed_controller.h | 목표, 제어 모드, 좌우 누적 오차 상태 |
| 추가 | stm32_uart_mvp/Core/Src/speed_controller.c | 기본 출력, P와 PI 계산, 출력 범위와 표본 검사 |
| 교체 | esp32_wifi_link/main/wifi_link_main.c | 시험 선택 화면과 두 보드의 응답 대조 |

폴더 전체를 교체하지 않는다. Wi-Fi 설정과 기존 프로젝트 파일은 그대로 둔다. 새 C 파일은 CubeIDE 프로젝트를 새로 고친 뒤 빌드 대상에 한 번만 들어가는지 확인한다. tests 아래 PC용 코드와 .inc 파일은 옮기지 않는다.

## 3. 반영본 확인

위 터미널의 같은 위치에서 아래 명령을 실행한다.

```bash
sha256sum -c "$bundle/outputs.sha256"
```

여섯 파일 모두 OK이면 검증한 후보와 바이트 단위로 동일하다. 줄바꿈도 검사한다. 이후 두 프로젝트의 빌드 결과를 별도로 확인한다. 두 보드는 새 속도 명령의 형식을 함께 사용하므로 한쪽만 적용한 상태에서 시험하지 않는다.

## 이번 변경의 범위

- 기본 메뉴는 기존 듀티 시험이다. 새 메뉴는 ‘속도 제어 비교 · 양쪽’이다. 전진 또는 후진 한 방향으로 두 궤도에 같은 목표 280, 300, 320 CPS 중 하나를 준다.
- OFF도 목표별 기본 출력을 낸다. P는 현재 오차, PI는 현재 오차와 누적 오차를 좌우 각각 반영한다. D항은 구현하지 않았다. 시험 도중 모드나 목표를 바꾸지 않는다.
- 세 방식 모두 70‰로 시작하고 두 궤도가 회전한 뒤 새 속도 표본에 맞춰 계산한다. 출발을 포함해 1초 한 단계이며 상한은 100‰(10%)다. 기존 정지 판정과 시간 제한을 유지한다.
- 측정 시각·제어 모드·보고 순번·출력이 맞지 않거나 한쪽 회전이 끊기면 정상 완료를 거부한다. 자동 재출발은 없다. 제어 방식 비교는 같은 방향과 목표에서 OFF와 P부터 확인하는 것을 권한다.
