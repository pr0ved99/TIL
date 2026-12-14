# 54 · 방 지도에서 저속 시험 화면까지

**2026-12-15 마감 · SENSOR-LINK-21~35**　기존 지도에서 직접 조종 중 위치 추적을 확인했고, ROOM-02를 새로 만들었다. ESP32 저속 시험 화면은 사용자 빌드까지 완료했다. **실물에는 아직 새 화면을 플래시하지 않았다.**

[방 지도](../../assets/logs/sensor_design/2026-12-14_room_02/room.png) · [실물 직진·좌회전](../../assets/logs/sensor_design/2026-12-14_sensor_link_25/overlay.png) · [속도 그림](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png) · [새 화면 미리보기](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png)

## 왜 같은 속도를 두 번 시험할까?

[32회차](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)의 100 mm/s 직진 요청에서 궤도와 차체의 중앙값은 각각 81.5, 80.9 mm/s였다. 엔코더는 궤도 회전, LiDAR는 벽 기준 이동, 자이로는 회전을 본다. 이 기록에는 가속도 표본이 없다. [33회차](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)에서 이미 돌던 공중 오른쪽 궤도는 5%로 낮춘 뒤에도 회전했다. 지상에서 정지한 궤도를 출발시킬 최소 출력은 여전히 모른다.

| W에서 50 mm/s를 선택한 예 | 요청 순서 | 실제로 볼 값 |
|---|---|---|
| 정지 출발 | 정지 → 50 | 좌우가 각각 움직이기 시작하는 시점 |
| 출력 하향 | 정지 → 100 → 회전 확인 → 50 | 출력을 낮춘 뒤 양쪽이 계속 도는지 |
| 해제 | 0 요청 → 같은 요청의 OK → DISARM | 제어 상태, PWM, 엔코더와 실제 정지 시점 |

50은 요청값이다. 예상 PWM은 왼쪽 7.2%, 오른쪽 7.5%다. [브라우저 코드](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/low_speed.js)는 서로 다른 정지 상태 4개를 확인한다. 하향은 기준 출력이 500 ms 이상 이어지고 최근 3구간에서 양쪽 CPS와 카운트 변화가 방향에 맞을 때 허용한다. 1.2초 안에 조건을 못 채우면 중단하며 목표 단계는 최대 2초다.

## 코드와 빌드에서 확인한 범위

| 구간 | 근거와 결론 |
|---|---|
| 역할 | [ESP32의 PAGE](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c)에서 받은 JS를 PC 브라우저가 실행한다. ESP32가 제어권을 검사하고 UART로 전달한다. STM32가 최종 PWM을 결정한다. 속도 PID와 200‰ 상한은 변경하지 않았다. |
| PC 검사 | [34회차 모형](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md) → [35회차 저장본](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/saved.txt). 두 방식 × W/S × 여섯 단계(34·40·50·60·67·80)에서 정상 24조합과 중단 45건을 확인했다. 호스트의 최종 PWM은 모두 0이다. 과거 +100 구간 8개는 하향 결정까지만 재생했다. 중복되는 검사 묶음은 합산하지 않는다. |
| 변경 범위 | 사용자가 PAGE를 교체했다. 다음 함수 앞 빈 줄로 일부 PC 검사기가 경계를 잘못 읽어 검사기를 보완했다. [교체 위치와 검사 방법](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md) |
| Ninja 복구 | 출력 탭에 도구 경로가 있었지만 빌드 버튼의 환경은 존재하지 않는 이전 IDF 경로를 가리켰다. VS Code 명령 `ESP-IDF: Select Current ESP-IDF Version`에서 `v6.0.2`를 재선택하자 Ninja 1.12.1과 GCC 15.2.0 경로가 복구됐다. 재설치는 없었다. 처음 경로가 바뀐 원인은 미확정이다. |
| 사용자 빌드 | 00시 33분 생성한 ELF와 BIN에서 57,119바이트 PAGE가 각각 한 번씩 일치했다. 앱 BIN 924,544바이트, 파티션 여유 12%. 00시 55분 같은 빌드 버튼으로 증분 빌드 성공. [해시와 결과](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/build-check.txt) |

## 통신과 정지에서 구분할 세 가지

1. **수신 공백**　[기존 408.83 ms 공백](53_Room_Map_and_WiFi_2026-12-14_ko.md)은 [21회차](../../assets/logs/sensor_design/2026-12-14_sensor_link_21/README.md)에서 재현되지 않았다. 약 183초 동안 두 경로의 상태 3,056쌍이 일치했다. 약 86° 회전은 사용자가 차체를 돌린 구간이다. ROOM-02에서는 한 경로의 최대 간격이 414.117 ms여도 병합 후 최대 90.411 ms로 위치 출력이 이어졌다. 양쪽이 함께 늦어지면 250 ms 중단 조건이 남는다. 최초 원인을 Wi-Fi 속도나 PC 부하로 단정할 근거는 없다.
2. **해제 확인**　[22회차](../../assets/logs/sensor_design/2026-12-14_sensor_link_22/README.md)는 모터 전원 없이 속도 0에서 확인했다. 창 전환 두 번, 탭 종료, 조종 WebSocket만 종료했을 때 별도 기록기에서 해제를 확인했다. 재연결 뒤 다시 ARM한 사람은 사용자다. 기록기의 수신 시간으로 물리 제동 시간을 구할 수 없다.
3. **사용자 입력 시각**　[ROOM-02의 Space 대조](../../assets/logs/sensor_design/2026-12-14_space/README.md)에는 정확한 키 입력 시점이 없다. 사용자는 답변을 모아서 보냈고 Space를 누르면 조종되지 않는다고 확인했다. 메시지 순서만으로 해제 결함을 확정하지 않는다. 다음 실측에서는 키 이벤트와 독립 상태 기록을 맞춘다.

## 실물과 PC에서 각각 어디까지 왔나

| 단계 | 확인한 결과 | 남은 한계 |
|---|---|---|
| [23 재생](../../assets/logs/sensor_design/2026-12-14_sensor_link_23/README.md) · [24 정지](../../assets/logs/sensor_design/2026-12-14_sensor_link_24/README.md) · [25 수동 주행](../../assets/logs/sensor_design/2026-12-14_sensor_link_25/README.md) | 19회차 지도에서 AMCL·EKF·LiDAR 정합 순으로 직진 9.70·9.29·9.16 cm, 좌회전 +34.9·+36.0·+37.8°. 사용자가 RViz에서 거리점과 벽의 겹침 확인 | 독립 절대 위치 측정은 없다. |
| [26 목표 검토](../../assets/logs/sensor_design/2026-12-14_sensor_link_26/README.md) · [27 경로](../../assets/logs/sensor_design/2026-12-14_sensor_link_27/README.md) · [28 모의 주행](../../assets/logs/sensor_design/2026-12-14_sensor_link_28/README.md) | 신발장 쪽 기존 목표를 제외했다. 가상 주행 세 쌍의 평균 도착 오차는 바퀴 기준 6.50 cm, LiDAR·AMCL 2.36 cm | 단차 5 cm는 높이다. 바닥 경계가 지도상 어디인지는 미확정이다. |
| [ROOM-02](../../assets/logs/sensor_design/2026-12-14_room_02/README.md) | 손으로 옮긴 첫 기록 468개는 제외했다. 새 기록의 연속 스캔 3,482개 중 앞뒤 자세가 있는 3,344개로 지도를 그렸다. 원본과 거울·가림막 검토본을 분리하고 각 지도 13,340칸을 재로딩 대조했다. | 가림막 위치를 실제 바닥 끝으로 간주하지 않는다. |
| [위치 재생](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md) · [밀림](../../assets/logs/sensor_design/2026-12-14_room_02_slip/README.md) | 회전 중 차체가 밀린 3.30초를 사용자 관찰과 대조했다. PC 보정 후보로 최대 차이가 18.63 → 2.80 cm로 줄었다. | 같은 기록에 대한 비교다. 실제 오차 개선량은 독립 측정이 필요하다. |
| [29 목표](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md) · [30 취소](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md) · [31 변환](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md) | ROOM-02 중앙 목표 모의 주행 3회 도착, 평균 2.85 cm. 취소 후 전진 요청이 한 번 더 나온 사례를 대조했다. 최종 출력을 먼저 막자 취소 뒤 549개 모두 0이었다. 저장 입력 844개를 일반 CMD 530개로 변환해 PC에서 확인했다. | 실물에 Nav2 목표를 보내지 않았다. |

## 재개 기준

- 마지막 사용자 확인은 S0 잠금, S1 OFF, LiPo·BX100·USB 허브 분리, 보드 소등과 LiDAR·궤도 정지다. JP5 E5V와 보드용 2핀 두 개가 연결된 상태다. 전원을 분리한 채 다음 세션에서 실제 구성과 USB 공급 경로부터 확인한다.
- 다음은 사용자 ESP32 단독 플래시 후 무구동 화면·잠금·상태 수신 확인이다. 저속 출발·유지 실측, 이동 중 정지 거리, 단차 경계 확인은 별도다. 실물 Nav2 목표 주행은 보류한다.
- [모니터 PCB 검수](51_RevA3_First_Board_Inspection_ko.md)는 병행한다. 5장 수령과 외관 관찰을 기록했다. 1호 식별과 접점별 결과, 필수 부품·하네스·제한전원 실측은 별도로 확인한다.

[일자별 계획](../plans/2026-11-27_TMR_Daily_Plan_ko.md) · [마감 점검](../progress/2026-12-15_progress.md) · [다음 세션](../handoff/NEXT_SESSION_START_PROMPT.md)
