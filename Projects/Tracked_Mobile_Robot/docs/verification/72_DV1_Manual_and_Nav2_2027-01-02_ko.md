# 검증 72 · ROS 2 수동 주행과 Nav2 60 cm 모의 목표

2027-01-01~02 KST · [실물 10차](../progress/2027-01-01_progress.md) · [11~17차와 PC 기록](../progress/2027-01-02_progress.md) · [이전 검증 71](71_DV1_ROS2_Turn_2026-12-31_ko.md)

**실물과 모의 시험의 버전이 다르다.** 카펫 수동 주행은 1월 1일 [두 보드 설치판](../../assets/logs/sensor_design/2027-01-01_drive_refactor/README.md)으로 진행했다. 그 뒤 지면 ROS 2에 적용되던 시험용 거리 제한을 STM32에서 해제했다. 사용자가 새 STM32를 빌드하고 Run까지 완료했다. 마감 후 USB 단독 통신을 확인했다. 새 설치판의 실물 주행은 남아 있다.

## 카펫에서 확인한 동작

| 회차와 원본 | 정지와 반납 | 해석 범위 |
|---|---|---|
| [10차](../../assets/logs/sensor_design/2027-01-01_drive_refactor/ros2_turn_10/README.md) → [11차](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_11/README.md) | 시간 종료 후 실제 정지. 10차는 PC 반납 미확인, 11차는 반납 확인 | PC가 마지막 SET 거절을 받아도 종료 회신을 확인하도록 변경했다. 11차는 37건 모두 승인됐다. |
| [12차 D](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_12/README.md) · [13차 A](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_13/README.md) | 통합 조작기로 우회전과 좌회전 각 2초 후 정지·반납 | 12차에는 마지막 SET 거절이 있었고 PC가 정지와 반납을 끝까지 확인했다. |
| [14차 W](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_forward_14/README.md) · [15차 S](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_reverse_15/README.md) | 전진과 후진 각 2초 후 정지·반납 | 마지막 1초 평균은 전진 +629.3 / +620.3 CPS, 후진 −636.9 / −630.9 CPS로 목표 절댓값 500을 넘었다. 속도 유지 성능은 미결이다. |
| [16차](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_16/README.md) → [17차](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_turn_17/README.md) | 16차는 BEGIN 전에 만료돼 PWM 0. 17차는 5초 상한에서 1.071초 출력 후 D 해제, 정지·반납과 재출발 없음 확인 | PC가 [시작 번호의 나이](../../assets/logs/sensor_design/2027-01-02_common_drive/ros2_start_window/README.md)를 확인하도록 바꿨다. 17차 취소 송신 후 출력 종료·정지·반납 회신 수신은 각각 67·609·738 ms였다. 이는 PC에서 본 시간이다. |

## Nav2에서 바뀐 점

[속도 명령 재생](../../assets/logs/sensor_design/2027-01-02_nav2_dv1/compare.html) → [Gazebo 폐루프](../../assets/logs/sensor_design/2027-01-02_nav2_dv1_loop/compare.html) → [목표별 DV1 제어권](../../assets/logs/sensor_design/2027-01-02_nav2_session/compare.html) → [거리 제한 변경 전후](../../assets/logs/sensor_design/2027-01-02_nav2_travel/compare.html)

500 CPS에서 10초에 이동 가능한 명목 거리는 약 433 mm다. 진행 검사 조건을 10초에 500 mm로 두면 오류 105가 발생해 모의 주행에서는 200 mm를 사용했다. 목표 도착 허용 반경은 30 mm다. 별도로 STM32에서 한쪽 변위 2,100카운트를 검사하던 탓에 두 번 모두 왼쪽 2,101카운트, 약 18 cm에서 멈췄다.

[STM32 변경과 판독기](../../03_Firmware/tests/common_drive/ros_ground_travel.md) `b89e224f`는 승인한 ROS 2 지면 세션에만 시험 거리 제한을 해제한다. 수동 ROS 2도 같은 경로를 사용한다. 브라우저 한도와 기존 명령 만료·시간·속도·전압·비상정지 판정은 유지한다. [원본과 재확인](../../assets/logs/sensor_design/2027-01-02_nav2_travel/README.md) `214563dd`에서 두 번 모두 Nav2가 성공했고 가상 차체의 목표 오차는 20.0 / 29.7 mm였다. 종료 후 두 번 모두 출력과 속도 0, 정지 후 반납을 확인했다. 모의 엔코더와 실제 차체의 주행 오차는 구분한다.

## 마감 시점 STM32 빌드 근거

| 항목 | 읽은 결과 |
|---|---|
| CubeIDE Debug | 2027-01-02 04:20 KST. 마지막 증분 빌드 로그 0 errors, 0 warnings. 텍스트 92,792 B, 데이터 172 B, BSS 20,104 B |
| 생성 설정 | `TMR_TRACK183_ENABLED=1`, `TMR_AIR48_ENABLED=0`, ADC RAW·QUALITY 0 |
| ELF | `stm32_uart_mvp.elf` 1,549,440 B. SHA-256 `1b3ccea0f3eab6256761c0e423e94db49ec30449029a539dc49e3c195a4fac53` |
| 기계어와 문자열 | `drive_monitor_motion`에서 `track_position`을 호출하고 기존 `g180_position` 분기가 남았다. `dv_open`의 ROS 2·G 조건, 64비트 변위 차이와 `src=R,` 표기를 확인했다. |
| 설치 | 사용자가 Run 완료를 보고했다. ESP32는 기존 설치판을 유지했다. 마감 시 시리얼 장치가 보이지 않아 플래시 읽기 대조와 설치 직후 통신 확인은 하지 않았다. |

로컬 `Debug` 산출물을 읽어 대조했다. 기존 프로젝트 설정과 작업 트리의 다른 변경은 그대로 두었다. ELF 해시는 이 빌드의 식별값이다. 코드를 저장소에서 다시 빌드했을 때 동일한 바이너리가 나온다고 보장하지 않는다.

**17시 51분 후속 확인**　[USB 단독 기동](../../assets/logs/sensor_design/2027-01-02_dv1_ground_usb/README.md)에서 두 보드의 새 기동 번호, MATCH 274건, 준비 잠금과 좌우 출력·속도 0을 확인했다. 실물 Nav2 송신은 하지 않았다. 실물 주행을 재개할 때는 이전 설치판의 17차 기록과 구분하고 오도메트리·위치 추정과 정지 여유를 확인한다.
