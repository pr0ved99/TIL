# DV1 · 주행 중 PI 출력과 UART 회신 대기 분리

2026-12-31 · [함수별 기존 코드와 교체 코드 23곳](drive_mailbox_changes.md) · [카펫 4차 실측](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_04/README.md) · [PC 재현 검사](../track_183/test_drive_mailbox.py)

**STM32가 주행 중 검증을 마친 목표를 PI에 반영할 때 UART 송신 차례를 기다리던 문제를 수정했다.** PC에서 같은 지연을 재현해 수정 전후를 비교했고 사용자의 Debug 빌드도 확인했다. [사용자의 Run 보고와 USB 동시 재기동 후 준비 잠금](../../../assets/logs/sensor_design/2026-12-31_common_drive/mailbox_idle/README.md)을 확인했다. [카펫 5차 실측](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_05/README.md)에서 PWM을 17회 갱신하고 설정한 2초를 채웠다.

**후속 변경**　[직접 회신의 시각 판정](drive_ack_clock.md)에서 회신 준비와 송신 승인 처리를 나눴다. 아래 흐름과 소스 링크는 후속 변경을 반영한다. 최초 교체 코드와 당시 ELF 결과는 그대로 보존한다.

## 16번 목표를 따라가면

카펫 4차에서 STM32는 출력 시작 422 ms 뒤 `apply_late`로 멈췄다. 화면에는 `정지 미확인 · link_inputs`와 접수 15번, 적용 14번이 남았다. ESP32는 SET 16번까지 보냈다. 당시 상태 행 TEL은 복원한 길이 289바이트로, 115200 8N1에서 전송 자체에 약 25.09 ms가 든다. 실물에서 SET 16번의 마지막 바이트와 TEL 송신 완료 시각은 기록하지 않았다.

**수정 전**　명령을 받으면 STM32가 즉시 회신 문자열을 만들었다. 이때 채운 `dry44.pending`은 주행 중 PWM 갱신도 미뤘다. 먼저 시작한 TEL 때문에 회신이 밀리면 PWM 적용 기한 20 ms를 소진할 수 있었다. 여기서 차단하면 미송신 접수 회신이 지워져, 15번까지만 알고 있던 ESP32가 16번 종료 통지를 대조할 수 없었다.

**수정 후**　유효한 목표와 보낼 회신을 따로 저장한다. [현행 PI 해설](drive_pi_walkthrough.md)에서 수신이 겹치면 적분을 복원하는 부분을 확인할 수 있다. 예를 들어 속도 표본이 준비되고 5 ms 뒤에 SET 16번 수신이 끝나면, STM32는 16번으로 PI를 계산해 두 출력을 확인한다. TEL이 25 ms까지 송신 중이어도 된다. UART가 비면 16번의 접수와 실제 적용 상태를 함께 보낸다. 중간에 비상정지가 들어오면 즉시 출력을 끄고 같은 요청에 대한 회신에 차단 사유를 남긴다.

~~~text
수신    SET 검증 → dv.mailbox에 좌우 목표 한 쌍 저장 → dv.reply에 접수 예약
제어    속도 구간 예약 → 수신 처리 → 최신 목표로 PI 계산 → PWM 적용과 대조
상태    출력 대조 성공 또는 차단 → dv.reply의 적용 순번과 상태 갱신
송신    UART가 빔 → dv_prepare_feedback으로 버퍼 작성 → HAL 송신 요청 → dv_finish_feedback으로 결과 처리
~~~

## 세 가지 시점을 구분한다

| 시점 | STM32에서 하는 일 | 읽을 코드 |
| --- | --- | --- |
| 접수 | 검증을 통과한 SET의 세션·목표 순번·좌우 CPS·남은 유효시간을 한 번에 갱신한다. `accepted_seq`가 올라간다. | [drive_accept_speed_target](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L245) |
| 적용 | 완전한 속도 구간에서 기한을 시작한다. 수신이 끝나면 가장 최근 목표 한 쌍으로 PI를 계산한다. 부호를 포함한 모터 출력과 TIM4 비교값을 확인한 뒤 `applied_seq`를 갱신한다. 같은 PWM이면 다시 쓰지 않는다. | [track_update_output](../../stm32_uart_mvp/Core/Src/track_controller.inc#L101) · [drive_compute_pi_output](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L216) · [air48_start](../../stm32_uart_mvp/Core/Src/drive_supervisor.inc#L374) · [dv_applied](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L337) |
| 회신 | UART가 비고 수신 중인 줄이 없을 때 요청 번호와 CRC, 최신 상태를 한 프레임으로 만들어 송신한다. 전송 중인 버퍼는 다음 상태가 바뀌어도 유지된다. | [uart_tx_poll](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L517) · [dv_prepare_feedback · dv_finish_feedback](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L35-L57) |

직접 회신 A가 아직 대기 중이면 다음 SET을 접수하지 않는다. 적용·차단이 먼저 일어나면 A에 최신 상태를 반영한다. A를 이미 꺼낸 뒤의 상태 변화는 통지 E로 보낸다. 유효한 END는 자체 요청을 기준으로 종료한다. 회신이 밀려도 목표 수명은 늘어나지 않는다. 적용 기록은 모터 모듈과 타이머의 일치를 뜻한다. 궤도의 실제 움직임은 엔코더와 관측으로 따로 확인한다.

## 바뀌지 않은 조건과 한계

- **수신과 기한**　미완성 줄이나 미처리 바이트가 있으면 쓰기를 보류한다. 계산 도중 수신이 시작되면 양쪽 적분값을 복구한다. 재계산해도 최초 예약 시각은 유지한다. 20 ms에 이르면 차단한다. 쓰기 직후 수신이 겹치는 기존 오류 검사도 유지한다.
- **최초 기동과 정지**　기동 전에는 회신 대기까지 확인한다. 방향 전환은 양쪽 출력을 내리고 정지와 방향 설정 단계를 거친다. 출력 차단 `OUTPUT_OFF`와 두 속도 구간으로 판정한 `STOPPED`는 분리한다. ESP32의 정지 표본 대조도 유지한다.
- **보호**　목표 수명 최대 200 ms, 통신 기한 300 ms, 과속·전압·비상정지·센서와 출력 검사는 유지한다. [K1과 자이로 송신 우선순위](k1_priority.md), ESP32, 브라우저, ROS 2 입력, UART 형식과 PI 수식도 그대로다.
- **실행 구조**　[기존 메인 루프](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1641)에서 목표·회신 상태를 한 곳에서 읽고 쓴다. 수신 인터럽트는 바이트를 큐에 넣는다. RTOS 작업이나 독립 타이머 제어 루프를 추가하지 않았다. 메인 루프 자체가 지연되거나 실제로 수신이 길어지면 여전히 차단될 수 있다.

## PC 비교 결과

[이전 코드 4개 조건](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_04/replay_overlap.py)은 임시 폴더에서 당시 STM32 제어·송신 파일 5개를 `a4fef447`로 고정한다. 새 검사는 현재 소스를 사용한다. 양쪽 모두 같은 기록의 BEGIN과 SET 16건을 읽고 PC용 기동 식별자와 CRC를 사용한다. 수신 시점과 엔코더 표본, UART 점유 시간은 모의했다.

| TEL 점유 | SET 16과 속도 구간 경계 | 이전 | 수정 후 |
| ---: | --- | --- | --- |
| 19 ms | 겹침 | 19 ms에 적용 | 5 ms에 16번 적용 |
| 20 ms | 겹침 | `apply_late` | 5 ms에 16번 적용 |
| 25 ms | 겹침 | `apply_late` | 5 ms에 16번 적용 |
| 25 ms | PWM 갱신 후 수신 | 15번 적용 | 15번 적용 후 16번 접수 |

- 세 겹침 조건에서 수신을 마친 모의 시각은 1,405 ms다. 이때 좌 +16.9%·우 −17.3%가 적용되고 회신은 그 뒤에 나갔다. **5 ms는 수신 완료를 가정한 시점이다.** 실제 MCU의 실행 시간은 측정하지 않았다.
- 목표를 +400/−450 CPS로 바꾸면 +15.7%/−16.7%로 적용됐다. 계산 중 중복 프레임이 들어와도 적분을 한 번만 반영했다. 미완성 수신은 19 ms에 끝나면 적용하고 20 ms까지 남으면 `apply_late`로 중단했다. 출력값 불일치에서는 접수 16번, 적용 14번을 유지했다.
- 두 보드의 C 코드를 연결한 별도 모의 시험에서 +500/−500 CPS와 25 ms 송신 점유를 사용했다. 2초·5초 시간 종료와 키 해제는 `LINK_OK`, 비상정지는 `LINK_ABORTED`였고 모두 종료 사유와 `STOPPED`를 확인했다.
- 주행·브라우저·ROS 2·모니터 510건에 새 검사 23건이 포함된다. K1 별도 33건과 이전판 비교 4건도 통과했다. 공통 헤더·제어권·ESP32 주행 링크 검사도 통과했다. 새 검사와 기존 DV1 실행 검사 66건은 ASan·UBSan을 함께 켜고 다시 확인했다. 중복 집계하지 않았다.

프로젝트 폴더에서 수정 전후 핵심 검사를 각각 실행할 수 있다.

~~~sh
python3 -B -m pytest -p no:cacheprovider -q -s assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_04/replay_overlap.py
python3 -B -m pytest -p no:cacheprovider -q -s 03_Firmware/tests/track_183/test_drive_mailbox.py
~~~

## 빌드와 다음 확인

사용자가 STM32 Debug 빌드 성공을 보고했다. `TMR_TRACK183_ENABLED=1`, `TMR_AIR48_ENABLED=0`이고 ARM ELF에서 `trk_update → dv_queue_pi`, `air48_start → dv_compute_pi`, `dv_applied → trk_output_matches`, `uart_tx_poll → dv_take_feedback` 호출을 대조했다. 기존 `dv_publish`는 빠졌다.

- ELF SHA-256은 `3be6fa020611e1c410b2216c503e42863670c6c22bdb08e57a66da08413870ae`다.
- 설치 후 USB 동시 재기동에서 상태 209건 모두 MATCH·비상정지·양쪽 저전압·좌우 출력과 속도 0을 확인했다. 주행 전 준비 잠금과 정지를 확인했다.
- [카펫 5차 실측](../../../assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_05/README.md)에서 37번 목표의 회신은 ESP32 SET 기록 43 ms 뒤 접수와 적용을 함께 보고했다. 2초 시간 종료, STOPPED와 정지 표본 두 개, LINK_OK에 따른 브라우저 제어권 반납을 확인했다. 실물 4차의 상세 인터럽트 순서와 수정판의 5초 지속, ROS 2 인계는 확인하지 않았다.
