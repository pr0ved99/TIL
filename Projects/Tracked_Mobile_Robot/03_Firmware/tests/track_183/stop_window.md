# TRK183 · 첫 정지 표본을 1초까지 기다리는 변경

**변경 후 실측**　[카펫 16회](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md) 모두 정지 증거를 확보했다. DISARM 회신부터 첫 표본까지 233~646 ms가 걸렸으며 14회는 300 ms를 넘었다. 아래 기한 기준은 전송 시점이다.

2026-12-29 · ESP32 소스에 반영 · [통합 시험 안내](README.md) · [공중 동시 구동 원본](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/air_pivot_12/README.md)

## 결정과 근거

공중에서 좌 +12%·우 −12%로 구동한 두 회차 모두 STM32는 순변위 한계에서 출력을 껐다. ESP32는 DISARM 회신을 받았지만 정지 증거를 두 표본까지 모으지 못했다. 1회차는 회신 206 ms 뒤에도 +50 / −20 CPS였다. 추가 회차에는 회신 287 ms 뒤 양쪽 0이 관측됐다. 당시 ESP32가 이 표본을 언제 처리했는지는 알 수 없다.

TRK183에서 첫 유효 표본의 기한을 300 ms에서 1초로 늘린다. 1초는 시험자가 정한 관찰 상한이다. 정지 근거가 먼저 갖춰지면 바로 결과를 내고, 기한을 넘기면 ‘정지 미확인’을 유지한다. STM32의 PWM 차단 시점과 구동 중 명령 유효시간, 속도·변위 제한은 그대로다.

| 단계 | 기준 시점과 기한 | 판정 |
|---|---|---|
| DISARM 회신 | ESP32 전송 후 300 ms 미만 | 회신이 없으면 기존대로 미확인 |
| 첫 정지 표본 | 같은 전송 후 1,000 ms 미만 | 회신 이후 같은 시험의 유효한 좌우 PWM·CPS 0 표본 |
| 두 번째 표본 | 같은 전송 후 1,100 ms 미만 | STM32 표본 시각이 첫 표본보다 정확히 100 ms 뒤이고 양쪽 누계가 그대로일 때 확인 |
| 화면 | 브라우저의 종료 처리 시작 후 1,200 ms 미만 | 회신과 두 표본의 증거 및 현재 좌우 0을 확인한 경우에만 성공 표시 |

회신 수신 때 ESP32의 타이머를 다시 시작하지 않는다. STM32 표본 시각은 같은 MCU가 보낸 회신 시각을 기준으로 별도 확인한다. 첫 표본이 1초 직전에 오더라도 두 번째 표본을 받을 수 있게 한 주기를 추가했다. 이때 누계가 바뀌면 새 첫 표본을 1초 이후에 등록할 수 없다. 정지 확인과 드라이버 전원 차단 여부는 별개다.

## 함수별 기존 코드와 교체 코드

기준은 `69f52b66`이다. 세 블록 모두 소스에 적용했다. 화면은 ESP32에 포함되므로 같은 빌드로 반영된다.

### 1. `stop_timeout_ms()` · [bench/bench_trial.inc](../../esp32_wifi_link/main/bench/bench_trial.inc#L419-L433)

<details>
<summary>기존 코드</summary>

```c
static uint32_t stop_timeout_ms(void)
{
    return dp.phase == DP_STOP_TEL && dp.off_seen ? 500U : WIFI_CONTROL_STOP_CONFIRM_MS;
}
```

</details>

- **역할** 정지 단계와 첫 표본 보유 여부에 따라 현재 기한을 반환한다.
- **연결** `check_bench_deadlines()`가 전송 후 경과 시간과 비교하고, `air48_stopped_locked()`가 표본 시각 검증에 쓴다.
- **변경** 기존에는 첫 정지 표본이 있어야만 기한이 300 ms에서 500 ms로 늘어났다. TRK183은 회신을 받은 뒤 첫 표본을 최대 1초 기다리고 유효한 첫 표본이 남아 있을 때만 100 ms를 더 허용한다. 다른 프로필의 기존 분기는 유지한다.
- **교체 범위** [기존 419~422행](https://github.com/pr0ved99/TIL/blob/69f52b664d36d7954391c60160557336722115ab/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_trial.inc#L419-L422)을 포함한다. 함수 전체를 교체한다. 위의 `keep_due()`와 아래의 `check_bench_deadlines()`는 유지한다.

```c
#if TMR_TRACK183_ENABLED
enum { TRK183_FIRST_ZERO_MS = 1000U };
#endif

static uint32_t stop_timeout_ms(void)
{
    if (dp.phase != DP_STOP_TEL) return WIFI_CONTROL_STOP_CONFIRM_MS;
#if TMR_TRACK183_ENABLED
    /* Both deadlines run from the DISARM write. Allow one more TEL period
     * only to complete a pair that started inside the first second. */
    return TRK183_FIRST_ZERO_MS + (dp.have_zero ? 100U : 0U);
#else
    return dp.off_seen ? 500U : WIFI_CONTROL_STOP_CONFIRM_MS;
#endif
}
```

### 2. `air48_stopped_locked()` · [bench/link44.inc](../../esp32_wifi_link/main/bench/link44.inc#L487-L518)

<details>
<summary>기존 코드</summary>

```c
static void air48_stopped_locked(const stm_telemetry_t *t, uint64_t now)
{
    if (dp.phase != DP_STOP_TEL) return;
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (pair41.restart || !t->valid || !t->encoder_valid || t->encoder_arm_valid ||
        t->t_ms - t->encoder_t_ms > 20U || t->last_seq != bench_command_sequence() ||
        t->t_ms - dp.last_ack_tick >= stop_timeout_ms() ||
        t->encoder_t_ms - dp.last_ack_tick >= stop_timeout_ms() ||
        !telemetry_is_stopped(t) || (strcmp(t->state, "DISARMED") && strcmp(t->state, "FAULT")))
        return;
    if (t->err != dp.err || t->drop != dp.drop || strcmp(t->state, "DISARMED"))
        cancel_bench_trial("stop_inputs");
    dp.off_seen = true;
    dp.last_tel_tick = t->t_ms;
    if (previous && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U &&
        t->left_count == dp.zero_left && t->right_count == dp.zero_right) {
        dp.phase = DP_ABORTED;  /* terminal link state, result also requires DONE */
        return;
    }
    dp.zero_left = t->left_count;
    dp.zero_right = t->right_count;
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
}
```

</details>

- **역할** DISARM 회신 뒤 받은 텔레메트리에서 같은 시험의 연속 정지 표본 두 개를 확인한다.
- **연결** `link44_tel_locked()`가 STM32 표본과 ESP32 수신 시각을 전달한다. 성공하면 `DP_ABORTED` 상태에서 `proof47`에 두 시각이 기록된다.
- **변경** 기존 코드는 이전 표본을 지운 다음 기한을 조회했다. 새 기한은 첫 표본 보유 여부에 따라 달라지므로 먼저 읽는다. 두 번째 표본 검증을 통과하지 못하면 1초 안에서만 다음 쌍을 시작할 수 있다.
- **교체 범위** [기존 487~512행](https://github.com/pr0ved99/TIL/blob/69f52b664d36d7954391c60160557336722115ab/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/link44.inc#L487-L512)을 포함한다. 함수 전체를 교체한다. 위 설명과 함수 다음의 `#endif`는 유지한다.

```c
static void air48_stopped_locked(const stm_telemetry_t *t, uint64_t now)
{
    if (dp.phase != DP_STOP_TEL) return;
    const uint32_t limit = stop_timeout_ms();
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (pair41.restart || !t->valid || !t->encoder_valid || t->encoder_arm_valid ||
        t->t_ms - t->encoder_t_ms > 20U || t->last_seq != bench_command_sequence() ||
        t->t_ms - dp.last_ack_tick >= limit ||
        t->encoder_t_ms - dp.last_ack_tick >= limit ||
        !telemetry_is_stopped(t) || (strcmp(t->state, "DISARMED") && strcmp(t->state, "FAULT")))
        return;
    if (t->err != dp.err || t->drop != dp.drop || strcmp(t->state, "DISARMED"))
        cancel_bench_trial("stop_inputs");
    dp.off_seen = true;
    dp.last_tel_tick = t->t_ms;
    if (previous && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U &&
        t->left_count == dp.zero_left && t->right_count == dp.zero_right) {
        dp.phase = DP_ABORTED;  /* terminal link state, result also requires DONE */
        return;
    }
#if TMR_TRACK183_ENABLED
    /* A broken pair cannot restart in the extra 100 ms. */
    if (now - dp.sent_at >= TRK183_FIRST_ZERO_MS ||
        t->t_ms - dp.last_ack_tick >= TRK183_FIRST_ZERO_MS) return;
#endif
    dp.zero_left = t->left_count;
    dp.zero_right = t->right_count;
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
}
```

### 3. `ws.onmessage` · [ui/track183.inc](https://github.com/pr0ved99/TIL/blob/9f4587aa45325866e0e44dc10e7f45aef50c1544/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L374-L380)

<details>
<summary>기존 코드</summary>

```c
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
    "    const p=x.proof47,u=n=>Number.isInteger(n)&&n>=0&&n<=4294967295;\n"
    "    if(!p||p.stage!==3||!positive(p.stm)||!positive(p.stop)||![p.ack,p.first,p.second].every(u)||\n"
    "       ((p.first-p.ack)>>>0)>=400||((p.second-p.first)>>>0)!==100||!zero(x))return finish('정지 미확인');\n"
    "    const why=x.reason==='released'&&record.stopInput?record.stopInput:x.reason;\n"
    "    return finish('종료 · '+why+' · 정지 확인',true);\n"
    "  }\n"
```

</details>

- **역할** 브라우저가 ESP32에서 받은 시험 상태와 정지 근거를 해석해 결과와 JSON을 갱신한다.
- **연결** `pv_state`의 `proof47`과 현재 출력을 읽고 `finish()`가 화면과 `stopConfirmed`를 확정한다.
- **변경** 화면 자체의 400 ms 검사를 그대로 두면 ESP32가 수락한 늦은 표본도 거부된다. 첫 시각만 1,000 ms 미만으로 맞추고 100 ms 간격, 현재 좌우 정지, 32비트 시각 차 검사는 유지한다.
- **교체 범위** [기존 374~380행](https://github.com/pr0ved99/TIL/blob/69f52b664d36d7954391c60160557336722115ab/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L374-L380)을 포함한다. 종료 결과를 해석하는 조건문 전체를 교체한다. 앞의 `LINK_STOP`과 뒤의 `LINK` 검사는 유지한다.

```c
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
    "    const p=x.proof47,u=n=>Number.isInteger(n)&&n>=0&&n<=4294967295;\n"
    "    if(!p||p.stage!==3||!positive(p.stm)||!positive(p.stop)||![p.ack,p.first,p.second].every(u)||\n"
    "       ((p.first-p.ack)>>>0)>=1000||((p.second-p.first)>>>0)!==100||!zero(x))return finish('정지 미확인');\n"
    "    const why=x.reason==='released'&&record.stopInput?record.stopInput:x.reason;\n"
    "    return finish('종료 · '+why+' · 정지 확인',true);\n"
    "  }\n"
```

## 확인 결과

- [PC 검사](test_track183.py)에서 TRK183 72건, 수동·지면 348건, 공중·모니터 159건이 통과했다. 회신 누락은 300 ms, 좌우 0 미도달은 1초 경계에서 미확인으로 끝났다. 두 번째 표본의 누계가 바뀌어도 미확인이다.
- PC에서 ESP32 판정 함수에 999·1,099 ms의 정지 표본을 넣으면 확인됐다. 첫 표본이 1,000 ms이거나 두 번째가 1,100 ms이면 미확인이다.
- 저장된 속도와 누계를 시각 순으로 대입하면 1회차는 회신 후 406·506 ms, 추가 회차는 487·587 ms 쌍으로 확인됐다. 빠진 387 ms 표본은 보충하지 않았다. PC 재생은 STM32 회신 이후 경과 시간을 ESP32 전송 이후 경과 시간과 같게 둔 모의 조건이다. 변경 전 두 회차의 실제 수신 시각은 미확인이다.
- 이 변경은 [무선 기록 기능](wireless.md)과 함께 설치했다. [정지 상태 실측](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/wifi_idle/README.md)에는 주행 종료가 없었다. 실물 판정 기준은 같은 회차 JSON의 `proof47.stage=3`, 첫 표본과 회신의 차이 1,000 ms 미만, 두 표본의 차이 100 ms, 좌우 PWM·CPS 0과 누계 유지, `stopConfirmed=true`가 일치하는 것이다.
