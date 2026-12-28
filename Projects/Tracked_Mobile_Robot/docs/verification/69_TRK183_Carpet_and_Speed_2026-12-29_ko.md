# 검증 69 · TRK183 카펫 회전과 P·PI 목표 범위

2026-12-28~29 KST · [통합 시험 화면](../../03_Firmware/tests/track_183/README.md) · [28일 진행](../progress/2026-12-28_progress.md) · [29일 진행](../progress/2026-12-29_progress.md)

**카펫에서 양방향 모두 두 궤도의 회전이 이어진 가장 낮은 고정 PWM 관측값은 15%였다.** 13~14% 우회전은 이어졌지만 같은 듀티의 좌회전에서 오른쪽 전진이 먼저 멎었다. 15%는 이번 바닥의 비교 기준이다. 카펫마다 적용할 기동값이나 목표 회전각은 아직 정하지 않았다.

## 어느 때에 무엇이 멎었나

| 조건과 근거 | 관측 | 해석 |
|---|---|---|
| [GND179](../../assets/logs/sensor_design/2026-12-28_sensor_link_179/carpet_D/README.md)과 [GND181](../../assets/logs/sensor_design/2026-12-28_sensor_link_181/carpet_D/README.md) | 좌우 진행 차이와 속도 하한이 각각 출력을 끊었다. | 이때의 짧은 출력만으로 지속 듀티를 고를 수 없었다. |
| [MAN181](../../assets/logs/sensor_design/2026-12-28_sensor_link_181/manual_GD4/README.md) → [AIR182](../../assets/logs/sensor_design/2026-12-28_sensor_link_182/README.md) → [TRK183](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/air_right_12/README.md) | 오른쪽만 공중 후진한 경우 −12%에서 마지막 1초의 누계 변화는 −693, −710카운트였다. | 오른쪽 단독 후진을 확인했다. MAN181에서 나타난 정체 원인은 미확정이다. |
| [공중 12%](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_air_pivot_12/README.md)와 [카펫 12%](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_carpet_12/README.md) | 공중에서는 두 축이 움직여 2.665초에 변위 제한에 닿았다. 카펫에서는 1초 안에 두 누계가 멎었고, 14.627초에 키 해제로 출력이 끝났다. | 두 경우 모두 저장된 시간 제한은 0초였다. 카펫 실물의 화면 설정은 공중이었다. 전원 방식도 달라 노면 영향만 분리할 수 없다. |
| [별도 카펫 16회](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md) | 14% 좌회전에서 오른쪽 +14%가 유지되는 동안 누계 +384가 4.2초간 이어졌다. 왼쪽은 계속 움직여 5.417초에 변위 제한으로 출력이 끝났다. | 오른쪽 정체가 STM32의 양쪽 출력 차단보다 먼저 발생했다. |

![14%와 15% 좌회전의 엔코더 및 전류 추정](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/left_turn.png)

출력 시작 1.5~4초 구간에서 좌회전 14%의 오른쪽은 평균 0 CPS, 추정 전류 변화 +1.019 A였다. 15%에서는 +425 CPS와 +0.677 A였다. 구동 직전 평균을 뺀 센서 추정값이므로 절대 전류와 순간 피크는 판정하지 않았다. 마찰·모터·배선·드라이버의 기여도를 따로 확인할 수 없다. 장력 불량으로 단정하지 않는다.

## 데이터와 판정의 경계

- [회차표](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/trials.csv)의 16회는 고정 PWM 12회와 PI 4회다. 앞의 카펫 12% 1회는 별도다. 실물은 모두 카펫이고 16회 중 4번만 공중 설정이다. 고정 15%는 2·3·16번이다. 20%에서 11번은 왼쪽 −1,180 CPS로 속도 제한에 닿았다.
- 16회 모두 브라우저에 `new_offer`와 정지 확인이 남았다. STM32 종료행이 있는 10~12번과 14~16번은 `distance` 5회, `speed` 1회다. 나머지 10회는 화면 문구만으로 종료 원인을 확정하지 않는다. [Wi-Fi 기록기](../../04_PC_Serial_Control/tools/monitor_wifi183.md)의 `stm_result.gd_reason`을 먼저 확인한다.
- [첫 정지 표본 대기 변경](../../03_Firmware/tests/track_183/stop_window.md) 후 회신에서 첫 표본까지 233~646 ms, 14회가 300 ms를 넘었다. 16회 모두 100 ms 뒤 누계가 같고 좌우 PWM과 속도는 0이었다. ESP32의 첫 표본 기한 1초는 DISARM 전송 기준이다. 회신 대기 300 ms는 유지했다. 정지 판정으로 물리적 전원 분리를 확인할 수 없다.
- [무선 판독 대조](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_idle/README.md)에서 USB와 전압·전류·자이로 각 260건, 온도 26건이 일치했다. [두 무선 구간](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/capture.zip)은 940행과 921행으로 재생했다. 이 범위를 벗어난 신호 유실·통신 단절·물리 S0 수용은 미결이다.

## 설치판과 다음 판단

1. 16회는 무선판 `29e58318` 시점이다. PI 4회의 공통 설정은 500 CPS, Kp 0.1, Ki 0.2, 기동 250 ms였다. 기동 15%인 13번에서 속도 보정 직후 좌 7%·우 8.8%로 낮아졌다. 종료 사유를 확인할 STM32 행이 없다. **기동과 유지 구간을 분리**해 15% 고정 출력과 비교한다.
2. 이후 [목표 설정 변경](../../03_Firmware/tests/track_183/speed_target_8000.md) `cc2eb395`로 P·PI 목표를 축별 100~8,000 CPS, 기본 400, 10 단위로 확대했다. 목표 500 CPS 이상은 임시 기본 듀티 9%를 쓴다. PWM 최대 90%는 명령 한도다. 큰 오차에서는 첫 보정부터 출력이 설정 상한에 닿을 수 있다. 한 축의 절대 속도 1,000 CPS 또는 시작점 대비 절대 순변위 2,100카운트에서 양쪽 출력을 차단한다. 과전류·과열 자동 차단은 없다.
3. [설치 후 상태 226건](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/README.md)과 PC 검사 127건을 확인했다. 두 보드 빌드·설치는 사용자 보고다. 새 설치판의 실물 속도 제어와 고속 응답은 미검증이다. 8,000 CPS는 시험 권장값이 아니며 현재 차단 조건으로 유지할 수 없다.
4. 다음은 기존 기록에서 양방향의 기동 직후 듀티와 속도를 비교하고 특히 좌회전 중 오른쪽 전진이 이어지는 조건을 정하는 일이다. 실측이 필요할 때에는 먼저 전원 구성을 확인하고, 지면·시간 제한·목표·출력 상한과 무선 기록이 일치하도록 한다. 보드 전원 변경을 추정해 안내하지 않는다. 전체 MVP는 PARTIAL/OPEN이며 기존 T005A PARTIAL·T007 BLOCKED 및 검증 68의 계측 한계는 유지한다.
