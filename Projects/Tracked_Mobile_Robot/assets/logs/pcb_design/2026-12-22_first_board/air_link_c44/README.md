# C-44 두 보드 빌드 대조 · 2026-12-24

사용자가 STM32와 ESP32 빌드 완료를 알렸다. [함수별 안내서](../../../../../03_Firmware/tests/air_link_c44/README.md) 22구간과 [9개 파일의 변경 후 해시](../../../../../03_Firmware/tests/air_link_c44/hashes.txt)를 커밋 `b5c387a6`과 대조했다. [산출물 기록](build.json)에 크기, 생성 시각, SHA-256 및 확인한 함수명을 남겼다.

| 대상 | 사용자 빌드 결과와 확인 근거 |
|---|---|
| STM32 | 11시 21분 04초 KST의 `03_Firmware/stm32_uart_mvp/Debug/stm32_uart_mvp.elf`. 의존 파일과 오브젝트 시각, DS1 처리 및 DISARM 함수, 구동 차단 표식을 확인했다. ELF 심벌에 `HAL_TIM_PWM_Start`가 없었다. |
| ESP32 | 11시 21분 27초 KST의 `~/.cache/tmr/esp32_wifi_link/build` 아래 ELF와 BIN. Ninja 의존 관계와 오브젝트 시각, 진단 회신과 정지 처리 함수를 확인했다. BIN 안의 ELF 해시와 이미지 끝의 검증값이 맞았다. |
| 화면 | BIN에서 추출한 49,712바이트가 PC가 렌더링한 HTML과 일치했다. Chromium에서 이 HTML과 모의 전송을 사용해 정상 왕복, 중단 후 자동 재시작 방지, 지연된 HOLD 거부 처리 세 검사를 다시 통과했다. |

ESP-IDF가 기록한 버전은 `e04b951d-dirty`다. 사용자가 두 보드를 빌드한 뒤 소스 9개를 함께 커밋했다. 프로젝트 안의 `03_Firmware/esp32_wifi_link/build`에는 12월 16일 산출물이 남아 있어 이번 설치 대상에서 제외한다.

[PC 검사](../../../../../03_Firmware/tests/air_link_c44/check.py) 633건이 통과했다. 위 세 건은 이 중 브라우저 검사를 다시 실행한 것이다. 빌드와 PC 검증 시점까지 C-44 다운로드, 실제 UART 왕복, 정지 회신, 모터 출력 상태는 확인하지 않았다. 다음은 USB 단독 설치와 구동 차단 상태의 통신 확인이다.
