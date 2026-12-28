# TRK183 · 통합판 설치 후 준비 잠금 확인

2026-12-29 KST · 소스 `b34c9f2f` · [제어 흐름과 교체 코드](../../../../03_Firmware/tests/track_183/README.md)

사용자가 빌드·Run 성공을 보고했다. 두 산출물의 프로필, 실제 두 보드의 통신, 저전압·비상정지 상태의 준비 잠금을 확인했다. PC에서는 ST-LINK 수신과 상태 조회만 진행했다. 구동 요청을 보내지 않았다.

## 빌드와 화면

- [산출물 식별값](build.json)에 STM32 ELF와 ESP32 ELF·BIN의 크기, SHA-256과 수정 시각을 기록했다. STM32 Debug 생성 규칙과 ESP32 main 6개 컴파일 명령에 `TMR_TRACK183_ENABLED=1`이 적용됐다. 빌드 설정은 로컬에 유지한다.
- 세 산출물에 TRK183·TX1이 있다. STM32 ELF의 `motor_output_set_raw`에서 좌우 각각 900‰와 비교하는 명령을 확인했다. 이 값은 소프트웨어 상한이다.
- ESP32가 제공한 HTML 27,796바이트가 BIN의 82,640바이트 위치부터 일치했다. [실제 화면 관측](browser.json)에서 TX1·WAIT·준비 잠금과 비활성 준비 버튼을 확인했다. 별도 Chrome 세션에서 웹소켓 송신은 연결 등록용 HELLO 한 건으로 제한했다. 보드 전체 플래시 읽기와 바이트 대조는 수행하지 않았다.

## 수신 결과

- 00시 24분 50초부터 22초 동안 [Wi-Fi 상태](status.jsonl) 147건 모두 같은 ESP32 기동의 TRK183·MATCH·ESTOP_ACTIVE·BOTH_LOW였다. 좌우 PWM·속도와 err·drop은 모두 0이었다.
- [USB 원본](raw.bin)과 [행 시각](rx.time), [읽기 시각](reads.time.gz)에서 완전한 센서 묶음 220건의 순번은 549~768로 연속이다. J7은 13.062~20.183 mV, J8은 10.827~15.417 mV였다. IMU는 220건 모두 OK, usb_err는 0이었다.
- [PC 판독기](../../../../04_PC_Serial_Control/tools/monitor_c46.py)의 replay에서 220건 중 219건에 MATCH가 연결됐다. 첫 묶음은 같은 순번의 상태가 붙지 않아 대조에서 제외했다. 수신 시작 시 첫 행은 일부만 남았고, 종료 지점에는 다음 행의 첫 세 바이트 `IMU`만 남아 재판독 시 `trailing partial USB record` 1건이 나온다. 원본은 보존했다.

## 범위

준비 잠금 확인은 통과했다. 이번 자료에는 모터 구동, 방향·정지 확인, 부하 상태의 전류·온도, P·PI 응답과 90% 출력 근거가 없다. 후속 [공중 오른쪽 후진 12%·2초](air_right_12/README.md)와 [공중 좌 전진·우 후진 12% 동시 구동](air_pivot_12/README.md)은 별도로 기록했다.

이후 무선 기록 기능을 두 보드에 설치하고 [정지 상태에서 Wi-Fi와 ST-LINK의 동일 표본](wifi_idle/README.md)을 대조했다.
