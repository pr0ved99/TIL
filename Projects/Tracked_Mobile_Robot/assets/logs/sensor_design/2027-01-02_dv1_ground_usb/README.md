# DV1 · ROS 2 지면 거리 제한 변경 후 USB 단독 기동

2027-01-02 17:51:15.442~17:51:57.507 KST · **USB 단독 기동 확인 통과**. 사용자가 두 USB 연결, MATCH, 준비 잠금, 실제 정지를 확인했다. 모터 전원을 연결하거나 주행 명령을 보내지 않았다.

## 확인 조건

- [STM32 변경](../../../../03_Firmware/tests/common_drive/ros_ground_travel.md) `b89e224f` 적용 후 사용자가 Run을 완료했다. ESP32는 1월 1일 설치판이다. PC의 STM32 Debug ELF SHA-256은 [검증 72](../../../../docs/verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)에 기록한 `1b3ccea0f3eab6256761c0e423e94db49ec30449029a539dc49e3c195a4fac53`과 같다. 보드 플래시를 직접 읽어 대조하지 않았다.
- ST-LINK USB 수신과 ESP32의 `/api/status`, `/api/track183` 조회만 사용했다. [17차](../2027-01-02_common_drive/ros2_turn_17/README.md)와 비교해 ESP32 기동 번호가 613213093에서 2110901980으로, STM32는 174440949에서 2960856642로 바뀌었다. 관측 중 추가 변경은 없었다.

## 무엇을 확인했나

| 근거 | 결과 |
|---|---|
| ESP32 상태 응답 | 17:51:16.479~17:51:57.449의 274건 모두 TRK183 · MATCH · ESTOP_ACTIVE, 양쪽 저전압, 좌우 PWM·CPS 0. 마지막 STM32 표본의 경과 시간은 최대 103 ms |
| ESP32가 보관한 UART 이력 | 순번 1~1,668 연속. 상태 419건 중 WAIT 4건 → STARTUP 2건 → CHECK 2건 → MATCH 411건. 처음부터 끝까지 ESTOP_ACTIVE, 좌우 PWM·CPS·누적 카운트 0. 시험 결과 0건 |
| USB 전압 표본 | K1 418건. 최초 1건은 PENDING으로 사유가 BOTH_LOW였고, 이후 417건은 BOTH_LOW였다. J7 13.180~20.477 mV, J8 10.532~15.299 mV |
| USB 엔코더 | ENC 420건 모두 TIM3 32768, TIM5 2147483648로 변동 없음. 자체 검사 wrap·millirpm 통과 |
| 두 원본 대조 | USB와 ESP32 이력의 K1 418건과 자이로 416건이 각각 순서와 내용까지 일치했다. PC 통합 표의 PWM·CPS는 Wi-Fi 상태를 합친 값이라 중복 집계하지 않았다. |

17:51:16.093에 첫 상태 응답 전 HTTP 시간 초과가 한 번 기록됐다. STM32의 첫 LINK_ERR부터 마지막까지 42건 모두 `err=1`·`ore=1`·`lost=0`이었다. 오버런 카운터가 늘지 않았고 최초 발생 원인은 확인하지 못했다. 이 관측으로 변경한 2,100카운트 분기나 실제 주행 중 정지 거리를 판정할 수 없다.

## 원본 재생

[원본 ZIP](capture.zip)에 USB 수신 바이트와 시각, Wi-Fi 상태·이력 및 요청 오류를 보관했다. [판독 코드](review.py)는 ZIP의 SHA-256을 대조하고 두 PC 판독기로 로컬 파일만 재생한다. 프로젝트 루트에서 실행한다.

```sh
python3 -B assets/logs/sensor_design/2027-01-02_dv1_ground_usb/review.py
```

다음은 기존 전후진 기록에서 명령 속도와 실제 엔코더 속도, 출력 종료 뒤의 추가 카운트를 비교하고 실제 위치와 정지 거리 산출에 필요한 자료를 구분하는 일이다.
