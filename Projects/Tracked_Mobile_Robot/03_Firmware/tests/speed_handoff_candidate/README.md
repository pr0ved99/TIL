# SENSOR-LINK 68 · 고정 출력에서 P 제어로 전환하는 PC 시험

[한 장 설명](../../../assets/logs/sensor_design/2026-12-17_sensor_link_68/speed_p_68_ko.pdf) · [결과와 한계](../../../assets/logs/sensor_design/2026-12-17_sensor_link_68/README.md) · [67회차 계산 함수](../speed_control_candidate/speed_p67.c)

이 폴더는 Linux에서만 실행하는 시험이다. 기존 STM32 코드의 임시 복사본으로 기동부터 정지까지 확인한다. ESP32·브라우저·실제 USB·네트워크·MCU 도구는 시험에 사용하지 않는다. PDF를 다시 만들 때만 로컬 Chrome을 사용한다.

## 출력이 결정되는 순서

1. [실행기](check_p68.py)의 `prepare`가 [기존 PC 시험 환경](../duty_bench_candidate/verify.py)을 불러온다. STM32 부팅과 반복문, 실제 UART 파서, [엔코더 계산](../../stm32_uart_mvp/Core/Src/encoder_speed.c), [출력 함수](../../stm32_uart_mvp/Core/Src/motor_output.c)를 사용한다. PC의 [가상 입력](host68.c)이 타이머 카운터와 UART 바이트를 제공한다. PWM 비교 레지스터는 두 변수로 모의한다.
2. `integrate`에서 임시 [UART 처리 코드](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)에만 [상태와 시각](state68.inc), [전환 함수](handoff68.inc)를 연결한다. 엔코더를 읽은 같은 반복문에서 카운트 시각과 두 타이머의 `last_sample_ms`를 함께 저장한다. 5 ms 카운트 표본마다 속도 측정 시각이 바뀐다고 가정하면 같은 100 ms 속도를 여러 번 사용할 수 있다.
3. PC가 지정한 한 회차에서만 두 궤도, 한 방향, 고정 70‰ 한 단계와 목표 ±320 CPS를 허용한다. 기존 선택 → ARM → 0 명령 → START → KEEP의 검사를 거친다. [기존 출발 검사](../../stm32_uart_mvp/Core/Src/duty_trial.c)가 400 ms 정지를 확인한 뒤 구동하고 양쪽이 두 구간 연속 명령 방향으로 회전하는지 본다. 한쪽이 출발하지 않으면 기존 500 ms 검사에서 끝난다.
4. `predict68`이 양쪽 속도가 함께 갱신된 시점에 `p67_attach`를 호출한다. 직전 출력을 넘겨받고 한 구간이 더 지난 뒤 `p67_update`로 각 출력을 계산한다. 이전에는 공통 요청을, 이후에는 직전의 좌우 개별 요청을 적용값과 대조한다. 매번 고정 출력을 다시 적용하면 보정이 사라진다. 복사본으로 KEEP을 검사할 때는 값을 쓰지 않는다.
5. `apply68`은 남아 있는 수신 명령과 권한을 확인한 뒤 변경된 출력 한 쌍만 기록한다. 100‰가 시험 상한이다. 0 출력은 수신 대기 때문에 미루지 않는다. 출력이 필요한 전환이나 변경에 미완성 명령이 겹치면 취소한다. 첫 구동의 시작 시각을 유지해 1초가 되면 출력을 끄고 기존 최종 정지 확인 절차로 돌아간다. 새 통신만으로 종료한 제어가 재개되지 않는다.

## 종료 보고 순서

기존 `preview_message`는 KEEP을 처리하기 전에 임시 상태로 다음 동작을 계산한다. 그때 이미 `DUTY_DONE`이면 `preview_close`가 실행돼 같은 반복문의 `preview_poll`에서 보낼 `DUTY_RESULT`가 빠질 수 있다. P 시험 후보는 유효한 KEEP을 승인하고 나머지 입력을 처리한 뒤 `preview_poll`에서 종료를 한 번 확정한다. 오류는 여전히 즉시 처리한다. 같은 시각의 DISARM이 있으면 완료를 보내지 않는다. 기존 듀티 경로는 비교용으로 그대로 뒀다.

실물용 모드 선택과 통신 규격은 정의하지 않았다. PC에서만 설정하는 `speed.enabled`와 `arm`은 실제 장치에서 사용할 수 없다. 지금 시험의 `DUTY_POINT`는 출발과 출력 해제만 나타내므로 중간의 좌우 보정값은 [시점별 기록](../../../assets/logs/sensor_design/2026-12-17_sensor_link_68/timeline.csv)으로 확인한다.

## 재현

프로젝트 폴더 `Projects/Tracked_Mobile_Robot` 기준이다. GCC, Python 3와 기존 PC 시험 환경을 사용한다. 임시 폴더에서 원본, 수정 전, 수정 후 세 가지를 네이티브 실행 파일로 만든다. 검사를 통과한 뒤에만 결과를 쓴다.

```bash
A=03_Firmware/tests/speed_handoff_candidate
O=assets/logs/sensor_design/2026-12-17_sensor_link_68
T=$(mktemp -d)
python3 -B "$A/check_p68.py" --out "$T"
for name in checks.txt cases.csv timeline.csv
do
    cmp "$T/$name" "$O/$name"
done
(cd "$O" && sha256sum -c --quiet evidence.sha256)
```

`--out`을 생략하면 현재 회차의 표를 다시 쓴다. PDF는 `python3 -B "$A/brief68.py"`로 만든다. PDF 재생성 시 파일 생성 시각에 따라 지문이 달라질 수 있다. 기존 펌웨어 정적 검사의 미해결 항목은 [별도 기록](../../../assets/logs/sensor_design/2026-12-17_sensor_link_68/static_checks.md)에 남겼다.
