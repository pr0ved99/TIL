# SENSOR-LINK 62 · 공중 시험의 정지 확인

수정할 파일은 ESP32의 [wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c) 하나다. 아래 7개는 한 번에 반영할 변경이다. **1번부터 7번까지 원본 아래쪽에서 위쪽 순서로 교체한 뒤 한 번 저장한다.** 이렇게 하면 남은 행 번호가 그대로다. 각 코드 블록 전체가 교체 후 모습이다. 블록은 서로 의존하므로 중간 상태로 빌드하지 않는다.

**정지 보고를 한 번 더 확인하는 이유**　실제 기록 28건 중 4건에서 속도가 0으로 표시된 직후 다시 움직임이 잡혔다. 해제 명령을 보내는 시점은 그대로 둔다. 승인과 출력 0 보고가 송신 시작부터 300 ms 미만에 도착했을 때만 총 500 ms 미만까지 기다린다. 같은 해제 명령에 대해 100 ms 간격으로 양쪽 출력·속도가 0이고 두 카운트가 각각 같아야 한다. 500 ms에 도달하면 정지 미확인으로 잠긴다.

**적용 범위**　공중에 고정한 저속 시험과 해당 화면·기록기만 바뀐다. STM32와 일반 조종, 100‰ 상한은 유지한다. [PC 재생 결과와 한계](../../../assets/logs/sensor_design/2026-12-16_sensor_link_62/README.md)

| 순서 | 원본 범위 | 교체할 시작과 끝 |
|---|---|---|
| 1 | [4529~4535](../../esp32_wifi_link/main/wifi_link_main.c#L4529) | `if (!stm_parse_tel(line, &parsed))`부터 해당 조건문 끝까지. 다음 `parsed.rx_ms`는 남긴다. |
| 2 | [4398~4415](../../esp32_wifi_link/main/wifi_link_main.c#L4398) | `trace58_after_locked` 안의 `if (dp.phase >= DP_PASS && !(r->flags & TR_DECIDED))`부터 함수의 마지막 `}`까지. 다음 `preview_tel_locked`는 남긴다. |
| 3 | [4246~4282](../../esp32_wifi_link/main/wifi_link_main.c#L4246) | `/* SENSOR-LINK 59. Observation only.` 주석부터 `trace58_append` 함수 끝까지. 다음 `/* A queued selection`은 남긴다. |
| 4 | [4018~4076](../../esp32_wifi_link/main/wifi_link_main.c#L4018) | `/* Even a correct preview` 주석부터 `dp_tel` 함수 끝까지. 다음 `/* Lifted bench /ws.`는 남긴다. |
| 5 | [3868~3884](../../esp32_wifi_link/main/wifi_link_main.c#L3868) | `static void dp_expire(uint64_t now)` 함수 전체. 다음 `dp_step`은 남긴다. |
| 6 | [3579~3592](../../esp32_wifi_link/main/wifi_link_main.c#L3579) | `preview_write`의 선언 바로 아래 `static struct {`부터 `} dp;`까지. |
| 7 | [603~616](../../esp32_wifi_link/main/wifi_link_main.c#L603) | 공중 시험 화면의 `function tick()` 문자열 전체. 다음 `$('arm').onclick`은 남긴다. |

저장한 뒤 `확인해봐`라고 알려주면 실제 파일을 다시 읽고 아래 PC 검사를 실행한다. 이 단계에서 플래시와 구동은 진행하지 않는다.

## 1. 원본 4529~4535행 · 거부된 TEL이 두 정지 보고 사이에 끼면 첫 보고를 지운다

```c
    if (!stm_parse_tel(line, &parsed)) {
#if TMR_ESP_DUTY_BENCH_ENABLED
        dp.have_zero = false;
        dp_cancel("invalid_tel");
#endif
        ESP_LOGW(TAG, "STM TEL rejected: %s", line);
        return;
    }
```

## 2. 원본 4398~4415행 · trace58_after_locked 끝부분에서 확정에 사용한 두 시각을 기록한다

```c
    if (r->flags & TR_DECIDED) return;
    if (tel && before == DP_STOP_TEL && dp.off_seen && !(r->flags & TR_OFF)) {
        r->flags |= TR_OFF;
        r->off_stm = tel->t_ms;
        r->off_esp = (uint32_t)now;
    }
    if (dp.phase < DP_PASS) return;
    r->flags |= TR_DECIDED;
    r->end_esp = (uint32_t)now;
    if (!tel || before != DP_STOP_TEL ||
        (dp.phase != DP_PASS && dp.phase != DP_ABORTED)) return;

    /* Both STM times are offsets from the DISARM ACK, each under 500 ms.
     * end_esp is also the processing time of the second zero report. */
    r->flags |= TR_ZERO;
    if (dp.zero_left == tel->left_count) r->flags |= TR_LEFT_SAME;
    if (dp.zero_right == tel->right_count) r->flags |= TR_RIGHT_SAME;
    r->pair_stm = ((dp.zero_tick - r->ack_stm) << 16) | (tel->t_ms - r->ack_stm);
    r->zero_esp = (uint32_t)dp.zero_at;
}
```

## 3. 원본 4246~4282행 · 기록기 전용 필드 이름과 비트 정의를 바꾼다

```c
/* SENSOR-LINK 62. Observer only, under s_stm_lock. The existing hook
 * names are retained. TR_ZERO now means a completed pair in t62. */
enum {
    TR_ARM = 1, TR_REPORT = 2, TR_INVALID = 4, TR_SKIPPED = 8,
    TR_WRITE = 16, TR_ACK = 32, TR_OFF = 64, TR_ZERO = 128,
    TR_DECIDED = 256, TR_LEFT_SAME = 512, TR_RIGHT_SAME = 1024,
    TR_PHASE_SHIFT = 12, TR_PHASE_MASK = 0xf000
};
_Static_assert(DP_ARM == 2 && DP_ZERO == 3 && DP_START == 4, "t62 phase codes");

typedef struct {
    uint32_t flags, seq, arm_stm, arm_esp, tel_stm, enc_stm, tel_esp;
    uint32_t write_esp, ack_stm, ack_esp, off_stm, off_esp;
    uint32_t pair_stm, zero_esp, end_esp;
} trace58_t;
static trace58_t pv_trace;

static int trace58_append(const trace58_t *r, char *dst, size_t size, int len)
{
    /* 4 flag digits + fourteen 32-bit words. Keep the original JSON on overflow. */
    enum { EXTRA = 125 };
    if (!r->seq || !(r->flags & TR_DECIDED) || len <= 0 ||
        (size_t)len >= size || size - (size_t)len <= EXTRA || dst[len-1] != '}') {
        return len;
    }
    int n = snprintf(dst + len - 1, size - (size_t)len + 1,
        ",\"t62\":\"%04" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32
        "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "%08" PRIx32 "\"}",
        r->flags, r->seq, r->arm_stm, r->arm_esp, r->tel_stm, r->enc_stm, r->tel_esp,
        r->write_esp, r->ack_stm, r->ack_esp, r->off_stm, r->off_esp,
        r->pair_stm, r->zero_esp, r->end_esp);
    if (n == EXTRA + 1) return len + EXTRA;
    dst[len-1] = '}';
    dst[len] = 0;
    return len;
}
```

## 4. 원본 4018~4076행 · dp_tel에서 같은 해제 명령의 연속 두 보고를 확인한다

```c
/* Lifted bench only. A matching DISARM ACK and a fresh zero-output TEL
 * must arrive within the original limit before pair verification can extend it. */
static void dp_tel(const stm_telemetry_t *t, uint64_t now)
{
    dp_expire(now);
    if (!dp_active()) return;
    /* Any rejected TEL breaks the pair, including the early returns below. */
    const bool previous_zero = dp.have_zero;
    dp.have_zero = false;
    uint32_t elapsed = t->t_ms - dp.last_tel_tick;
    /* A queued TEL can predate a point. Use its STM time to distinguish
     * that one old sample from an unexpected motor output. */
    int expected=0;
    if (dp.phase==DP_KEEP1 || dp.phase==DP_RESULT) {
        expected=dp.point_value;
        if (dp.points && t->t_ms-dp.point_tick>INT32_MAX &&
            dp.point_tick-t->t_ms<=50U) expected=dp.previous_value;
    }
    bool stopping=dp.phase==DP_STOP || dp.phase==DP_STOP_TEL;
    bool matches=dp_output_matches(t,expected);
    if (stopping && !strcmp(t->state,"ARMED") && dp.phase==DP_STOP)
        matches=matches || dp_output_matches(t,dp.point_value);
    if (!elapsed || elapsed>INT32_MAX || !t->valid || t->vx_mmps || t->w_mradps ||
        !matches || (dp.phase<=DP_START && !dp_zero(t))) {
        dp_cancel("bad_tel");
        return;
    }
    /* ARM invalidates the preceding sample. That one transient TEL cannot
     * authorize START, refresh freshness, or mask nonzero output or a fault. */
    if (!t->encoder_valid) {
        if (dp.phase == DP_ZERO && t->t_ms - dp.arm_tick < 5U &&
            !strcmp(t->state,"ARMED") && t->last_seq == dp.base+1U &&
            !t->encoder_arm_valid && !t->encoder_arm_seq &&
            t->drop == dp.drop && t->err == dp.err) return;
        dp_cancel("invalid_encoder");
        return;
    }
    dp.last_tel_tick = t->t_ms;
    dp.last_tel_at = now;
    if (t->drop != dp.drop || t->err != dp.err) {
        dp_cancel("uart_error");
        if (dp.phase == DP_STOP_TEL) {
            /* Reject this report. Later clean reports can only prove an abort. */
            dp.drop = t->drop;
            dp.err = t->err;
            return;
        }
    }
    if (!strcmp(t->state, "FAULT")) dp_cancel("fault");
    if (dp.phase >= DP_START && dp.phase < DP_STOP) {
        const uint32_t age = t->encoder_t_ms - dp.arm_tick;
        if (dp.phase == DP_RESULT && !strcmp(t->state,"DISARMED")) {
            dp_cancel("no_result");
        } else if (strcmp(t->state,"ARMED") || !t->encoder_arm_valid ||
            t->encoder_arm_seq != dp.base+1U || t->t_ms-t->encoder_t_ms > 20U ||
            !age || age > INT32_MAX) {
            dp_cancel("arm_sample");
        } else if (dp.phase == DP_START && !dp.waiting &&
                   t->last_seq == dp.base+2U && t->t_ms-dp.last_ack_tick < 200U) {
            dp.sample_ready = true;
        }
    }
    if (dp.phase != DP_STOP_TEL) return;
    const uint32_t limit = dp_stop_limit();
    if (strcmp(t->state, "DISARMED") || strcmp(t->reason, "DISARM") ||
        t->last_seq != dp.base + 4095U || t->left_pwm || t->right_pwm ||
        t->t_ms - dp.last_ack_tick >= limit || t->t_ms - t->encoder_t_ms > 20U ||
        t->encoder_t_ms - dp.last_ack_tick >= limit ||
        now < t->rx_ms || now - t->rx_ms >= WIFI_CONTROL_TEL_MS) return;

    dp.off_seen = true;
    if (!dp_zero(t)) return;
    if (previous_zero && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U &&
        t->left_count == dp.zero_left && t->right_count == dp.zero_right) {
        dp.phase = dp.calculated && !dp.failure ? DP_PASS : DP_ABORTED;
        return;
    }
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
    dp.zero_left = t->left_count;
    dp.zero_right = t->right_count;
}
```

## 5. 원본 3868~3884행 · dp_expire에서 해제 전송 시각 기준의 기한을 적용한다

```c
static uint32_t dp_stop_limit(void)
{
    return dp.phase == DP_STOP_TEL && dp.off_seen ? 500U : WIFI_CONTROL_STOP_CONFIRM_MS;
}

static void dp_expire(uint64_t now)
{
    if (!dp_active()) return;
    if (dp.phase >= DP_STOP) {
        if (dp.waiting && now - dp.sent_at >= dp_stop_limit()) {
            dp_cancel("stop_timeout");
            dp.phase = DP_UNCONFIRMED;
        }
        return;
    }
    if (now - dp.last_tel_at >= WIFI_CONTROL_TEL_MS) dp_cancel("stale_tel");
    else if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_ACK_MS) dp_cancel("ack_timeout");
    else if (dp.phase == DP_START && !dp.waiting && now-dp.sent_at >= 200U)
        dp_cancel("sample_timeout");
    else if (dp.phase>=DP_KEEP1 && now-(dp.points ? dp.point_at : dp.start_at)
             >=point_deadline()+150U) dp_cancel("point_timeout");
}
```

## 6. 원본 3579~3592행 · dp에 첫 보고의 시각과 양쪽 카운트를 보관한다

```c
static struct {
    dp_phase_t phase;
    dp_plan_t plan;
    uint32_t base, arm_tick, start_tick, last_ack_tick, last_tel_tick, drop, err;
    uint64_t sent_at, start_at, last_tel_at;
    bool waiting, calculated, sample_ready;
    int expected;
    uint32_t point_tick, points, keeps, sides, since;
    bool quiet, echoed;
    int point_value, previous_value;
    uint64_t point_at;
    uint64_t misses; // bit 0 = 40‰, bit 60 = 100‰. Only completed search steps count.
    const char *failure;
    bool off_seen, have_zero;
    uint32_t zero_tick;
    uint64_t zero_at;
    int64_t zero_left, zero_right;
} dp;
```

## 7. 원본 603~616행 · 공중 시험 화면에서 해제 후 결과를 기다리는 여유만 200 ms 늘린다

```c
    "  function tick(){\n"
    "    if(stage==='done')return;\n"
    "    if(finalAt!==null && now()-finalAt>=150)return invalid('마지막 응답 확인 시간 초과');\n"
    "    if(now()-last>=150){\n"
    "      if(selection && stage==='running')release('상태 수신 지연');\n"
    "      if(selection && now()-last>=350)return lost('상태 수신 지연 '+Math.floor(now()-last)+' ms');\n"
    "      if(stage==='primed')release();\n"
    "      $('speed').textContent=$('pwm').textContent='— / —';\n"
    "      controls();\n"
    "    }\n"
    "    if(stage==='running' && now()-start>=deadline())release('시험 시간 초과');\n"
    "    if(stage==='running' && now()-lastKey>=1200)release('키 반복 끊김');\n"
    "    if(selection && now()-start>=deadline()+(released?650:450))lost('시험 시간 초과');\n"
    "  }\n"
```

## 저장 후 확인

프로젝트 루트 `Projects/Tracked_Mobile_Robot` 기준이다. 실제 저장 파일이 검증본과 다르면 검사를 멈춘다. 아래 명령은 임시 디렉터리에 PC 모형만 만든다.

```bash
python3 -B 03_Firmware/tests/duty_bench_candidate/review62.py --check-saved --browser --single
```

- `ESP32 on disk: 62 exact`가 나오고 오류 없이 끝나야 한다. 정상 완료와 키 해제는 각각 완료·중단으로 유지되고, 승인 누락과 상태 누락은 300 ms에 정지 미확인이어야 한다.
- 화면 상단은 기존 `SENSOR-LINK 55`를 유지한다. 새 버전 여부는 헤더만 보고 구별할 수 없다. 62회차의 기록기 전용 종료 필드는 `t62`다.
- 공중 시험에서 유효한 보고가 늦거나 부족하면 다음 시험이 잠긴다. 지면에서 차체가 미끄러지면 궤도 엔코더만으로 차체의 정지를 판단할 수 없다.
