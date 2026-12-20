# SENSOR-LINK 122 · 배터리 단독 기동과 직진 PI 준비 잠금

**두 보드가 USB 없이 기동했고, S0가 잠긴 상태에서 119 화면의 구동 시험 준비 버튼도 잠겨 있었다.** 사용자가 공중 고정 상태에서 S1까지만 켜고 119 화면의 ‘공중 확인’을 선택했다. S2, 구동 준비 버튼과 방향 키를 사용하지 않았다. PC는 ESP32의 화면과 상태만 GET으로 읽었다.

[앞 회차 공중 실측](../2026-12-20_sensor_link_121/README.md) · [펌웨어 빌드](../2026-12-20_sensor_link_119/build.json) `2ca83f8b` · [대조 결과](summary.json)

## 전원 전환

- 사용자가 S0 잠금·S1 OFF에서 배터리와 USB를 분리하고 두 보드 소등, 측정 전원 0 V와 궤도 정지를 보고했다. 확인 대상은 XL4015 #1 출력, NUCLEO 5V·E5V, ESP32 5V였다. 개별 계기 사진은 없다.
- 무전원에서 JP5 E5V, JP1 개방, JP6 장착, XL4015 #1의 보드용 2핀 두 개 연결을 확인했다. [조립 배선 검증 25 §2](../../../../docs/verification/25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md#L30)와 [전원 전환 규칙 43 §9.2](../../../../docs/verification/43_MVP_Closeout_Evidence_Review_2026-11-19_ko.md#L166)를 적용했다. 이 상태에서 보드 USB를 추가로 연결하지 않는다.
- [USB 인식 기록](usb.jsonl)은 노트북에서 0.25초마다 두 장치 경로를 확인한 결과다. STM32와 ESP32 경로가 각각 17시 15분 00.602초와 04.856초에 사라졌다. 두 장치가 모두 사라진 뒤 기록 종료까지 다시 나타나지 않았다. 이 시각은 장치 인식 기준이다. 실제 전압과 개별 전원 차단 시점은 여기서 알 수 없다.
- 점퍼는 [ST UM1724 Rev 17 §7.5.2 인쇄·PDF 22쪽 표 7·8](https://www.st.com/resource/en/user_manual/dm00105823-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf#page=22)과 [§7.8 인쇄·PDF 24쪽](https://www.st.com/resource/en/user_manual/dm00105823-stm32-nucleo64-boards-mb1136-stmicroelectronics.pdf#page=24)을 대조했다. ESP 전원은 [Espressif DevKitC-1 v1.1 전원 선택](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html#power-supply-options)과 조립 배선 기록을 참고했다.

## 확인한 상태

| 2026-12-20 KST | 기동 번호 | TEL 번호 | STM32 시각(ms) | 좌/우 카운트 | 누락/오류 |
|---|---:|---:|---:|---:|---:|
| [USB 전원 17시 13분](telemetry_171338.jsonl) | 3865201080 | 12047~12057 | 1131789~1132789 | 1920/1941 | 0/1 |
| [배터리 17시 16분](telemetry_171657.jsonl) | 3461802418 | 117~127 | 12159~13159 | 0/0 | 0/0 |
| [배터리 17시 17분](telemetry_171708.jsonl) | 3461802418 | 237~246 | 24159~25059 | 0/0 | 0/0 |

각 묶음은 5건이다. 15건 모두 초기 통신 READY, STM32 FAULT / ESTOP_ACTIVE, 엔코더 유효, 양쪽 PWM·CPS 0이고 자이로가 포함됐다. 비상정지는 의도한 상태다. 새 기동의 누적 오류가 0인 것으로 앞 회차 중단 원인을 판단할 수 없다.

[수신 화면](page_171657.json) 전체 25,968바이트가 빌드와 일치했고 [120회차 화면](../2026-12-20_sensor_link_120/page_165347.json)과 SHA-256도 같았다. 사용자는 두 보드 켜짐, 공중 확인·상태 대기·실제 0/0·준비 잠금·정지·경고 없음을 보고했다. 실제 공급원과 스위치 상태는 사용자 확인에 근거한다. 상태 응답에서 배터리 전압을 제공하지 않아 모터 부하 시 전압이나 전류는 판단하지 않는다.

이 폴더에서 `python3 -B check.py`로 세 묶음과 USB 인식 구간, 화면 해시를 대조한다. `sha256sum -c ARTIFACTS.sha256`으로 보관 파일을 확인한다.

## 종료와 다음 단계

사용자가 직접 S1 OFF, 평소의 배터리·셀 알람 분리, 두 보드 소등과 양쪽 정지를 확인했다. S0 잠금, USB 분리, JP5 E5V와 #1의 두 2핀을 유지하는 구성이 다음 시작점이다. S1을 끄면 이 구성에서는 두 보드 전원도 꺼진다. 차체를 옮기기 전 전원을 분리했다.

다음은 [대리석 첫 전진 조건](../2026-12-20_sensor_link_118/README.md) 확인이다. 사용자는 장소에 문제가 없다고 답했다. 차체 외곽 기준 앞뒤·좌우 거리와 구체적인 이탈 방호 방식은 아직 기록되지 않았다. [기존 검증 46](../../../../docs/verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md#L118)의 정상 차단·무자동 재출발 범위와 [117회차 제한](../2026-12-20_sensor_link_117/README.md#L49)을 구분한다. 실물 정지 시간·거리, 접지 기동 전류와 실제 부하에서의 전원은 미측정이다. 첫 노면 시험은 현장 조건을 먼저 대조하고 기존 500 CPS·최대 2초 범위에서 검토한다. 시간·출력·이동량 제한을 변경하지 않았다.
