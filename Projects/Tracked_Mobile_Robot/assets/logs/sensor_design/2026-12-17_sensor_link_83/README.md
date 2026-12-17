# SENSOR-LINK-83 · STM32가 속도 보정을 중단한 이유를 USB에 남기기

> 후속 [84회차 실측](../2026-12-17_sensor_link_84/README.md)에서 STM32 빌드와 다운로드를 완료했다. 새 진단에 `queued`가 기록됐다. 아래는 적용 전 검증 기록이다.

**STM32 저장본 PC 검증 완료 · 보드 빌드 전**　[82회차](../2026-12-17_sensor_link_82/README.md)에서 P 320 CPS가 두 번 멈췄다. 화면에는 둘 다 `rx_update`가 떴다. 같은 화면이 나와도 실제로 어디서 막혔는지 알 수 있도록 STM32의 USB에 한 줄을 추가한다.

|USB에 표시되는 예|뜻|
|---|---|
|`reports=43,why=short,len=1,queued=0`|43번 보고한 뒤 다음 명령을 한 글자만 읽었다.|
|`reports=43,why=queued,len=11,queued=1`|11글자를 읽었고 한 글자가 더 도착해서 처리를 기다리고 있다.|
|`why=timeout`, `age_ms=6`|보정을 한 번 보류한 뒤 정해진 5 ms가 지났다.|

위 값은 PC에서 만든 예다. 실물에서 어떤 조건이 발생했는지는 아직 모른다. 이번 변경은 중단 원인을 찾기 위한 것이다. 중단을 줄이거나 시험을 더 오래 이어 가도록 설정하지 않는다.

아래 세 곳은 사용자가 입력을 마쳤다. 헤더의 `uint16_t` 오타는 수정됐다. `main.c`에서 USB 코드 앞뒤 빈 줄 두 개만 검증안과 다르다. PC 검사기는 이 형태도 허용하며 실제 컴파일에는 저장한 코드를 그대로 쓴다. [저장본 검사 결과](installed/)의 CSV 14개가 모두 검증안과 일치했다.

## 1. 헤더에 USB 기록을 가져오는 함수 선언 추가

[Core/Inc/uart_mvp_protocol.h 17행](../../../../03_Firmware/stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h#L17)의 `void uart_mvp_speed_snapshot(...);` 바로 아래 18~20행에 다음 세 줄을 추가했다. 공중 시험과 USB 진단을 모두 켰을 때만 사용한다.

```c
#if TMR_LINK_DIAGNOSTICS_ENABLED
uint16_t uart_mvp_take_rx_trace(char *line, uint16_t capacity);
#endif
```

## 2. 중단 순간의 값을 저장하도록 두 함수 교체

[Core/Src/uart_mvp_protocol.c 1274~1391행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1274)에 중단 기록과 판정 코드를 넣었다. 변경 전 1274~1337행의 `keep_prefix81()`과 `apply68()`이 교체 대상이었다. 다음 함수 `preview_message()`는 그대로다.

기존에는 유지 명령을 읽는 도중 보정을 한 번 미룰 수 있는지 예·아니오만 구분했다. 이제 `keep_block83()`이 거절 사유를 돌려준다. `NULL`이면 기존 보류 규칙을 그대로 사용한다. 중단할 때 `rx_abort83()`이 제어 상태가 지워지기 전에 당시 숫자를 저장하고 기존 `bench_fault()`를 호출한다. 제어 경로에서 USB 전송을 기다리지 않는다.

```c
/* Foreground only. Keep the decision inputs until USB is ready. */
#if TMR_LINK_DIAGNOSTICS_ENABLED
static struct {
    const char *why;
    uint32_t arm, tick, age, waiting;
    unsigned reports, len, queued, held;
} rx83;

uint16_t uart_mvp_take_rx_trace(char *line, uint16_t capacity)
{
    if (!rx83.why || s_state == ROBOT_ARMED || !line || !capacity) return 0U;
    int n = snprintf(line, capacity,
        "RX_UPDATE,arm=%lu,t_ms=%lu,reports=%u,why=%s,len=%u,queued=%u,"
        "age_ms=%lu,held=%u,waiting=%lu\r\n",
        (unsigned long)rx83.arm, (unsigned long)rx83.tick, rx83.reports,
        rx83.why, rx83.len, rx83.queued, (unsigned long)rx83.age,
        rx83.held, (unsigned long)rx83.waiting);
    if (n <= 0 || n >= capacity) return 0U;
    rx83.why = NULL;
    return (uint16_t)n;
}
#endif

static bool rx_abort83(uint32_t now, const char *why, unsigned queued, uint32_t age)
{
#if TMR_LINK_DIAGNOSTICS_ENABLED
    rx83.why = why;
    rx83.arm = preview.arm;
    rx83.tick = now;
    rx83.age = age;
    rx83.waiting = speed.waiting_keep;
    rx83.reports = reports69;
    rx83.len = s_line_len;
    rx83.queued = queued;
    rx83.held = speed.held;
#else
    (void)why;
    (void)queued;
    (void)age;
#endif
    bench_fault(DUTY_RX_UPDATE, 0U, now);
    return false;
}

/* NULL permits the same one-sample hold as before. No lease renewal. */
static const char *keep_block83(unsigned queued)
{
    if (queued) return "queued";
    if (s_line_len < 2U) return "short";
    if (preview.seq == UINT32_MAX) return "seq_limit";
    char expected[56];
    int n = snprintf(expected, sizeof expected, "%c,5,%d,DUTY_KEEP,seq=%lu,arm=%lu",
                     mode70, tag69, (unsigned long)preview.seq + 1UL,
                     (unsigned long)preview.arm);
    if (n <= 0 || (size_t)n >= sizeof expected || s_line_len > (size_t)n ||
        memcmp(s_line, expected, s_line_len)) return "prefix";
    return NULL;
}

static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now)
{
    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    const bool changed = left != expected68(&preview.trial, &speed, 0) ||
                         right != expected68(&preview.trial, &speed, 1);
    const bool pending = s_line_len || ring_buffer_available(&s_rx_rb);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
    } else {
        if (speed.waiting_keep) {
            uint32_t age = now - speed.loop.window_ms;
            if (age > 5U || preview.seq != speed.waiting_keep) {
                unsigned queued = ring_buffer_available(&s_rx_rb);
                const char *why = age > 5U ? "timeout" : keep_block83(queued);
                if (why) return rx_abort83(now, why, queued, age);
            } else {
                proposed.waiting_keep = 0U;
            }
        }
        const bool update = speed.tracking && proposed.tracking &&
                            proposed.loop.result.status == P67_COMPUTED;
        if (update) proposed.held = false;
        if (pending && (changed || proposed.tracking != speed.tracking)) {
            if (proposed.tracking != speed.tracking || !speed.tracking) {
                duty_reason_t reason = proposed.tracking != speed.tracking ?
                                       DUTY_RX_ATTACH : DUTY_RX_START;
                bench_fault(reason, 0U, now);
                return false;
            }
            uint32_t age = now - proposed.loop.window_ms;
            unsigned queued = ring_buffer_available(&s_rx_rb);
            const char *why = !update ? "no_update" :
                              !reports69 ? "first" :
                              mode70 == MODE70_OFF ? "off" :
                              speed.held ? "repeat" :
                              age > 5U ? "old_sample" : keep_block83(queued);
            if (why) return rx_abort83(now, why, queued, age);
            /* Advance the sample, keep the applied pair and freeze I. */
            proposed.loop.result.pm[0] = speed.loop.result.pm[0];
            proposed.loop.result.pm[1] = speed.loop.result.pm[1];
            proposed.ctl = speed.ctl;
            proposed.waiting_keep = preview.seq + 1U;
            proposed.held = true;
        } else if (changed && (left < -100 || left > 100 || right < -100 || right > 100 ||
                   !preview_live(HAL_GetTick()) || motor_output_set_signed(left, right) != HAL_OK)) {
            bench_fault(DUTY_OUTPUT, 0U, now);
            return false;
        }
    }
    if (pending && next.phase == DUTY_DONE) return false;
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}
```

## 3. USB가 비었을 때 진단 한 줄 보내기

[Core/Src/main.c 711~724행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/main.c#L711)의 `link_diagnostics_process()`에서 USB 준비 확인 직후, 자이로 전송 직전에 추가했다. `USER CODE BEGIN 0` 안이다.

```c
#if TMR_DUTY_BENCH_ENABLED
  static uint16_t rx_len;
  bool retry = rx_len != 0U;
  if (!retry) rx_len = uart_mvp_take_rx_trace(line, sizeof line);
  if (rx_len) {
    if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, rx_len) == HAL_OK) {
      rx_len = 0U;
    } else {
      ++link_usb_errors;
      if (retry) rx_len = 0U;
    }
    return;
  }
#endif
```

기존 `line[224]`와 비동기 USB 전송을 쓴다. 포트가 다른 데이터를 보내는 중이면 원래의 준비 확인 코드가 먼저 돌아간다. 전송을 시작하지 못하면 다음 기회에 한 번 재시도하고, 두 번 실패하면 오류 수를 늘린 뒤 다음 기록으로 넘어간다. 진단은 한 건만 보존한다. USB가 오래 막힌 채 다른 시험을 하면 이전 기록이 덮일 수 있다. 전송 중 재부팅하거나 USB를 분리해도 기록을 잃을 수 있다.

## 로그 읽는 법

- `arm`은 구동 허가 번호, `t_ms`는 STM32가 중단 판단에 사용한 시각, `reports`는 그때까지 STM32가 생성한 보정 보고 횟수다. 브라우저 시각과 직접 빼지 않는다.
- `len`은 지금까지 읽은 명령의 바이트 수다. `queued`는 판단할 때 수신 대기열에 남은 바이트 수다. 이 명령은 영문과 숫자 등 ASCII를 써서 한 글자가 1바이트다.
- `age_ms`는 해당 속도 표본 시각부터 판단까지의 시간이다. `held=1`은 직전 보정 기회에 기존 출력을 유지했다는 뜻이다. `waiting`이 0이 아니면 아직 확인해야 하는 유지 명령 번호다.
- `prefix`는 예상 명령 앞부분과 불일치, `seq_limit`은 다음 번호를 만들 수 없는 상태다. `repeat`는 연달아 두 번 보류가 필요한 경우, `old_sample`은 보류를 시도할 때부터 표본이 5 ms를 넘긴 경우다. `first`는 첫 보정, `off`는 보정 꺼짐, `no_update`는 새 보정 결과 없음이다. 조건이 겹치면 코드가 먼저 판정한 사유 하나만 표시한다.

## PC에서 확인한 범위

- 81회차의 [기존 검사 1,899건](../2026-12-17_sensor_link_81/installed/)과 결과표 12개가 모두 일치했다. 82회차의 [모의 수신 20건](replay82.csv)도 보고 횟수·판정·출력 0 시점이 그대로였다.
- [USB 진단 검사 50건](usb83.csv)에는 위 20건과 기존 중단 사례 26건이 포함된다. 정상 완료와 다른 중단에는 `RX_UPDATE`가 출력되지 않았다. 첫 글자, 대기열, 5 ms 초과, 연속 보류, 잘못된 앞부분, 첫 보정 중단을 구분했다. 모의 USB에 진단을 제출할 때마다 양쪽 PWM 레지스터가 0이었다.
- USB가 바쁜 조건에서 모의 시각 3,198 ms에 양쪽 PWM이 0이 됐고, 3,330 ms에 중단 당시 값을 전송했다. 첫 송신 실패 후에는 한 번만 기록됐다. 두 번 모두 실패시킨 경우에는 진단이 누락되고 엔코더 기록이 이어졌다. USB 진단을 끄고도 중단과 정상 완료 2건을 확인했다.
- PC는 입력 시점과 모의 전송을 제어한다. 실제 보드의 인터럽트 처리 시간, USB 수신 여부와 실물 중단의 원인은 아직 확인할 수 없다.

[검사 코드](../../../../03_Firmware/tests/speed_guard_77/check83.py)를 프로젝트 루트에서 실행한다. [검증안 해시](expected.json)와 [저장본 해시](installed/expected.json)는 줄바꿈을 LF로 읽어 계산한다.

```sh
python3 -B 03_Firmware/tests/speed_guard_77/check83.py --installed
```

**다음 단계**　사용자가 CubeIDE에서 `stm32_uart_mvp`만 빌드한다. ESP32, 속도 제어 계수, PWM 상한, 정지 조건은 그대로다. MCU 빌드·다운로드·실물 측정은 아직 하지 않았다. 이후 실물에서 같은 중단이 발생하면 USB 기록 한 줄을 결과 화면과 대조한다. 정상 완료 시에는 이 진단 줄이 나오지 않는다.
