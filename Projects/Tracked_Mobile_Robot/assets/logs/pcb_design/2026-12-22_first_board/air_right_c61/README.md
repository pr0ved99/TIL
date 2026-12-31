# C-61 · 공중 오른쪽 9% 전진 후 정지 확인 중 reverse

2026-12-26 KST · STM32 C-55 기준 `962a00a6` · ESP32 C-48 기준 `e60d9b2f` · 기존 설치 유지

**오른쪽만 전진했고 PWM 9% 출력은 5초를 채웠다. 자동 시험은 출력 종료 53ms 뒤 정지 확인 단계에서 중단됐다.** 사용자가 오른쪽만 실제 전진한 것과 양쪽 정지·전원 분리·소등을 확인했다. 눈으로 본 되돌림 여부는 별도 보고가 없었다.

[직전 C-60](../air_after_c60/README.md)에서 만능기판 엔코더 플러그를 교환한 뒤 왼쪽 구동에 TIM3과 J3가 대응했다. 같은 배선에서 새로 기동해 오른쪽만 한 번 시험했다. 이번에는 TIM5와 J4가 반응했고 반대쪽 엔코더는 정지 확인까지 0이었다. 양쪽 단독 전진의 채널 대응이 확인됐다. C-60에서 오른쪽 출력을 시작하지 못했던 `link_not_ready`는 이번에 발생하지 않았다.

## 구동과 정지를 구분한 근거

[USB 원본](usb/raw.bin)에서 두 번째 STM32 기동에 속하는 시험 종료 기록은 한 건이다.

```text
AIR48,base=3071964129,tag=MXURF090050167,phase=6,on=47729,off=52729,end=52782,reason=reverse,pub=525,dma=525,ndtr=742,sync=33
```

[시점별 CSV](timeline.csv)의 기준은 두 번째 STM32 기동 후 경과 시간이다. USB의 ENC 시각, ESP32가 전달한 엔코더 표본 시각과 상태 시각, 전류 블록 종료 시각을 각각 유지했다. 비어 있는 값은 보간하지 않았다.

| PWM 종료 기준 | 출처 | 관측 |
|---:|---|---|
| −5,000ms | AIR48 | 오른쪽 출력 시작. Wi-Fi에서 왼쪽 0‰·오른쪽 90‰를 34회 수신 |
| −45ms | USB ENC | 오른쪽 +2,190 |
| 0ms | AIR48 | 52,729ms에 양쪽 PWM 정지 후 관성 구간 진입 |
| +53ms | AIR48 | `A48_COAST`에서 `reverse`. 당시의 이전·현재 카운트와 속도는 저장되지 않음 |
| +66ms | USB ENC | 오른쪽 +2,219 |
| +81ms | 브라우저 proof47 | STOP 회신 수신 |
| +103ms | ESP32 경유 엔코더 | 오른쪽 +2,218. +105ms 상태의 오른쪽 속도는 +480 CPS |
| +166ms | USB ENC | 오른쪽 +2,218 유지 |
| +305 / +405ms | 브라우저 proof47 | 100ms 간격의 정지 확인 두 건. +405ms 상태에서도 양쪽 출력·속도 0 |

출력 직전 50ms에 오른쪽 누계는 0이었다. 시작 후 50·150·250·350·450ms에 +9·+44·+79·+111·+146으로 증가했다. 수신된 출력 중 최고 속도는 510 CPS였다. 시작 2.2초 전부터 0.2초 전까지 20개 블록으로 각 전류 채널의 영점을 구했다. 5초 안에 온전히 포함되는 100ms 블록 49개의 평균을 [Pololu #5241 공칭 감도 44mV/A](https://www.pololu.com/product/5241)로 환산하면 오른쪽 J4 약 +0.235A, 왼쪽 J3 약 −0.003A다. 이 값으로 순간 피크 전류는 알 수 없다.

## 화면과 STM32의 중단 사유

- [STM32 엔코더 처리](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L284-L320)는 약 5ms마다 누계를 갱신하고 100ms 속도 창을 쓴다. [시험 판정](https://github.com/pr0ved99/TIL/blob/f591db293322352f0f8936d6acd09cbed63c0cbe/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L148-L211)은 구동 중과 출력 종료 이후 모두 직전보다 카운트가 줄거나 속도가 음수면 `reverse`를 반환한다. **+2,219 → +2,218 감소를 관측한 두 표본은 모두 중단 이후다.** 실제 판정 순간의 감소량, 속도 부호, 기계적 되돌림과 엔코더 신호 변동 여부는 이 기록만으로 확정할 수 없다.
- [STM32 중단 처리](https://github.com/pr0ved99/TIL/blob/f591db293322352f0f8936d6acd09cbed63c0cbe/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L28-L48)가 시험을 종료하면 [보드 확인 메시지 송신](../../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L385-L399)이 다시 가능하다. [ESP32 수신 처리](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2471-L2483)는 이전 시험의 정지 처리 전에 새 확인 메시지를 받으면 `new_offer`로 중단한다. [브라우저 JSON](TMR_C48_1798291732882.json)은 회신 47회, `LINK_ABORTED`, ‘중단 · 정지 확인 · new_offer’, STOP 번호 3071968224, 정지 증명 3단계를 남겼다. 두 보드 사이의 UART 원문은 따로 수집하지 않았다.
- [PC 재현](../../../../../03_Firmware/tests/air_drive_c48/test_c61.py)에서 PWM 종료 후 53ms에 오른쪽 누계를 한 카운트 줄이면 두 사유와 중단 후 정지 확인이 재현됐다. 같은 시점에 누계가 그대로이거나 한 카운트 증가하면 정상 완료됐다. 합성한 −1은 재현 조건이다.

## 원본과 한계

[수신 시각](usb/rx.time)과 [읽기 단위별 시각](usb/reads.time.gz)을 포함한 USB 재생 결과는 2,935행이다. 마지막 22시 31분 37초 연결 종료 시 미완성 ENC 1줄이 남았다. 완전한 행에서 추가 경고는 없었다. [Wi-Fi 상태](usb/status.jsonl)는 1,876건이다. [HTTP 조회 실패 18건](usb/wifi.log)은 모두 22시 28분 40초의 브라우저 시험 시작 전이다.

PWM 종료 직후에도 J7·J8은 각각 약 12.48V였다. 22시 30분 18초에 양쪽 저전압으로 복귀했다. 마지막 상태는 S0 잠금과 좌우 출력·속도 0이었다. 출력 종료 약 15.3초 뒤 전압 하강 중 USB 누계가 왼쪽 −1, 오른쪽 +2,219로 변한 표본은 시험 중단과 분리했다.

다음은 PC에서 구동 중 역전 보호와 출력 종료 후 정지 확인을 나눠 검토하는 일이다. 실제 판정 순간의 이전·현재 카운트와 속도를 기록할 방법을 먼저 검토한다. 이 시험을 근거로 허용 오차를 설정하지 않았다. 펌웨어·듀티·필터·배선 변경과 추가 실물 시험은 없었다.

## 오프라인 검증

이 폴더에서 [원본 6개 체크섬](SHA256SUMS)은 `sha256sum --check SHA256SUMS`, [판독과 CSV 대조](verify.py)는 `python3 -B verify.py`로 확인한다. CSV 재생성은 `python3 -B verify.py --write`로 한다. 프로젝트 폴더에서 아래 PC 검사 10건이 통과했다.

```sh
cd 03_Firmware/tests/air_drive_c48
python3 -B -m pytest -p no:cacheprovider -q test_c48.py::test_forward test_c56.py test_c60.py test_c61.py
```
