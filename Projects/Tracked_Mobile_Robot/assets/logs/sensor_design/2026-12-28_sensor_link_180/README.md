# 지면 180 · USB 단독 설치

현재 설치판은 [Z50 · USB 설치와 수신](usb_Z50/README.md)이다. 아래는 이전 두 설치판과 카펫 실측 기록이다.

사용자가 STM32 Run과 ESP32 Flash 성공을 보고했다. [빌드 기록](../../../../docs/progress/2026-12-28_progress.md)의 펌웨어 커밋은 `93730f7d`다. 이 기록은 비상정지 상태에서 설치 후 수신한 값이다.

- [첫 60초 집계](install.json) · 18시 01분 42.338초 KST 첫 응답부터 401건 모두 `GND180` · `MATCH` · `FAULT/ESTOP_ACTIVE` · `BOTH_LOW`였다. 좌우 PWM·CPS·엔코더 누계와 ESP32의 err·drop은 모두 0이었다. J7은 12.767~20.709 mV, J8은 10.001~15.531 mV였다.
- [수신 자료](install.zip) · `status.jsonl`은 첫 응답부터 60초 미만의 원문이다. `raw_prefix.bin`과 `rx_prefix.time`은 USB 연결부터 같은 종료 시점까지 완성된 줄 5,771개와 시각을 담았다. 수신 중 발췌해 종료 표시는 없다. `wifi.log`는 첫 응답 전 조회 실패를 포함한다.
- USB 220행은 재기동 직전 CURRENT_ADC와 직후 IMU_PKT가 붙어 판독기가 형식 오류 한 건을 기록했다. 이후 누계가 증가하지 않았다. 이 값은 ESP32의 err와 별개다.
- 실물 ESP32에서 받은 `live.html` 15,936바이트가 빌드 BIN에 포함된 화면과 일치했고 `G180D120200050`이 있었다. 화면은 준비가 비활성인 상태로 시작한다. 실제 탭의 버튼 상태를 별도 캡처하지 않았다.

요청대로 PC 모의·회귀 검사를 생략했다. 설치 확인 단계에서는 모터 출력을 사용하지 않았다. 이후 [첫 카펫 시험](carpet_D/README.md)은 PWM 출력 전에 중단했다. [측정 조건과 중단 기준](../../../../03_Firmware/tests/ground_ramp_180/README.md#conditions)을 따른다.

[STM32 수정 후 두 번째 시험](carpet_D_02/README.md)은 첫 PWM이 나간 뒤 345 ms에 좌우 진행량 편차 100으로 중단했다. 왼쪽 13% 연속 진행, 오른쪽은 18% 도중 종료해 미확인이다.
