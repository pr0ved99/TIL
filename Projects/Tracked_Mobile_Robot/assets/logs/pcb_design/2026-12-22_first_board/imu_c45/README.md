# C-45 · BNO085 기동 오류 재현과 STM32 빌드 대조

[변경한 함수·배선·기동 순서·검사 방법](../../../../../03_Firmware/tests/imu_c45/README.md) · [빌드 기록](build.json) · [이전 코드 재현](legacy.py)

## 이전 기동 실패의 범위

`2933bcb0`에서 STM32 main.c와 PC 시험용 HAL을 가져온 뒤 임시 폴더에서 실행했다. 구동 차단 상태로 PB1이 처음 500ms 동안 HIGH인 조건을 만들고, 채널 1 리셋 송신 한 번에 각각 다른 결과를 주었다. 그 직후 PB1을 LOW로 바꿔 주 루프를 1,200ms 더 실행했다. PC가 만든 입력이며 실제 센서의 파형은 측정하지 않았다.

| 모의 송신 결과 | 기존 USB 상태 | 이후 I²C 수신 시작 | 자이로 표본 |
|---|---|---:|---:|
| HAL_ERROR와 오류 비트 0x04 | reset_tx_fail | 0 | 0 |
| HAL_BUSY | reset_tx_fail | 0 | 0 |
| HAL_TIMEOUT | reset_tx_fail | 0 | 0 |

세 경우 모두 나중에 IMU가 준비돼도 STM32가 해당 기동에서 수신을 재개하지 않는 문제가 재현됐다. 과거 C-24·26·29·44 파일에는 세 경우를 가를 HAL 상태가 없다. [원본 네 파일 판독기](../../../../../03_Firmware/tests/imu_c45/audit.py)는 원본을 변경하지 않는다.

## 적용본과 확인 방법

- STM32 `d39dc7c6`에서 PC4를 써서 IMU를 초기화하고 PB1이 준비된 뒤 새 광고·리셋 완료·초기화 성공을 확인한다. 구동을 차단한 채 기동 시에만 최대 두 번 시도한다.
- 사용자가 STM32 빌드 성공을 보고했다. main.c보다 main.o가 최신이고 그 뒤 ELF가 생성됐다. ELF와 main.o에 `IMU_START,v=45`가 있고 `reset_tx_fail`과 `IMU_RECOVERY,`는 없었다. ELF 심벌에서 IMU 초기화, 자이로 수신, K1·정지 처리를 확인했고 HAL_TIM_PWM_Start는 링크되지 않았다. ESP32는 기존 C-44.1 유지다.
- 기존 PC 검사 654건과 신규 58건을 통과했다. [신규 검사](../../../../../03_Firmware/tests/imu_c45/test_c45.py)는 모의 핀·패킷과 실제 저장된 STM32 루프를 함께 사용한다. 위 세 가지 이전 코드 재현은 이 숫자에 포함하지 않았다.
- PC 재현은 빌드나 보드 기동을 대신하지 않는다. 실물은 STM32만 Run으로 다시 시작했을 때와 두 보드를 USB로 함께 켰을 때를 구분해 판정한다.

프로젝트 폴더에서 기존 Git 이력과 C-45 검사 파일을 사용한다.

```sh
python3 -B assets/logs/pcb_design/2026-12-22_first_board/imu_c45/legacy.py
python3 -B 03_Firmware/tests/imu_c45/audit.py
python3 -B 03_Firmware/tests/imu_c45/check.py
```

## 실물 확인 대기

[12시 04분 01초부터 300초 동안의 기록기 대기 결과](wait.log)에서 ST-LINK USB가 열리지 않았다. C-45 USB 원본은 생성되지 않았다. 이 구간으로 실제 다운로드 여부나 IMU 전기적 동작을 판단할 수 없다. 마지막으로 확인한 장착판은 C-44 STM32와 C-44.1 ESP32다. 재개할 때 이미 수행한 절차를 먼저 구분하고, USB를 연결하기 전에 읽기 전용 기록기를 준비한다.
