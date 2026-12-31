# 범용 주행 2단계 · ESP32와 STM32의 UART 형식 제안

**3단계 반영**　[실제 수신과 회신 처리](../../../03_Firmware/tests/common_drive/drive_runtime.md)를 두 보드에 작성하고 PC에서 대조했다. 아래는 2단계 당시의 제안과 판단이다. 두 보드 설치 후 [설치 후 대기 상태](../../../assets/logs/sensor_design/2026-12-30_common_drive/install_idle/README.md)를 확인했다. 이후 [카펫 PI 5차](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_05/README.md)에서 실물 회신을 확인했다. 아래 전달 시간 계산에는 [후속 STM32 소스 변경](../../../03_Firmware/tests/common_drive/drive_ack_clock.md)을 반영했다.

**12월 30일 · [BEGIN 입력 안내](../../../03_Firmware/tests/common_drive/begin.md#새-헤더-전체) · [SET 입력 안내](../../../03_Firmware/tests/common_drive/set.md#새-헤더-전체) · [END 입력 안내](../../../03_Firmware/tests/common_drive/end.md#새-헤더-전체) · [FEEDBACK 입력 안내](../../../03_Firmware/tests/common_drive/feedback_wire.md#새-헤더-전체)**　공통 PI 경로에 `DV1`이라는 식별자를 붙이고 기존 TRK183의 수동 PWM·P에는 `TX1`을 유지하는 안이다. 2단계 당시 설치판은 이 형식을 처리하지 않았다.

## 한 쌍이 지나가는 과정

[도착 기록의 두 번째 목표](../../../assets/logs/sensor_design/2026-12-30_common_drive/targets.csv#L3)는 **왼쪽 492, 오른쪽 500 CPS**다. 이전 [브라우저의 encode()](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L153-L161)는 속도를 10으로 나눠 보내고 [STM32가 쓰는 trk_decode()](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L101-L120)는 10을 곱한다. V·W 형식에서 492와 가장 가까운 값은 490이다. [ESP32는 목표 갱신에 시험 설정 문자열 전체](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L631-L653)를 실어 보낸다.

제안한 형식에서는 처음에 PI 설정을 한 번 보낸다. 다음 줄부터는 좌우 목표를 1 CPS 단위로 함께 갱신한다. 예시에서 원본이 생긴 뒤 33 ms가 지나 167 ms가 남았다. 아래는 `SET` 한 줄이다. 마지막 줄바꿈도 전송한다.

```text
SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249
```

| 읽는 순서 | 예시의 의미 |
|---|---|
| `SET,DV1,R` | 목표 갱신, 형식 버전 1, ROS 2가 제어 중이다. 브라우저는 `B`다. |
| `0000000B,00000016,00000001` | ESP32 기동 번호 11, STM32 기동 번호 22, 세션 1이다. |
| `00000066,00000002` | UART 전송 번호는 102, 원본 목표 순번은 2다. 다음 기록은 전송 103에 목표 4를 실을 수 있다. |
| `167,+0492,+0500` | 보낼 때 남은 ms와 좌우 절대 목표 CPS다. 예시에서는 PC에서 ESP32까지의 추가 지연을 0으로 가정했다. |
| `00000002,061` | 직전 요청의 접수 회신 번호 2와 그 회신 후 ESP32 안에서 경과했다고 보장할 수 있는 61 ms다. 아래 시간 계산용 가정이다. |
| `E249` | 이 줄의 CRC다. |

## 네 가지 메시지

공통 앞부분은 `종류,DV1,주체,ESP기동,STM기동,세션,전송번호`다. 아래 표의 내용을 이어 붙이고 `,CRC`와 LF로 끝낸다. 기동 번호·세션·전송 번호·목표 순번·회신 번호·offer는 대문자 16진수 8자리, CRC는 4자리다. 나머지 수치는 10진수로 왼쪽을 0으로 채운다. C 구조체 정렬과 enum 크기에 의존하지 않는다.

| 방향 | 종류 | 공통 앞부분 뒤에 붙일 내용 | 최대 바이트 | 선로 시간 |
|---|---|---|---:|---:|
| ESP → STM | `BEGIN` | offer, 환경, 모드, 왼쪽 설정 5개, 오른쪽 설정 5개, 기동 ms, 제한 초, 적분 음·양 한계 | 121 | 10.503 ms |
| ESP → STM | `SET` | 목표 순번, 남은 ms, 좌 CPS, 우 CPS, 직전 접수 회신 번호, ESP 경과 하한 ms | 89 | 7.726 ms |
| ESP → STM | `END` | 종료 사유 | 63 | 5.469 ms |
| STM → ESP | `FEEDBACK` | 회신 구분, 요청 CRC, 회신 번호, 접수 순번, 적용 순번, 상태, 종료 사유 | 116 | 10.069 ms |

- **BEGIN**　[기존 준비 조건과 유효한 보드 대조](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L495-L544)를 통과한 새 세션에만 허용한다. 환경은 공중 `A` 또는 지면 `G`, 모드는 PI `I`다. [각 축의 기동‰, 상한‰, Kp×1000, Ki×1000, FF‰](../../../03_Firmware/tests/common_drive/start_config.md#값을-읽는-법)는 각각 세 자리다. FF 자동은 `AUT`, 직접 지정 0은 `000`이다. 기동 시간은 세 자리, 제한 초는 두 자리다. 적분 한계는 `AUT,AUT` 또는 세 자리 크기 두 개다. 기존 PI 설정 범위를 유지한다. 시작 시 목표와 출력은 0이며 첫 유효 목표를 200 ms 안에 받아야 한다. 같은 세션의 재설정은 거부한다.
- **SET**　남은 시간은 `001`~`200`, 경과 하한은 `000`~`199`다. 각 목표는 부호와 네 자리 숫자로 최대 ±8,000 CPS까지 표현한다. `+0000`은 그 축 정지 요청이며 `-0000`은 거부한다. 허용 속도와 실제 보호 기준은 별도로 적용한다. 양쪽 0은 적분과 대기 목표를 지우고 출력을 끈다. 유효한 세션은 유지한다. 방향 전환에는 정지 확인이 필요하다.
- **END**　조작 해제 `RELEASE`, 취소 `CANCEL`, 완료 `COMPLETE`를 구분한다. ESP32가 입력 유실을 감지하면 `SOURCE_LOST`를 보낼 수 있도록 제안한다. 목표 순번과 남은 시간은 필요 없다. 명령권을 회수하고 대기 중인 목표와 적분을 지운다. 진행 중인 요청의 회신을 기다리며 차단을 늦추지 않는다. 전송 중단이나 순서 불일치 때도 [기존 CAN·LF](../../../03_Firmware/esp32_wifi_link/main/wifi_control_executor.h#L7-L14)와 독립 DISARM 경로를 유지한다.
- **FEEDBACK**　요청마다 즉시 한 번 보내는 `A`와 이후 상태가 바뀌면 보내는 `E`를 구분한다. `A`는 요청 처리 결과이고 `E`는 추가 요청이 없어도 전송한다. 전송 번호와 요청 CRC는 처리한 요청에서 가져온다. 회신 번호는 세션에서 1부터 증가한다. 접수·적용 순번은 해당 목표가 없을 때 0이며 적용 순번은 접수 순번을 넘을 수 없다. 상태는 `NONE`, `ACCEPTED`, `APPLIED`, `OUTPUT_OFF`, `STOPPED`다. 사유는 `NONE`, END의 네 사유, `TIME_LIMIT`, `TARGET_EXPIRED`, `UART_TIMEOUT`, `ESTOP`, `FAULT` 중 하나다. 실제 CPS·PWM·엔코더 값은 기존 상태 기록에 유지한다.

아래는 같은 시작 설정을 양쪽에 주고, 위의 목표 2를 적용하기 전에 취소하는 예시다. 중간의 첫 두 SET과 회신은 생략했다. 기동·세션·offer·전송 및 회신 번호는 예시용이다. 2-4 재생처럼 제한 초는 `00`이다.

```text
BEGIN,DV1,R,0000000B,00000016,00000001,00000064,00000001,G,I,150,180,100,200,150,150,180,100,200,150,250,00,AUT,AUT,B3B8
END,DV1,R,0000000B,00000016,00000001,00000067,CANCEL,10E7
FEEDBACK,DV1,R,0000000B,00000016,00000001,00000067,A,10E7,00000005,00000002,00000001,OUTPUT_OFF,CANCEL,B62D
FEEDBACK,DV1,R,0000000B,00000016,00000001,00000067,E,10E7,00000006,00000002,00000001,STOPPED,CANCEL,9121
```

STM32가 목표 2까지 받았고 실제 제어에 사용한 마지막 목표는 1이다. 출력이 꺼지면 먼저 `OUTPUT_OFF`를 보낸다. 이후 정지를 확인하면 같은 종료 요청에 대해 `STOPPED`를 보낸다. [ESP32의 두 정지 표본 대조](../../../03_Firmware/esp32_wifi_link/main/bench/link44.inc#L484-L518)도 유지한다. 회신이 없거나 세션이 다르면 정지 미확인으로 남긴다. `STOPPED,NONE`은 일시 정지다. 종료 사유가 있고 양쪽 정지가 확인돼야 기존 준비 절차를 거쳐 다음 제어권을 부여할 수 있다.

## 전달 시간을 반영하는 방법

**200 ms는 원본 한 건에 주어진 전체 시간이다.** [기존 300 ms UART 감시와 20 ms 처리 검사](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L147-L151)는 독립적으로 유지한다. 새 목표를 검사하기 전 현재 세션 기한을 먼저 확인한다. 만료 시 후속 목표를 거부하고, 입력이 없는 동안에도 만료를 감시한다.

ESP32가 직전 접수 회신을 받은 뒤 다음 목표를 보낼 때까지 기다리는 시간을 전부 UART 지연에 포함하면 약 80 ms의 갱신 간격까지 두 번 차감할 수 있다. 그래서 **직전 회신을 기준점으로 삼는 방법**을 제안한다.

1. STM32는 직접 회신 `A`에 대해 UART 송신을 요청하기 직전 시각을 읽고, HAL이 송신을 승인했을 때만 회신 번호와 그 시각을 함께 보관한다. 첫 SET은 BEGIN의 회신을 기준으로 삼는다. 상태 알림 `E`는 기준점을 바꾸지 않는다.
2. ESP32는 그 회신 전체를 받은 뒤 다음 SET의 잔여 시간을 계산하는 시점까지의 **경과 하한**을 함께 보낸다. 잔여 시간에서 원본 생성 이후의 전송·대기는 이미 차감한다. 상위 입력에서 ESP32까지의 전달 지연도 포함해야 한다.
3. STM32는 같은 기준점부터 SET 판정까지 **자체 시계로 잰 경과 상한**에서 ESP32 경과 하한만 뺀다. 이 차이에 직전 회신의 전송 시간도 들어 있어 이번 SET의 지연을 보수적으로 계산한다. 예를 들어 상한 82 ms, 하한 61 ms라면 21 ms를 빼고 `167 − 21 = 146 ms`만 허용한다.
4. 각 시계의 분해능과 오차를 반영해 상한은 올리고 하한은 내린다. ESP 하한만 불확실하면 0으로 둔다. 기준점 불일치·경과 역전·상한 불명·잔여 시간 소진 시 해당 입력으로 기한을 연장하지 않는다. 만료된 세션은 다시 열지 않는다.

[기존 334구간 중 가장 좁은 간격](common_drive.md#2-2-목표-유효시간-검토)은 취소 기록의 113번→115번이다. 기존 기한까지 68 ms가 남았고 추가 지연이 68 ms에 이르면 만료된다. 이 숫자는 저장 기록에서 나온 경계다. 실물에서 허용할 고정 지연값으로 쓰지 않는다.

## 현재 버퍼와 호환 범위

- [STM32 USART1](../../../03_Firmware/stm32_uart_mvp/Core/Src/usart.c#L42-L48)과 [ESP32 UART](../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L993-L1003)는 115200 bps, 8N1이다. LF를 포함한 바이트 수에 10을 곱하고 115200으로 나눠 초를 계산했다. [128바이트 버퍼](../../../03_Firmware/shared/link44.h#L17-L51)에서 끝의 NUL 한 자리를 남긴다. 가장 긴 줄은 121바이트다. SET 한 줄과 가장 긴 회신 한 줄을 순서대로 보내는 데 드는 선로 시간은 약 17.8 ms다. 큐·다른 통신·실행 지연은 별도다.
- [기존 CRC 계산](https://github.com/pr0ved99/TIL/blob/45e0feed348a4a6b832349ce5d821e59d9f35251/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L22-L31)을 종류 첫 글자부터 마지막 데이터 글자까지 적용한다. CRC 앞의 쉼표와 CRC, LF는 계산에서 뺀다. ASCII만 쓰고 공백·CR·여분 필드·잘린 줄·잘못된 CRC는 거부한다. CRC는 전송 오류를 찾는 용도다.
- [기존 전송 번호](../../../03_Firmware/shared/link44.h#L17-L51)는 예약된 범위에서 한 칸씩 증가하고 마지막 `base + 4095`는 DISARM용으로 남긴다. 목표 순번은 같은 세션에서 이전보다 크면 된다. 번호를 소진하면 새 세션이 필요하다. 중복이나 다른 세션의 요청·회신은 권한 또는 목표 기한을 갱신하지 않는다. 다음 SET은 직전 요청에 맞는 `A`를 확인한 뒤 가장 최신 목표로 만든다. 종료는 우선 처리한다.
- **선택 이유**　기존 TX1의 38자 설정 안에 필드를 더 압축하면 이미 쓰는 브라우저와 파서가 함께 바뀐다. 별도 버전을 사용하면 새 PI 메시지를 로그에서 직접 읽을 수 있다. 대신 양쪽에 새 해석기가 필요하다. 2단계 당시 설치판은 DV1을 처리할 수 없었다. 현재 [STM32 분기](../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2413-L2419)는 DV1을 별도로 처리한다. 준비 절차에서 양쪽 지원 여부·세션·기동 번호·offer·허용 설정을 대조하고, 형식이 다르면 구동을 열지 않는다.

## PC에서 확인한 범위

프로젝트 루트에서 `python3 05_ROS2_Integration/bench/nav2_first_goal/drive_wire.py`를 실행한다. [계산 코드](drive_wire.py)는 저장된 337쌍을 두 주체별로 SET으로 만들고 다시 읽어 목표·순번·남은 시간 등을 대조했다. 각 337쌍과 경계 예시 5쌍이 일치했고 잘못된 줄 11개를 거부했다. 회신 번호와 경과 하한은 모의 값이다. 이 계산 코드에서 BEGIN·END·FEEDBACK은 길이와 예시 CRC만 계산한다. 아래 C 검사는 각 형식을 따로 대조한다.

**BEGIN 저장본 확인**　[PC 검사](../../../03_Firmware/tests/common_drive/check_begin.py)에서 [저장한 C 함수](../../../03_Firmware/shared/drive_begin.h#L49-L80)가 만든 BEGIN 3건이 Python 기준값과 CRC까지 일치했다. 첫 전송 번호에 `base`를 쓰고 양쪽 PI 설정을 모두 지정한다. 실제 번호 예약·준비 절차, 상위 전송의 지연 상한, 보드별 시계 오차와 정지 회신 시점은 아직 검증하지 않았다.

**SET 저장본 확인**　[PC 검사](../../../03_Firmware/tests/common_drive/check_set.py)에서 [저장한 C 함수](../../../03_Firmware/shared/drive_set.h#L21-L53)로 두 주체별 목표 337쌍과 별도 7건을 변환했다. 89바이트씩 681줄이 Python 기준값과 일치했다. 순번과 시간을 입력받아 문자열을 만드는 범위다. 실제 회신 대조와 전달 시간 계산은 송수신부에서 연결할 예정이다.

**END 저장본 확인**　[종료 요청 함수](../../../03_Firmware/shared/drive_end.h#L13-L45)를 [PC 검사기](../../../03_Firmware/tests/common_drive/check_end.py)로 확인했다. 두 주체와 네 가지 종료 사유, 첫 SET 전 취소, 마지막 일반 번호를 포함한 10줄이 CRC까지 일치했다. END는 58~63바이트다. 번호를 발급하고 실제 종료를 처리하는 기능은 아직 연결하지 않았다.

**FEEDBACK 저장본 확인**　[회신 생성 함수](../../../03_Firmware/shared/drive_feedback_wire.h#L56-L86)를 [PC 검사기](../../../03_Firmware/tests/common_drive/check_feedback_wire.py)로 확인했다. 브라우저와 ROS 2 각각 접수 337건·적용 272건, 취소 대조의 모의 회신 각 2건과 별도 예시 15건을 합쳐 1,237줄을 비교했다. [세션 종료 요청](../../../03_Firmware/shared/drive_end.h#L25-L45)의 CRC `10E7`은 두 회신에서 유지됐고 각 회신의 CRC는 `B62D`, `9121`이었다. 실제 보드 수신과 정지 표본은 미확인이다.

**공통 처리 저장본 확인**　[공통 헤더](../../../03_Firmware/shared/drive_wire_common.h#L11-L32)에서 시작 번호, 전송 길이와 CRC를 처리한다. BEGIN·SET은 고정 길이를, END·FEEDBACK은 길이 상한을 검사한다. [변경 전후 비교](../../../03_Firmware/tests/common_drive/wire_common.md)에서 기본 C11과 `-fshort-enums` 각각 1,931줄·189,757바이트가 일치했다.

**수신 공통 검사 저장본 확인**　[SET 한 줄과 입력 코드](../../../03_Firmware/tests/common_drive/wire_rx.md)에서 LF를 포함한 원문 길이와 끝 문자, 본문 문자·필드 수, 종류·버전·주체, CRC를 순서대로 확인한다. [PC 검사기](../../../03_Firmware/tests/common_drive/check_wire_rx.py)로 [저장한 수신 함수](../../../03_Firmware/shared/drive_wire_rx.h#L25-L73)를 검사했다. 기본 C11과 짧은 enum에서 각각 송신 1,931줄의 종류·길이·CRC가 일치하고 잘못된 입력 835건을 거부했다. CRC가 맞아도 `+8001`처럼 범위를 벗어난 값은 이후 필드 해석 단계에서 따로 거부해야 한다. 보드의 UART 수신부에는 연결하지 않았다.

**SET 수신 저장본 확인**　[drive_decode_set()](../../../03_Firmware/shared/drive_set_rx.h#L45-L75)이 송신 시점의 잔여 시간과 ESP32 경과 하한, UART 전송 번호와 목표 순번을 각각 보존한다. [PC 검사](../../../03_Firmware/tests/common_drive/check_set_rx.py)에서 기존 681줄과 경계 2건을 복원하고 잘못된 입력 877건을 거부했다. 실제 세션 수락과 회신 대조는 남아 있다.

**BEGIN 수신 저장본 확인**　[drive_decode_begin()](../../../03_Firmware/shared/drive_begin_rx.h#L37-L74)이 세션, 좌우 PI 설정, 기동·제한 시간, 적분 한계와 CRC를 복원한다. [저장본 검사](../../../03_Firmware/tests/common_drive/check_begin_rx.py)에서 정상 11건의 재전송 결과가 원문과 일치했다. 잘못된 입력 198건 중 70건은 공통 검사를 통과한 뒤 필드 검사에서 거부됐다. 실제 세션을 열거나 출력하지 않는다.

**END 수신 저장본 확인**　[drive_decode_end()](../../../03_Firmware/shared/drive_end_rx.h#L15-L48)가 네 가지 종료 요청의 세션·사유·전송 번호와 CRC를 복원한다. [PC 검사](../../../03_Firmware/tests/common_drive/check_end_rx.py)에서 정상 10건을 읽고 오류 91건을 거부했다. 모의 취소 요청 103의 CRC `10E7`을 유지한 두 회신을 생성했다. 실제 명령권 회수와 정지 확인은 별도다.

**FEEDBACK 수신 저장본 확인**　[drive_decode_feedback()](../../../03_Firmware/shared/drive_feedback_rx.h#L39-L77)이 원래 요청의 번호·CRC와 회신 번호, 접수·적용 순번, 상태와 사유를 복원한다. [PC 검사](../../../03_Firmware/tests/common_drive/check_feedback_rx.py)에서 정상 1,237줄과 식별자 경계 1건을 복원하고 오류 160건을 거부했다. 복원에 성공해도 해당 요청에 대한 회신인지는 별도로 대조한다.

**SET 시간 판정 저장본 확인**　[drive_check_received_set()](../../../03_Firmware/shared/drive_set_timing.h#L30-L45)은 기존 세션의 만료를 먼저 확인하고 마지막 직접 회신 `A`와 일치하는 SET에서만 전달 시간을 차감한다. [PC 모의 검사](../../../03_Firmware/tests/common_drive/check_set_timing.py)에서 1,348건과 추가 지연 경계 네 가지가 일치했다. 위 예시의 167 ms는 146 ms로 줄었다. 실제 시계 오차와 통신 지연은 측정하지 않았다.

**회신 대조 저장본 확인**　[drive_match_feedback()](../../../03_Firmware/shared/drive_feedback_match.h#L20-L62)이 직접 회신 `A`를 대기 요청과, 후속 알림 `E`를 이전에 채택한 회신과 대조한다. [PC 모형](../../../03_Firmware/tests/common_drive/check_feedback_match.py)에서 1,228건을 재생하고 별도 44건 중 잘못된 회신 29건을 무시했다. 대기 요청·직접 회신 시각을 바꾸는 처리는 호출부가 맡는다.

**회신 기록 저장본 확인**　[drive_receive_feedback()](../../../03_Firmware/shared/drive_feedback_history.h#L18-L38)이 한 줄을 복원해 대조한 뒤 채택한 회신만 기록한다. [PC 검사](../../../03_Firmware/tests/common_drive/check_feedback_history.py)에서 1,228건 재생·별도 44건·취소 예시 9건을 확인했다. 모의 정지 알림 6번 수신 뒤에도 직접 회신 번호와 시각은 5번·1,000 ms였다.

**다음 SET 생성 저장본 확인**　[drive_format_next_set()](../../../03_Firmware/shared/drive_next_set.h#L9-L38)은 마지막 직접 회신 A의 번호와 수신 시각을 기준으로 다음 SET을 만든다. 최신 보고의 접수 순번으로 중복 목표를 걸러 내고, 새 목표의 남은 시간에서 송신 전 대기 시간의 상한을 뺀다. 회신 대기 중이거나 세션이 다르거나 기한이 소진되면 보내지 않는다. 호출부는 세션이 살아 있는지 먼저 확인해야 한다. [PC 통합 검사](../../../03_Firmware/tests/common_drive/stage2_check.md)에서 브라우저·ROS 2 각각 두 가지 지연 조건으로 337쌍을 재생했다. SET 1,348건의 원문과 STM32 쪽 잔여 시간이 일치했고 만료 경계 네 가지도 통과했다.
