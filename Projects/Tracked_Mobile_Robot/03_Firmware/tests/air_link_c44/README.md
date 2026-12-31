# C-44.1 · S0를 잠근 상태에서 두 보드의 공중 시험 통신 확인

> 아래 `duty_page.inc` 행 번호는 당시 교체 코드를 복원하는 데 쓰인다. 지금은 [화면 선택기](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L8)에서 분기한다. [현재 K1과 통신 확인 패널 포함 위치](../../esp32_wifi_link/main/ui/duty176.inc#L32-L33)

2026-12-24 · [C-43 설계와 PC 검증](../../../docs/verification/64_Air_Link_C43_2026-12-24_ko.md) · [C-44 PC 검사](test_c44.py) · [대조 도구](check.py)

**C-44.1 오른쪽 통신 확인 통과.** [C-44 왼쪽 시험](../../../assets/logs/pcb_design/2026-12-22_first_board/air_link_c44/README.md)에서 발견한 버튼 점멸을 ESP32에서 수정했다. 사용자가 ESP32 빌드와 플래시를 마치고 [오른쪽 시험](../../../assets/logs/pcb_design/2026-12-22_first_board/air_link_c44_1/README.md)에서 점멸 없이 ‘통신 45 / 45 · 정지 확인’을 확인했다. STM32는 기존 C-44를 유지했다. 아래 코드는 대조용으로 다시 입력할 필요가 없다.

## C-44.1 · 두 버튼이 주기적으로 꺼지는 현상

STM32가 S41을 200ms마다 보낸다. C-44의 ESP32는 회신을 받은 뒤 150ms 미만일 때만 진단 번호를 발급했고, 브라우저는 번호가 없으면 두 버튼을 동시에 껐다. 정상 상태에서도 50ms 정도의 공백이 생겼다. 실제 시험 직전 HTTP의 MATCH 386건 중 94건에서 기동 회신 나이가 150ms 이상이었다. 화면이 실제로 몇 번 깜빡였는지는 HTTP로 셀 수 없다.

- **선택과 전송**　세션과 센서, S0 잠금, 양쪽 저전압, 정지 및 기동 일치가 유효할 때 선택할 수 있다. ESP32는 150ms 수락 기한에서 화면 갱신 주기 50ms를 남기고 새 선택 번호 발급을 쉰다. 신호를 갱신하는 동안에는 wait44가 참이고 k44는 0이다. 화면에 버튼을 유지하되 이 값으로 요청을 보낼 수 없다.
- **클릭 1회**　유효한 번호가 있으면 즉시 보낸다. 갱신 중에 누르면 브라우저가 방향만 잠시 기억한다. 150ms가 되기 전에 같은 기동과 세션에서 유효한 새 번호를 받으면 한 번만 보낸다. 사용자의 클릭 없이 시작하지 않는다. 회신 지연이 크면 ESP32가 도착한 요청을 거절할 수 있고 자동 재시도는 없다.
- **취소**　전송 전에 중단·Space·창 전환·연결 종료·세션 변경·조건 이탈·시간 초과가 생기면 선택을 버린다. 전송한 뒤에는 기존 RELEASE와 DISARM 경로를 유지한다. ESP32가 S41을 300ms 동안 받지 못했거나 정상 조건이 끊기면 갱신 표시도 사라진다. 일반 구동 번호는 계속 0이다.
- **변경 위치**　아래 12번의 dry44_paired_locked와 dry44_ready_locked, 14번의 pv_snapshot, 20번의 linkPanel44가 대상이다. STM32와 기존 진단 수락 기한은 그대로다. IMU 초기화 실패는 별도 문제로 남았다.

## 무엇이 달라졌나

C-43 모형은 양쪽에 시험 번호를 미리 넣고 시작했다. C-44에서는 사용자가 웹 화면에서 왼쪽이나 오른쪽을 선택하면 ESP32가 브라우저 세션과 시험 번호를 정한다. STM32는 직전에 주고받은 기동 정보와 선택 요청이 일치하는지 살핀 뒤 회신한다. ESP32가 그 회신에서 자신이 보낸 세션·번호·동작을 다시 확인한다.

**모터 출력은 차단한다.** C-41에서 구동을 막는 STM32의 센서 전용 설정과 ESP32의 일반 선택 차단을 유지했다. C-43의 모의 형식 AS1과 구분하기 위해 양쪽에 통신 확인 전용 형식 DS1을 추가했다. 이 형식의 ARM과 START는 단계 이름이다. STM32는 해당 줄을 모터 명령 처리기로 넘기지 않는다. 일반 시험은 기존의 DISARMED 조건과 준비 잠금을 그대로 쓴다.

| 순서 | 처리와 확인 기준 |
|---|---|
| 1. 준비 | S41과 E41로 기동 정보를 확인한다. ESP32는 S0 잠금 신호 FAULT / ESTOP_ACTIVE, K1 양쪽 저전압, 유효한 엔코더와 좌우 정지 보고를 확인한 뒤 허용 시간에 진단 번호 k44를 발급한다. 일반 구동 번호 ticket은 0이다. |
| 2. 선택 | 왼쪽 또는 오른쪽 통신 확인 버튼 한 번으로 BV,LINK를 보낸다. 지정한 두 표식만 허용한다. 90‰·5초는 C-43에서 물려받은 표식의 내용이다. 모터에 이 값을 쓰지 않는다. |
| 3. 대조 | SEL, ARM, ZERO, START, KEEP 41번으로 총 45번 왕복한다. 웹의 HOLD는 사용자 세션을 갱신한다. 보드 사이의 KEEP은 앞 회신 시각까지 대조한다. 두 메시지는 서로의 만료 기한을 연장하지 않는다. |
| 4. 중단 | 중단 버튼, Space, 창 전환, 통신 기한 초과나 상태 변화가 발생하면 다음 단계로 진행하지 않는다. UART는 CAN 바이트와 LF로 미완성 줄을 취소하고 같은 시험의 마지막 예약 번호로 DISARM을 보낸다. |
| 5. 종료 | 45번을 다 받은 경우에도 DISARM 회신을 기다린다. 그 번호를 보고하는 정지 표본 두 건이 STM32 시각으로 100ms 간격이고 처음부터 좌우 카운트가 변하지 않아야 한다. S0 잠금 상태를 그대로 유지한다. |

## 판정 방법

- **LINK_OK**　45회 왕복을 마치고 정지까지 확인했다. 브라우저에는 ‘통신 45 / 45 · 정지 확인’이 표시된다. 실제 구동 시험의 PASS를 만들지 않는다.
- **LINK_ABORTED**　시험 도중 중단했고, 이후 정지 근거는 확보했다. 순간적으로 입력 조건을 잃었다가 회복해도 중단한 시험을 성공으로 변경하지 않는다.
- **LINK_UNCONFIRMED**　정지 회신이나 정지 표본이 부족하다. 성공으로 표시하지 않으며 같은 화면에서 다시 시작할 수 없다.

ESP32에서 회신 대기 150ms, 조작권 200ms, 상태 보고 250ms, K1 300ms에 각 정보가 만료된다. KEEP은 직전 송신 후 120ms부터 220ms 미만에 보낸다. STM32는 마지막 정상 요청에서 300ms가 지나면 별도로 시험을 닫는다. 이미 전송 중인 바이트를 회수할 수는 없다. 전송을 시작하기 전에는 DISARM 응답을 진단 회신보다 먼저 처리한다.

## PC 검사와 한계

**C-44 검사 결과**　C-44 신규 68건과 기존 565건을 합쳐 633건이 통과했다. 22개 교체 블록은 반영본과 일치했다. 기준본의 복사본에 같은 블록을 적용했을 때도 9개 파일의 해시가 모두 일치했다.

**C-44.1 PC 검사 결과**　기존 633건에 21건을 추가해 654건이 통과했다. 같은 모의 시계에서 50ms 간격으로 17개 상태를 브라우저에 전달했다. 수정 전에는 4번 꺼졌고 수정 후에는 두 버튼이 17번 모두 활성으로 유지됐다. 갱신 중 클릭의 단일 전송과 취소, 이전 번호 거절도 확인했다. 실물의 화면 결과는 사용자가 확인했다. PC 기록은 클릭 이후에 시작해 실제 왕복 지연과 버튼의 전환 시각은 측정하지 못했다.

프로젝트 루트에서 아래 명령을 실행한다. 대조 도구는 9개 파일이 전부 기준본이거나 전부 반영본일 때만 진행한다. 마크다운에서 임시 작업본을 만들거나 저장된 본문과 일치하는지 검사한다. 두 보드용 빌드나 다운로드는 실행하지 않는다.

    python3 -B 03_Firmware/tests/air_link_c44/check.py

정상 경로에서는 좌우 각 45쌍과 정지 확인을 요구한다. 잘못된 번호·전압·세션·늦은 회신·누락·짧은 쓰기·동시 정지에서는 다음 단계 진입을 거부하거나 중단해야 한다. PC에서는 Chrome으로 만든 요청을 두 C 프로그램에 전달한다. GPIO·ADC·엔코더·시각·통신 전송과 웹 수락 응답은 모의 입력이다. 실제 보드에서의 전송 지연과 정지 시간, 전원 차단 뒤 두 기동 값과 모든 번호가 동시에 재사용되는 경우는 확인하지 않았다.

## 함수별 반영 위치

각 파일은 수정 전 줄 번호가 큰 곳부터 정리했다. 링크는 반영한 코드의 위치이고 교체 범위는 수정 전 커밋 33739570의 줄 번호다. 새 파일은 빈 파일의 첫 줄을 기준으로 한다.

| 구간 | 파일 및 내용 |
|---|---|
| 1 | 공용 link44.h에서 메시지를 작성하고 검증한다. |
| 2~8 | STM32 uart_mvp_protocol.c에서 수신, 만료, 정지 우선 처리와 회신을 맡는다. |
| 9~14 | ESP32의 웹 해석기, 세션과 상태 보고를 연결한다. |
| 15~19 | ESP32의 단계 처리와 UART 송수신을 연결한다. |
| 20~22 | 통신 확인 패널과 브라우저 연결을 추가한다. |

## 1. link44_tag · link44_line · link44_hex · link44_match

[shared/link44.h · 반영본 1~61행](../../shared/link44.h#L1-L61)

**역할**　두 보드가 같은 형식으로 시험 한 건을 쓰고 읽는다. link44_tag는 허용한 두 표식만 받는다. link44_line은 단계와 순번을 쓰고 link44_hex는 8자리 대문자 16진수를 읽는다.

**연결**　ESP32가 요청을 만들고 STM32가 응답을 만들 때 같은 함수를 쓴다. 반대편의 link44_match가 LF를 제외한 모든 바이트를 대조한다.

**변경**　C-43의 필드 순서를 유지하고 전용 표식 DS1을 붙였다. 문자열이 중간에 잘리거나 버퍼를 넘으면 거부한다. 표식에 포함된 숫자를 모터에 전달하지 않는다.

**교체 범위**　33739570 기준 1~1행 양 끝 포함. 기존 파일이 없는 경우 새 파일 전체를 쓴다. 다른 파일에 중복해서 붙이지 않는다.

```c
#ifndef TMR_LINK44_H
#define TMR_LINK44_H

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* DS1 is an output-inhibited line protocol. Never pass a label to motor dispatch.
 * Only these two C-43 vectors are identifiers, never PWM setpoints. */
enum { LINK44_SIZE = 96, LINK44_COUNT = 45, LINK44_LEASE = 300, LINK44_SPAN = 4096 };
typedef struct {
    uint32_t esp, stm, session, base, offer;
    char tag[15];
} link44_id_t;

static inline bool link44_tag(const char *tag)
{
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
}

static inline int link44_line(char *out, size_t size, const link44_id_t *id,
                              unsigned index, uint32_t tick, bool reply)
{
    static const char *const names[] = {"SEL", "ARM", "ZERO", "START", "KEEP"};
    if (!id->esp || !id->stm || !id->session || !id->offer || !id->base ||
        id->base > UINT32_MAX - (LINK44_SPAN - 1U) || index >= LINK44_COUNT ||
        !link44_tag(id->tag)) return 0;
    const char *name = names[index < 4U ? index : 4U];
    int n = snprintf(out, size,
        "%s,DS1,%08lX,%08lX,%08lX,%08lX,%08lX,%s%s%s,%08lX,%08lX\n",
        reply ? "ECHO" : name, (unsigned long)id->esp, (unsigned long)id->stm,
        (unsigned long)id->session, (unsigned long)id->base, (unsigned long)id->offer,
        id->tag, reply ? "," : "", reply ? name : "",
        (unsigned long)(id->base + index), (unsigned long)tick);
    return n > 0 && (size_t)n < size ? n : 0;
}

static inline bool link44_hex(const char *p, uint32_t *out)
{
    uint32_t v = 0;
    for (unsigned i = 0; i < 8; ++i) {
        unsigned c = (unsigned char)p[i];
        if (c >= '0' && c <= '9') c -= '0';
        else if (c >= 'A' && c <= 'F') c = c - 'A' + 10U;
        else return false;
        v = (v << 4) | c;
    }
    *out = v;
    return true;
}

/* Both UART line parsers have already consumed LF. Compare all bytes, even NUL. */
static inline bool link44_match(const char *line, size_t len, const link44_id_t *id,
                                unsigned index, uint32_t tick, bool reply)
{
    char expected[LINK44_SIZE];
    int n = link44_line(expected, sizeof expected, id, index, tick, reply);
    return n > 0 && len == (size_t)n - 1U && !memcmp(line, expected, len);
}
#endif
```

## 2. process_rx

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c · 반영본 2568~2577행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2568-L2577)

**역할**　UART 수신 버퍼에서 한 바이트씩 꺼내 취소·오류·줄 경계를 처리한다.

**연결**　ESP32가 DISARM 직전에 보내는 CAN 바이트가 이 분기로 들어온다.

**변경**　작성 중인 수신 줄과 송신 대기 중인 진단 회신을 함께 폐기한다. 뒤따르는 DISARM은 기존 명령 처리기가 받는다.

**교체 범위**　33739570 기준 2449~2455행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
         */
        if(byte == 0x18u){
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
            if (dry44.active) link44_end();
#endif
#if TMR_DUTY_BENCH_ENABLED
            preview_close();
#endif
            s_line_len = 0u;
            s_line_overflow = 0u;
```

## 3. uart_mvp_init

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c · 반영본 2367~2373행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2367-L2373)

**역할**　통신 시작 시 수신·송신·기동 확인 상태를 초기화한다.

**연결**　main에서 UART를 준비한 뒤 처음 호출한다.

**변경**　이전 진단의 단계와 미송신 회신이 남지 않게 한다. 전원 차단을 넘겨 번호를 보존하지 않는다.

**교체 범위**　33739570 기준 2251~2254행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
#if TMR_K1_RUNTIME_ENABLED
    memset(&pair41, 0, sizeof pair41);
#if TMR_SENSOR_LINK_BENCH_ENABLED
    memset(&dry44, 0, sizeof dry44);
#endif
    s_tx_k1_len = 0U;
#endif
```

## 4. link44_still · link44_end · link44_poll · link44_request · handle_line

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c · 반영본 2199~2296행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2199-L2296)

**역할**　handle_line은 수신한 줄을 처리기에 배분한다. link44_still은 물리 잠금과 정지, 센서 조건을 확인한다. link44_poll은 통신이 없을 때도 기한을 검사하고 link44_end는 회신을 폐기한다.

**연결**　process_rx가 받은 DS1 줄을 link44_request가 검사한다. 처음에는 직전 E41과 비교하고 이후에는 시험 정보 전체와 직전 수신 시각을 대조한다. 유효한 회신만 uart_tx_poll에 건넨다.

**변경**　DS1을 일반 모터 명령 해석 전에 처리한다. 처음 받은 웹 세션·동작은 ESP32가 첫 회신으로 재확인한다. 선택에 쓴 번호는 취소 후에도 재사용할 수 없다. 출력·엔코더·S0·기동 정보가 달라지면 시험을 닫는다.

**교체 범위**　33739570 기준 2167~2180행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c

#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
/* Link diagnostics run only with S0 physically locked and the two rails low. */
static bool link44_still(uint32_t now)
{
    const motor_output_applied_t pwm = motor_output_get_applied();
    if (pwm.left_signed_permille || pwm.right_signed_permille || !link_synced || !estop_input_active() || !s_estop_latched ||
        s_state != ROBOT_FAULT || s_reason != ROBOT_REASON_ESTOP_ACTIVE ||
        !dry44.low || now - dry44.low_ms >= LINK44_LEASE ||
        s_tx_fault || s_rx_desync_pending || s_rx_line_mode != UART_RX_COLLECT ||
        s_has_accepted_cmd || s_encoder_arm_valid || !s_encoder_sample.valid ||
        now - s_encoder_sample.sample_ms > 20U || s_left_cps || s_right_cps ||
        s_vx_mmps || s_w_mradps) return false;
    return !dry44.active || (dry44.errors == s_error_count &&
        dry44.drops == ring_buffer_dropped(&s_rx_rb) &&
        dry44.left == s_encoder_sample.left_count && dry44.right == s_encoder_sample.right_count);
}

static void link44_end(void)
{
    dry44.active = false;
    dry44.pending = 0;
    pair41_clear();
}

static void link44_poll(uint32_t now)
{
    if (dry44.active && (now - dry44.stamp >= LINK44_LEASE || !link44_still(now)))
        link44_end();
}

/* The last completed E41 exchange supplies one invitation. No motor command,
 * ARM latch or accepted drive sequence is written by this path. */
static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    if (!link44_still(now) || dry44.pending) goto reject;
    if (!dry44.active) {
        if (len != 85U || memcmp(line, "SEL,DS1,", 8) || pair41.pending ||
            !m->esp || !m->round || now - m->ms >= LINK44_LEASE ||
            (dry44.bound_esp && dry44.bound_esp != m->esp)) goto reject;
        link44_id_t id = {.esp = m->esp, .stm = m->stm, .offer = m->round};
        /* Five fixed-width numbers precede the 14-byte tag. Match delimiters,
         * identifiers, phase, sequence and timestamp as one canonical line below. */
        if (!link44_hex(line + 26, &id.session) || !link44_hex(line + 35, &id.base) ||
            id.session <= dry44.last_session || id.base <= dry44.last_seq ||
            id.base <= s_last_seq || id.offer <= dry44.last_offer) goto reject;
        memcpy(id.tag, line + 53, 14);
        dry44.id = id;
        dry44.index = 0;
        dry44.stamp = m->ms;
    }
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE ||
        !link44_match(line, len, &dry44.id, dry44.index, dry44.stamp, false)) goto reject;
    int n = link44_line(dry44.reply, sizeof dry44.reply, &dry44.id, dry44.index, now, true);
    if (n <= 0) goto reject;
    if (!dry44.active) {
        dry44.bound_esp = dry44.id.esp;
        dry44.last_session = dry44.id.session;
        dry44.last_seq = dry44.id.base + LINK44_SPAN - 1U;
        dry44.last_offer = dry44.id.offer;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
        dry44.active = true;
    }
    ++dry44.index;
    dry44.stamp = now;
    dry44.pending = (uint16_t)n;
    return;
reject:
    link44_end();
}
#endif

/* Parse first. Keep mode interception and safety checks ahead of dispatch. */
static void handle_line(const char *line, size_t line_len)
{
    uart_frame_t frame;
    uart_frame_parse_result_t parse_result;

#if TMR_K1_RUNTIME_ENABLED
#if TMR_SENSOR_LINK_BENCH_ENABLED
    const char *comma = memchr(line, ',', line_len);
    if (comma && (size_t)(comma - line) <= 5U &&
        line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, ",DS1,", 5)) {
        link44_request(line, line_len, HAL_GetTick());
        return;
    }
    if (dry44.active) link44_end();
#endif
    if (line_len >= 3U && !memcmp(line, "E41", 3U)) {
        pair41_receive(line, line_len, HAL_GetTick());
        return;
    }
#endif
    parse_result = uart_frame_parse(line, line_len, &frame);
```

## 5. uart_tx_poll

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c · 반영본 476~509행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L476-L509)

**역할**　송신 완료와 시간 초과를 확인하고 다음 UART 한 줄을 고른다.

**연결**　uart_mvp_process가 수신 처리 전후로 호출한다. 수신 대기와 응답 큐를 먼저 확인한다.

**변경**　일반 응답에 우선권을 주고 수신 처리 중에는 DS1 회신을 미룬다. 300ms 만료와 입력 조건도 매번 확인한다.

**교체 범위**　33739570 기준 454~477행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
static void uart_tx_poll(void){
    uint16_t length;
    uint32_t now_ms = HAL_GetTick();
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    link44_poll(now_ms);
#endif
    if (s_tx_fault != 0U){
        uart_tx_force_safe();
        return;
    }
    if (s_tx_active != 0U){
        if (s_tx_completed == 0U){
            if ((uint32_t)(now_ms - s_tx_started_ms) >= UART_TX_DEADLINE_MS){
                uart_tx_force_safe();
            }
            return;
        }
        s_tx_active = 0U;
        s_tx_completed = 0U;
    }
    if (s_tx_count != 0U){
        length = s_tx_response_len[s_tx_head];
        memcpy(s_tx_frame, s_tx_responses[s_tx_head], length);
        s_tx_head = (uint8_t)((s_tx_head + 1U) % UART_TX_RESPONSE_SLOTS);
        s_tx_count--;
    }
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    else if (dry44.pending && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dry44.pending;
        dry44.pending = 0;
        memcpy(s_tx_frame, dry44.reply, length);
    }
#endif
    else if (s_tx_tel_len != 0U){
```

## 6. uart_mvp_queue_k1

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c · 반영본 410~418행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L410-L418)

**역할**　전압 판정을 K1 상태 보고로 바꿔 송신할 표본을 저장한다.

**연결**　ADC 처리기가 전달한 최신 판정과 시각을 link44_still이 확인한다.

**변경**　BOTH_LOW이며 두 입력이 각각 60mV 이하인 경우만 유효하다. 마지막 정상값을 계속 사용하는 일을 막는다.

**교체 범위**　33739570 기준 393~396행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
void uart_mvp_queue_k1(const k1_voltage_report_t *sample)
{
#if TMR_SENSOR_LINK_BENCH_ENABLED
    dry44.low = sample && sample->state == K1_BOTH_LOW &&
        sample->j7_uv <= 60000U && sample->j8_uv <= 60000U;
    if (dry44.low) dry44.low_ms = sample->board_ms;
#endif
    s_tx_k1_len = 0U;
    if (s_tx_fault) return;
```

## 7. pair41_offer

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c · 반영본 357~363행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L357-L363)

**역할**　STM32가 여유 시간에 기동 확인 공지를 만든다.

**연결**　송신 큐가 비면 uart_tx_poll에서 호출한다.

**변경**　DS1 왕복이 이어질 때 새 S41 공지가 직전 회신의 기준 시각을 덮지 않게 한다.

**교체 범위**　33739570 기준 343~346행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
static uint16_t pair41_offer(char *out, size_t size, uint32_t now)
{
    sensor41_t *m = &pair41.msg;
#if TMR_SENSOR_LINK_BENCH_ENABLED
    if (dry44.active) return 0U;
#endif
    if (!link_synced || !m->stm || s_line_len || s_rx_desync_pending ||
```

## 8. pair41 · dry44 · uart_mvp_note_boot

[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c · 반영본 326~346행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L326-L346)

**역할**　기동 표식과 현재 진단의 수신·회신 상태를 보관한다.

**연결**　첫 ADC 표식은 기존 pair41에서 관리한다. 진단 수신기와 송신기가 dry44를 공유한다.

**변경**　진단용 96바이트 송신 공간과 지난 세션 및 예약 순번을 별도로 보존한다. 구동 명령 상태에는 기록하지 않는다.

**교체 범위**　33739570 기준 326~332행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
static struct {
    sensor41_t msg;
    uint32_t confirmed_ms;
    bool pending, sent;
} pair41;

#if TMR_SENSOR_LINK_BENCH_ENABLED
#include "../../../shared/link44.h"
static struct {
    link44_id_t id;
    uint32_t bound_esp, last_session, last_seq, last_offer, low_ms, stamp, errors, drops;
    int64_t left, right;
    unsigned index;
    char reply[LINK44_SIZE];
    uint16_t pending;
    bool active, low;
} dry44;
static void link44_poll(uint32_t now);
#endif

void uart_mvp_note_boot(uint32_t tag)
```

## 9. parse_bench_ws_message

[esp32_wifi_link/main/bench/bench_ws_parser.inc · 반영본 75~104행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L75-L104)

**역할**　브라우저의 요청을 해석하고 필드 순서·숫자·동작 표식을 확인한다.

**연결**　pv_receive가 넘긴 프레임을 검사해 pv_admit_locked로 전달한다.

**변경**　BV,LINK만 새 분기로 처리한다. 기존 AIR와 GROUND 문법으로는 진단을 선택할 수 없다.

**교체 범위**　33739570 기준 74~100행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
    const bool air = take_literal(&cursor, "BV,AIR");
    if (air || take_literal(&cursor, "BV,GROUND")) msg.op = PV_SELECT;
    else if (take_literal(&cursor, "BV,LINK")) msg.op = PV_LINK;
    else if (take_literal(&cursor, "BV,HOLD")) msg.op = PV_HOLD;
    else if (take_literal(&cursor, "BV,RELEASE")) msg.op = PV_RELEASE;
    else return false;

    if (!take_u32_field(&cursor, ",b=", &msg.boot) ||
        !take_u32_field(&cursor, ",s=", &msg.session) ||
        !take_u32_field(&cursor, ",q=", &msg.request) || !msg.request || !msg.session) return false;
    /* RELEASE identifies the active selection and never needs a fresh ticket. */
    if (msg.op != PV_RELEASE &&
        (!take_u32_field(&cursor, ",k=", &msg.ticket) || !msg.ticket)) return false;
    if (msg.op == PV_SELECT || msg.op == PV_LINK) {
        if (air || msg.op == PV_LINK) {
            if (msg.op == PV_LINK && (strncmp(cursor, ",p=", 3) || !link44_tag(cursor + 3)))
                return false;
            motor_bench_t p;
            if (!take_literal(&cursor,",p=") || strlen(cursor)!=MOTOR_BENCH_TAG_LEN ||
                !motor_bench_decode(cursor,&p)) return false;
            const int first = motor_bench_level(p,1);
            const uint16_t level = (uint16_t)(first < 0 ? -first : first);
            msg.plan = (dp_plan_t){.mode=DP_DOWN, .target=(dp_target_t)p.side,
                .direction=first<0 ? -1 : 1, .low=level, .high=level, .step=1, .air=p};
            if (!bench_plan_valid(msg.plan)) return false;
            cursor += MOTOR_BENCH_TAG_LEN;
        } else if (!parse_ground_selection(&cursor, &msg.plan)) return false;
    } else if (!take_u32_field(&cursor, ",sel=", &msg.selection) || !msg.selection) {
        return false;
    }
```

## 10. pv_op_t · pv_message_t

[esp32_wifi_link/main/bench/bench_ws_parser.inc · 반영본 1~5행](../../esp32_wifi_link/main/bench/bench_ws_parser.inc#L1-L5)

**역할**　웹 요청 종류와 전달 구조를 정의한다.

**연결**　해석기와 조작권 검사기가 같은 열거형을 사용한다.

**변경**　PV_LINK를 기존 세 종류 뒤에 추가해 일반 선택과 분리했다.

**교체 범위**　33739570 기준 1~4행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
/* Parse a candidate using the frame bound and decimal reader in wifi_link_main.c.
 * Only the owner code can accept a request or renew a lease. */
#include "../../../shared/link44.h"
typedef enum { PV_SELECT, PV_HOLD, PV_RELEASE, PV_LINK } pv_op_t;
typedef struct {
```

## 11. pv_admit_locked

[esp32_wifi_link/main/bench/bench_owner.inc · 반영본 192~208행](../../esp32_wifi_link/main/bench/bench_owner.inc#L192-L208)

**역할**　웹 요청마다 세션과 티켓을 확인하고 선택·유지·해제로 나눈다.

**연결**　pv_receive가 잠금을 잡은 뒤 호출한다. 선택은 preview_queue_locked에, 유지는 기존 HOLD 검사에 전달한다.

**변경**　진단 요청은 기동 일치, 입력 조건, 좌우 표식을 모두 확인해야 예약할 수 있다.

**교체 범위**　33739570 기준 153~165행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
static bool pv_admit_locked(wifi_ws_session_t *session, const pv_message_t *msg)
{
    if (msg->op == PV_RELEASE) {
        return preview_release_locked(session, msg->boot, msg->session, msg->selection, msg->request);
    }
    if (!preview_session_locked(session, msg->boot, msg->session, msg->request) ||
        !pv_take_ticket_locked(session, msg)) return false;
    if (msg->op == PV_LINK) {
        return dry44_ready_locked(wifi_control_now()) && link44_tag(msg->plan.air.tag) &&
            preview_queue_locked(session, msg->boot, msg->session, msg->request, msg->plan, true);
    }
    if (msg->op == PV_SELECT) {
        return preview_select_locked(session, msg->boot, msg->session, msg->request, msg->plan);
    }
    if (msg->plan.track_pair != preview_owner.plan.track_pair) return false;
    return preview_hold_locked(session, msg->boot, msg->session, msg->selection, msg->request);
}
```

## 12. dry44_inputs_locked · dry44_paired_locked · dry44_ready_locked · preview_queue_locked · preview_select_locked

[esp32_wifi_link/main/bench/bench_owner.inc · 반영본 50~101행](../../esp32_wifi_link/main/bench/bench_owner.inc#L50-L101)

**역할**　입력 조건, 두 보드의 기동 일치, 실제 전송 허용 시간을 차례로 판정하고 선택을 예약한다.

**연결**　pv_snapshot은 화면을 갱신한다. pv_admit_locked와 link44_begin_locked는 전송 전에 dry44_ready_locked를 확인한다.

**변경**　유효한 기동 일치와 150ms 미만의 전송 기회를 구분한다. 모터 시험 선택은 계속 거부한다.

**교체 범위**　33739570 기준 48~62행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
/* Physical S0 must stay locked. This condition cannot authorize a drive trial. */
static bool dry44_inputs_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    const stm_k1_t *k = &s_stm_k1;
    return TMR_C41_SENSOR_ONLY && wifi_control_ready_locked() && !pair41.restart &&
        t->valid && now >= t->rx_ms && now - t->rx_ms < WIFI_CONTROL_TEL_MS &&
        !strcmp(t->state, "FAULT") && !strcmp(t->reason, "ESTOP_ACTIVE") &&
        t->encoder_valid && !t->encoder_arm_valid && t->t_ms - t->encoder_t_ms <= 20U &&
        !t->vx_mmps && !t->w_mradps && !t->left_pwm && !t->right_pwm &&
        !t->left_cps && !t->right_cps && k->valid && k->state &&
        !strcmp(k->state, "BOTH_LOW") && k->j7_uv <= 60000U && k->j8_uv <= 60000U &&
        now >= k->received_ms && now - k->received_ms < K1_FRESH_MS &&
        (t->t_ms - k->ms < K1_FRESH_MS || k->ms - t->t_ms < K1_FRESH_MS);
}

/* Selection remains visible between S41 offers. Only ready permits DS1. */
static bool dry44_paired_locked(uint64_t now)
{
    return dry44_inputs_locked(now) && pair41.state && !strcmp(pair41.state, "MATCH") &&
        pair41.stm && pair41.round && (pair41.waiting || pair41.queued) &&
        now >= pair41.received && now - pair41.received < SENSOR41_ECHO;
}

static bool dry44_ready_locked(uint64_t now)
{
    return dry44_paired_locked(now) && pair41.waiting && !pair41.queued &&
        now - pair41.received < SENSOR41_WAIT;
}

static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                 uint32_t request, dp_plan_t plan, bool diagnostic)
{
    if (preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
    const uint64_t now = wifi_control_now();
    preview_owner.used = preview_owner.live = preview_owner.pending = true;
    preview_owner.dry44 = diagnostic;
    preview_owner.plan = plan;
    preview_owner.boot = boot;
    preview_owner.session = session;
    preview_owner.selection = s->last_request_id = request;
    preview_owner.queued_at_ms = preview_owner.refreshed_at_ms = s->last_accepted_ms = now;
    return true;
}

static bool preview_select_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,
                                  uint32_t request, dp_plan_t plan)
{
    if (TMR_C41_SENSOR_ONLY) return false;
    return preview_queue_locked(s, boot, session, request, plan, false);
}
```

## 13. preview_owner

[esp32_wifi_link/main/bench/bench_owner.inc · 반영본 2~11행](../../esp32_wifi_link/main/bench/bench_owner.inc#L2-L11)

**역할**　현재 웹 세션과 선택 번호 및 유지 기한을 저장한다.

**연결**　웹 작업과 UART 작업이 s_stm_lock 안에서 공유한다.

**변경**　진단 여부와 확인한 회신 수를 기록해 일반 시험 결과와 분리한다.

**교체 범위**　33739570 기준 2~9행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
static struct {
    uint32_t session, boot, selection;
    uint32_t invalid_through, closed[WS_MAX_CLIENTS];
    uint64_t queued_at_ms, refreshed_at_ms;
    dp_plan_t plan;
    bool used, pending, live, stop_requested, finished, retired;
    bool dry44;
    unsigned echoes;
    const char *loss;
} preview_owner;
```

## 14. pv_snapshot

[esp32_wifi_link/main/bench/bench_web.inc · 반영본 122~182행](../../esp32_wifi_link/main/bench/bench_web.inc#L122-L182)

**역할**　브라우저 세션마다 상태와 진단 번호를 구성한다.

**연결**　ESP32가 WebSocket의 50ms 갱신마다 호출하고 linkPanel44가 결과를 읽는다.

**변경**　진단 번호를 발급할 때 50ms의 전송 여유를 둔다. 갱신 중에는 wait44와 0번만 보내며 일반 구동 번호도 계속 0이다. 진행 중에는 기존 유지와 정지 확인을 사용한다.

**교체 범위**　33739570 기준 122~149행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c

    for (size_t i=0; i<WS_MAX_CLIENTS; ++i) {
        if (s_sessions[i]!=s || s->id<=preview_owner.invalid_through ||
            s->id==preview_owner.closed[i]) continue;
        if (!strcmp(phase,"READY") || (preview_owner.live && preview_owner.session==s->id))
            ticket=pv_issue_locked(i,s->id,preview_owner.selection,now);
        break;
    }
    /* The normal ticket stays zero. A link ticket is consumed only by this
     * diagnostic or its owner's HOLD. No drive-ready or trial PASS is published. */
    uint32_t k44 = 0;
    const bool dry = preview_owner.dry44;
    bool wait44 = false;
    if (!preview_owner.used && dry44_paired_locked(now) && pv_next != UINT32_MAX) {
        for (size_t i = 0; i < WS_MAX_CLIENTS; ++i) {
            if (s_sessions[i] != s || s->id <= preview_owner.invalid_through ||
                s->id == preview_owner.closed[i]) continue;
            /* Leave one UI period before the 150 ms admission deadline.
             * During renewal the browser gets no ticket to transmit. */
            wait44 = !dry44_ready_locked(now) ||
                     now - pair41.received + WS_PERIOD_MS >= SENSOR41_WAIT;
            if (!wait44) k44 = pv_issue_locked(i, s->id, 0, now);
            break;
        }
    } else if (dry) {
        k44 = ticket;
        ticket = 0;
        if (preview_owner.finished) {
            phase = pv_public.phase == DP_UNCONFIRMED ? "LINK_UNCONFIRMED" :
                (!pv_public.reason && preview_owner.echoes == LINK44_COUNT ?
                 "LINK_OK" : "LINK_ABORTED");
        } else phase = preview_owner.live && pv_public.phase < DP_STOP ? "LINK" : "LINK_STOP";
    }
    const char *reason=pv_public.reason ? pv_public.reason :
                       preview_owner.loss ? preview_owner.loss : "";
    int len=snprintf(dst,size,
        "{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32
        ",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"ticket\":%" PRIu32
        ",\"target\":%u,\"phase\":\"%s\",\"proposed\":%d,\"index\":%u,\"level\":%d,\"miss\":\"%08" PRIx32 "%08" PRIx32 "\",\"sides\":%u,\"reason\":\"%s\",\"fresh\":%s,"
        "\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32 ",\"rc\":%" PRIi32 "}",
        s_boot_id,s->id,preview_owner.session,preview_owner.selection,ticket,(unsigned)preview_owner.plan.target,phase,
        pv_public.proposed,pv_public.index,pv_public.level,
        (uint32_t)(pv_public.misses>>32),(uint32_t)pv_public.misses,pv_public.sides,reason,fresh?"true":"false",
        t->left_pwm,t->right_pwm,t->left_cps,t->right_cps);
    if ((dry || k44 || wait44) && len > 0 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"k44\":%" PRIu32 ",\"echoes\":%u,\"drive\":false%s}",
            k44, preview_owner.echoes, wait44 ? ",\"wait44\":true" : "");
        if (more <= 0 || (size_t)more >= room) len = -1;
        else len += more - 1;
    }
    if (!dry && preview_owner.plan.air.tag[0] && len>0 && (size_t)len<size) {
        const motor_bench_t p = preview_owner.plan.air;
        int more = snprintf(dst+len-1,size-(size_t)len+1,
            ",\"air\":\"%s\",\"motion\":\"%c\",\"edge\":%" PRIu32
            ",\"tick\":%" PRIu32 ",\"enc\":%" PRIu32 ",\"arm\":%" PRIu32
            ",\"counts\":[\"%" PRId64 "\",\"%" PRId64 "\"]}",
            p.tag, p.pattern=='R' ? 'S' : 'W', pv_public.edge,
            t->t_ms,t->encoder_t_ms,t->encoder_arm_seq,t->left_count,t->right_count);
        if (more<=0 || (size_t)more>=size-(size_t)len+1) len=-1;
```

## 15. link44_begin_locked · link44_valid_locked · link44_check_locked · link44_reply_locked · link44_tel_locked · link44_step_locked

[esp32_wifi_link/main/bench/link44.inc · 반영본 1~159행](../../esp32_wifi_link/main/bench/link44.inc#L1-L159)

**역할**　begin은 순번과 세션을 고정한다. valid는 두 기동 값·웹 선택·센서 상태를 확인하고 check는 시간 초과와 취소를 먼저 검사한다. step은 다음 한 줄만 송신한다.

**연결**　preview_step이 step을 호출한다. reply가 현재 요청의 회신만 세고 tel은 DISARM 응답 이후 정지 보고 두 건을 대조한다. 기존 송신기는 DISARM에만 호출한다.

**변경**　정상 45회와 중단 모두 같은 정지 경로를 쓴다. 진단은 실제 구동 시험의 PASS를 만들 수 없다. 짧은 쓰기나 미확인 응답도 성공으로 바꾸지 않는다.

**교체 범위**　33739570 기준 1~1행 양 끝 포함. 기존 파일이 없는 경우 새 파일 전체를 쓴다. 다른 파일에 중복해서 붙이지 않는다.

```c
/* ESP UART task only. The owner and published fields share s_stm_lock.
 * Do not use begin_bench_trial or its non-stop writer in this mode. */
_Static_assert(LINK44_SIZE <= WIFI_CONTROL_UART_FRAME_SIZE, "DS1 buffer");
static struct {
    link44_id_t id;
    uint32_t selection;
    int64_t left, right;
    uint64_t checked;
} link44;

static bool link44_valid_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    return dry44_inputs_locked(now) && link44.id.esp == s_boot_id &&
        link44.id.stm == pair41.stm && link44.id.session == preview_owner.session &&
        link44.selection == preview_owner.selection && link44.id.base == dp.base &&
        !strcmp(link44.id.tag, preview_owner.plan.air.tag) &&
        dp.drop == t->drop && dp.err == t->err &&
        link44.left == t->left_count && link44.right == t->right_count;
}

static void link44_begin_locked(uint64_t now)
{
    const stm_telemetry_t *t = &s_stm_telemetry;
    uint32_t base;
    if (!wifi_uart_allocate_seq(&base) || !base || base > UINT32_MAX - (LINK44_SPAN - 1U)) {
        dp.failure = "sequence";
        dp.phase = DP_UNCONFIRMED;
        return;
    }
    /* Reserve a contiguous block from the same allocator as PING and DISARM. */
    for (unsigned i = 1; i < LINK44_SPAN; ++i) {
        uint32_t n;
        if (!wifi_uart_allocate_seq(&n) || n != base + i) {
            dp.failure = "sequence";
            dp.phase = DP_UNCONFIRMED;
            return;
        }
    }
    link44.id = (link44_id_t){.esp = s_boot_id, .stm = pair41.stm,
        .session = preview_owner.session, .base = base, .offer = pair41.round};
    memcpy(link44.id.tag, preview_owner.plan.air.tag, sizeof link44.id.tag);
    link44.selection = preview_owner.selection;
    link44.left = t->left_count;
    link44.right = t->right_count;
    link44.checked = now;
    dp.base = base;
    dp.drop = t->drop;
    dp.err = t->err;
    dp.last_tel_at = t->rx_ms;
    dp.last_tel_tick = t->t_ms;
    dp.last_ack_tick = pair41.ms;
    dp.phase = DP_SELECT;
    if (!preview_owner.pending || !dry44_ready_locked(now)) cancel_bench_trial("link_not_ready");
    preview_owner.pending = false;
    pair41_drop_locked("CHECK");
}

static void link44_check_locked(uint64_t now)
{
    if (dp.phase >= DP_STOP) {
        check_bench_deadlines(now);
        return;
    }
    if (preview_owner.stop_requested || !preview_permitted_locked(now))
        cancel_bench_trial(preview_owner.loss ? preview_owner.loss : "manual_stop");
    else if (now < link44.checked || now < dp.last_tel_at || !link44_valid_locked(now))
        cancel_bench_trial("link_inputs");
    else if (dp.waiting && now - dp.sent_at >= WIFI_CONTROL_ACK_MS)
        cancel_bench_trial("ack_timeout");
    else if (dp.phase == DP_KEEP1 && now - dp.sent_at >= 220U)
        cancel_bench_trial("keep_late");
    link44.checked = now;
}

static void link44_reply_locked(const char *line, uint64_t now)
{
    link44_check_locked(now);
    if (dp.phase >= DP_STOP) {
        if (dp.phase == DP_STOP && dp.waiting && !strncmp(line, "ACK,", 4))
            accept_bench_reply(line, now);
        return;
    }
    const size_t len = strlen(line);
    uint32_t tick;
    if (!dp.waiting || len < 8 || !link44_hex(line + len - 8, &tick) ||
        tick == dp.last_ack_tick || tick - dp.last_ack_tick >= LINK44_LEASE ||
        (tick - dp.last_tel_tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS &&
         dp.last_tel_tick - tick >= WIFI_CONTROL_STM_CLOCK_SLOP_MS) ||
        !link44_match(line, len, &link44.id, preview_owner.echoes, tick, true)) {
        cancel_bench_trial("link_reply");
        return;
    }
    dp.last_ack_tick = tick;
    dp.waiting = false;
    if (dp.phase == DP_KEEP1) ++dp.keeps;
    else dp.phase = (dp_phase_t)(dp.phase + 1);
    if (++preview_owner.echoes == LINK44_COUNT) dp.phase = DP_STOP;
}

/* FAULT/ESTOP_ACTIVE is required for diagnostics. Never reinterpret this as
 * DISARMED, clear the latch, or produce DP_PASS. Verify two post-ACK samples. */
static void link44_tel_locked(const stm_telemetry_t *t, uint64_t now)
{
    link44_check_locked(now);
    if (!bench_trial_active()) return;
    bool previous = dp.have_zero;
    dp.have_zero = false;
    if (!link44_valid_locked(now) || t->t_ms == dp.last_tel_tick ||
        t->t_ms - dp.last_tel_tick > INT32_MAX) {
        cancel_bench_trial("link_tel");
        return;
    }
    dp.last_tel_tick = t->t_ms;
    dp.last_tel_at = now;
    if (dp.phase != DP_STOP_TEL || t->last_seq != bench_command_sequence() ||
        t->t_ms - dp.last_ack_tick >= stop_timeout_ms() ||
        t->encoder_t_ms - dp.last_ack_tick >= stop_timeout_ms()) return;
    dp.off_seen = true;
    if (previous && now > dp.zero_at && t->t_ms - dp.zero_tick == 100U) {
        dp.phase = DP_ABORTED;
        return;
    }
    dp.have_zero = true;
    dp.zero_tick = t->t_ms;
    dp.zero_at = now;
}

/* Enter and leave with the lock held. Only existing DISARM can use the
 * legacy transmitter. No lock spans UART I/O. */
static void link44_step_locked(void)
{
    uint64_t now = wifi_control_now();
    if (dp.phase == DP_IDLE) {
        preview_permitted_locked(now);
        link44_begin_locked(now);
    }
    link44_check_locked(now);
    if (dp.phase < DP_STOP && !dp.waiting &&
        (dp.phase != DP_KEEP1 || now - dp.sent_at >= 120U)) {
        char line[LINK44_SIZE];
        int n = link44_line(line, sizeof line, &link44.id, preview_owner.echoes,
                            dp.last_ack_tick, false);
        dp.waiting = true;
        dp.sent_at = now;
        xSemaphoreGive(s_stm_lock);
        bool sent = n > 0 && preview_write(STM_UART_PORT, line, n) == n;
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
        if (!sent) cancel_bench_trial("short_write");
        link44_check_locked(wifi_control_now());
    }
    if (dp.phase == DP_STOP && !dp.waiting) {
        preview_owner.live = false;
        xSemaphoreGive(s_stm_lock);
        advance_bench_trial(wifi_control_now(), false);
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    }
    preview_finish_locked();
}
```

## 16. pair41_accept

[esp32_wifi_link/main/wifi_link_main.c · 반영본 2466~2470행](../../esp32_wifi_link/main/wifi_link_main.c#L2466-L2470)

**역할**　STM32의 S41 공지와 이전 기동 번호를 확인한다.

**연결**　UART 수신기가 호출하며 정상 공지는 다음 E41을 예약한다.

**변경**　진단 도중 새 공지가 들어오면 상대가 현재 시험을 잃었을 수 있으므로 그 시험을 중단한다.

**교체 범위**　33739570 기준 2445~2447행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
    const char *reason = NULL;
    if (preview_owner.dry44 && bench_trial_active() && dp.phase < DP_STOP)
        cancel_bench_trial("new_offer");
    if (pair41.restart) reason = "RESTART";
    else if (!ok) reason = "FORMAT";
```

## 17. preview_step

[esp32_wifi_link/main/wifi_link_main.c · 반영본 2418~2437행](../../esp32_wifi_link/main/wifi_link_main.c#L2418-L2437)

**역할**　UART 작업에서 실제로 처리할 시험을 선택하고 정지 단계까지 진행한다.

**연결**　웹 예약과 센서 상태를 읽어 진단 시 link44_step_locked로만 보낸다.

**변경**　진단 중에는 기존 구동 송신기로 내려가지 않는다. 종료한 세션의 연결이 끝나고 정지 확인이 있을 때만 새로 시작할 수 있다.

**교체 범위**　33739570 기준 2403~2416행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
    if (preview_owner.finished && preview_owner.retired &&
        (dp.phase==DP_PASS || dp.phase==DP_ABORTED) && telemetry_is_stopped(&s_stm_telemetry) &&
        (preview_owner.dry44 ? dry44_inputs_locked(wifi_control_now()) :
         !strcmp(s_stm_telemetry.state,"DISARMED")) && s_stm_telemetry.encoder_valid &&
        wifi_control_now()-s_stm_telemetry.rx_ms<WIFI_CONTROL_TEL_MS) {
        uint32_t old=preview_owner.session;
        if (old<preview_owner.invalid_through) old=preview_owner.invalid_through;
        memset(&dp,0,sizeof dp);
        memset(&pv_trace, 0, sizeof pv_trace);
        memset(&pv_offers,0,sizeof pv_offers);
        memset(&preview_owner,0,sizeof preview_owner);
        preview_owner.invalid_through=old;
        pv_publish_locked();
    }
    if (preview_owner.dry44) {
        link44_step_locked();
        xSemaphoreGive(s_stm_lock);
        return;
    }
    const bool permitted = preview_check_locked();
```

## 18. preview_tel_locked · preview_reply

[esp32_wifi_link/main/wifi_link_main.c · 반영본 2360~2394행](../../esp32_wifi_link/main/wifi_link_main.c#L2360-L2394)

**역할**　상태 보고와 명령 회신을 각 시험의 판정기에 전달한다.

**연결**　stm_uart_handle_line이 받은 TEL은 진단용 정지 검사로, 회신은 단계 대조로 보낸 뒤 결과를 공개한다.

**변경**　S0 잠금 중의 FAULT와 ESTOP_ACTIVE를 진단에서만 요구한다. 기존 구동 시험의 DISARMED 판정은 유지한다.

**교체 범위**　33739570 기준 2358~2379행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c

#include "bench/link44.inc"

static void preview_tel_locked(const stm_telemetry_t *tel)
{
    if (preview_owner.dry44) {
        if (bench_trial_active()) link44_tel_locked(tel, wifi_control_now());
        preview_finish_locked();
        return;
    }
    preview_check_locked();
    const dp_phase_t before = dp.phase;
    const uint64_t now = wifi_control_now();
    accept_bench_telemetry(tel, now);
    update_trial_trace_locked(before, tel, now);
    preview_finish_locked();
}

static void preview_reply(const char *line)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    if (preview_owner.dry44) {
        link44_reply_locked(line, wifi_control_now());
        preview_finish_locked();
        xSemaphoreGive(s_stm_lock);
        return;
    }
    preview_check_locked();
    const dp_phase_t before = dp.phase;
    const uint64_t now = wifi_control_now();
    accept_bench_reply(line, now);
    update_trial_trace_locked(before, NULL, now);
    preview_finish_locked();
    xSemaphoreGive(s_stm_lock);
}
```

## 19. preview_write

[esp32_wifi_link/main/wifi_link_main.c · 반영본 2276~2285행](../../esp32_wifi_link/main/wifi_link_main.c#L2276-L2285)

**역할**　일반 정지 이외의 송신 직전에 조작권을 한 번 더 확인한다.

**연결**　진단 처리기와 기존 송신기가 사용한다. UART 쓰기 전에 잠금을 해제한다.

**변경**　진단에서는 중단 요청과 최신 센서도 확인한다. DISARM은 이 조건을 기다리지 않는다.

**교체 범위**　33739570 기준 2276~2283행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
    if (dp.phase != DP_STOP) {
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
        const uint64_t now = wifi_control_now();
        const bool commit = preview_permitted_locked(now) &&
            (!preview_owner.dry44 || (!preview_owner.stop_requested && dry44_inputs_locked(now)));
        if (!commit) dp.failure = preview_owner.loss;
        xSemaphoreGive(s_stm_lock);
        if (!commit) return -1;
    }
    return uart_write_bytes(port, line, n);
```

## 20. linkPanel44 · start · submit · send · receive · tick · stop

[esp32_wifi_link/main/ui/link44.inc · 반영본 1~115행](../../esp32_wifi_link/main/ui/link44.inc#L1-L115)

**역할**　선택한 쪽의 통신 확인을 한 번 수행하고 다음 화면 상태를 처리한다.

**연결**　WebSocket 상태를 확인한 뒤 start가 사용자의 클릭을 받고 submit이 새 진단 번호를 send에 넘긴다. tick은 만료를 감시하고 stop은 중단 요청을 처리한다.

**변경**　번호 갱신 중 클릭을 최대 150ms만 보관한다. 조건이 깨지면 전송 전 선택을 취소한다. 전송 후 중단은 기존 경로를 따르고 자동 재시도하지 않는다.

**교체 범위**　33739570 기준 1~1행 양 끝 포함. 기존 파일이 없는 경우 새 파일 전체를 쓴다. 다른 파일에 중복해서 붙이지 않는다.

```c
    "<section id=\"test44\" style=\"display:block;padding:16px;border:1px solid #c6d7dd;border-radius:12px;background:white\">\n"
    "  <strong>공중 시험 통신 확인 · C-44.1</strong>\n"
    "  <p>모터 출력 차단 · S0 잠금 유지 · USB 전원 전용</p>\n"
    "  <div class=\"row\" style=\"flex-wrap:wrap\">\n"
    "    <button disabled id=\"test44L\">왼쪽 통신 확인</button>\n"
    "    <button disabled id=\"test44R\">오른쪽 통신 확인</button>\n"
    "    <button disabled id=\"stop44\" style=\"color:#983d1f\">중단 · Space</button>\n"
    "  </div>\n"
    "  <p id=\"result44\" role=\"status\">두 보드와 센서 확인 중</p>\n"
    "</section>\n"
    "<script>\n"
    "function linkPanel44(ws){\n"
    "  const get=id=>document.getElementById(id), result=get('result44'), cancel=get('stop44');\n"
    "  const left=get('test44L'), right=get('test44R'), now=()=>performance.now();\n"
    "  const valid=v=>Number.isInteger(v)&&v>0&&v<=0xffffffff;\n"
    "  let last=null, at=0, started=0, lastSend=0, q=0, pending=0, ending=false, done=false;\n"
    "  let choice=null;\n"
    "  function enable(ok){left.disabled=right.disabled=!ok}\n"
    "  function finish(text){\n"
    "    choice=null;done=true;enable(false);cancel.disabled=true;result.textContent=text;\n"
    "  }\n"
    "  function send(op,suffix){\n"
    "    if(ws.readyState!==WebSocket.OPEN||ws.bufferedAmount>0)return lost();\n"
    "    pending=++q;lastSend=now();\n"
    "    try{ws.send('BV,'+op+',b='+last.boot+',s='+last.session+',q='+q+suffix)}\n"
    "    catch{lost()}\n"
    "  }\n"
    "  function lost(){\n"
    "    if(!done)finish(q?'연결 끊김 · 정지 미확인':'연결 종료');\n"
    "    ws.close();\n"
    "  }\n"
    "  function stop(){\n"
    "    if(choice)return finish('선택 취소 · 전송 전');\n"
    "    if(!q||done||ending)return;\n"
    "    ending=true;cancel.disabled=true;result.textContent='중단 요청 · 정지 확인 중';\n"
    "    send('RELEASE',',sel=1');\n"
    "  }\n"
    "  function submit(tag){\n"
    "    choice=null;started=now();\n"
    "    result.textContent='통신 확인 중 · 0 / 45';\n"
    "    send('LINK',',k='+last.k44+',p='+tag);\n"
    "  }\n"
    "  function start(tag){\n"
    "    if(choice||q||done||!last||now()-at>=150||document.hidden)return;\n"
    "    enable(false);cancel.disabled=false;\n"
    "    if(valid(last.k44))return submit(tag);\n"
    "    choice={tag,time:now()};\n"
    "    result.textContent='새 통신 번호 대기 중';\n"
    "  }\n"
    "  left.onclick=()=>start('MXULF090050143');\n"
    "  right.onclick=()=>start('MXURF090050167');\n"
    "  cancel.onclick=stop;\n"
    "  addEventListener('keydown',e=>{if(e.code==='Space'&&(choice||q)&&!done){e.preventDefault();stop()}});\n"
    "  addEventListener('blur',stop);\n"
    "  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});\n"
    "  function tick(){\n"
    "    if(done)return;\n"
    "    if(choice&&(now()-choice.time>=150||now()-at>=150))return stop();\n"
    "    if(!q){if(now()-at>=150)enable(false);return}\n"
    "    if(now()-at>=500||now()-started>=8000)return lost();\n"
    "    if(now()-at>=150||pending&&now()-lastSend>=150)stop();\n"
    "  }\n"
    "  function receive(x){\n"
    "    if(done)return !!q;\n"
    "    if(!q){\n"
    "      if(x.kind!=='pv_state')return false;\n"
    "      const offered=valid(x.k44)&&x.wait44===undefined;\n"
    "      const renewing=x.k44===0&&x.wait44===true;\n"
    "      const ok=x.phase==='WAIT'&&x.drive===false&&x.fresh===true&&(offered||renewing)&&\n"
    "        valid(x.boot)&&valid(x.session)&&x.ticket===0&&x.owner===0&&x.sel===0;\n"
    "      if(choice&&(!ok||document.hidden||x.boot!==last.boot||x.session!==last.session||\n"
    "          now()-choice.time>=150||now()-at>=150)){stop();return true}\n"
    "      last=ok?x:null;at=now();\n"
    "      if(choice){\n"
    "        if(offered)submit(choice.tag);\n"
    "        return true;\n"
    "      }\n"
    "      enable(ok);\n"
    "      const label=ok?'통신 확인 가능 · 한쪽을 선택해 줘':'기동 회신과 센서 조건 확인 중';\n"
    "      if(result.textContent!==label)result.textContent=label;\n"
    "      return String(x.phase).startsWith('LINK');\n"
    "    }\n"
    "    if(x.kind!=='pv_ack'&&x.kind!=='pv_state')return false;\n"
    "    if(x.boot!==last.boot||x.session!==last.session){lost();return true}\n"
    "    if(x.kind==='pv_ack'){\n"
    "      if(x.q===pending){\n"
    "        pending=0;\n"
    "        if(!x.accepted&&!ending){\n"
    "          if(x.q===1)finish('선택 거부 · 통신 확인을 시작하지 못했어');\n"
    "          else{\n"
    "            // A HOLD can arrive after the ESP has already sent DISARM.\n"
    "            ending=true;cancel.disabled=true;result.textContent='유지 종료 · 정지 확인 중';\n"
    "          }\n"
    "        }\n"
    "      }\n"
    "      return true;\n"
    "    }\n"
    "    if(x.phase==='WAIT'&&pending===1)return true;\n"
    "    if(x.owner!==last.session||x.sel!==1||x.drive!==false||x.ticket!==0||\n"
    "       !Number.isInteger(x.echoes)||x.echoes<0||x.echoes>45){lost();return true}\n"
    "    tick();if(done)return true;\n"
    "    at=now();\n"
    "    if(x.phase==='LINK_OK'&&x.echoes===45)finish('통신 45 / 45 · 정지 확인');\n"
    "    else if(x.phase==='LINK_UNCONFIRMED')finish('정지 미확인 · 추가 시험 보류');\n"
    "    else if(x.phase==='LINK_ABORTED')finish('중단 · 정지 확인 · '+x.reason);\n"
    "    else if(x.phase==='LINK_STOP'){ending=true;cancel.disabled=true;result.textContent='정지 확인 중'}\n"
    "    else if(x.phase==='LINK'&&!ending){\n"
    "      result.textContent='통신 확인 중 · '+x.echoes+' / 45';\n"
    "      if(!pending&&valid(x.k44)&&now()-lastSend>=75)send('HOLD',',k='+x.k44+',sel=1');\n"
    "    }\n"
    "    return true;\n"
    "  }\n"
    "  return {receive,tick,clear(){if(!done)finish(q?'연결 종료 · 정지 미확인':'연결 종료')}};\n"
    "}\n"
    "</script>\n"
```

## 21. connectPreview

[esp32_wifi_link/main/ui/duty_page.inc · 반영본 651~695행](../../esp32_wifi_link/main/ui/duty_page.inc#L651-L695)

**역할**　기존 브라우저 화면의 연결과 종료를 관리한다.

**연결**　같은 소켓에서 진단 메시지와 기존 관측 상태를 배분한다.

**변경**　별도 소켓은 열지 않는다. 연결을 잃으면 진단 버튼을 잠그고 진행 중인 정지 확인을 미확인으로 표시한다.

**교체 범위**　33739570 기준 650~690행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
    "function connectPreview(){\n"
    "  const ws=new WebSocket((location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws');\n"
    "  let timer=null,lastState=performance.now();\n"
    "  const check44=linkPanel44(ws);\n"
    "  mount({\n"
    "    now:()=>performance.now(),\n"
    "    send(text){\n"
    "      if(ws.readyState!==WebSocket.OPEN || ws.bufferedAmount>0){\n"
    "        ws.close();\n"
    "        throw Error('연결 지연');\n"
    "      }\n"
    "      ws.send(text);\n"
    "    },\n"
    "    bind(receive,tick,lost){\n"
    "      let ended=false;\n"
    "      function disconnect(){\n"
    "        if(ended)return;\n"
    "        ended=true;\n"
    "        check44.clear();\n"
    "        k1Panel.clear('연결 종료');\n"
    "        clearInterval(timer);\n"
    "        lost();\n"
    "        ws.close();\n"
    "      }\n"
    "      ws.onopen=()=>{if(!ended)ws.send('HELLO')};\n"
    "      ws.onmessage=e=>{\n"
    "        if(ended)return;\n"
    "        let x;\n"
    "        try{x=JSON.parse(e.data)}catch{disconnect();return}\n"
    "        if(!x || typeof x!=='object'){disconnect();return}\n"
    "        if(x.source==='STM_UART'||x.source==='ESP_ONLY')k1Panel.update(x);\n"
    "        if(x.kind==='pv_state')lastState=performance.now();\n"
    "        else if(x.kind!=='pv_ack' && x.source!=='STM_UART')return;\n"
    "        if(check44.receive(x))return;\n"
    "        receive(x);\n"
    "      };\n"
    "      ws.onclose=ws.onerror=disconnect;\n"
    "      window.addEventListener('offline',disconnect);\n"
    "      window.addEventListener('pagehide',disconnect);\n"
    "      timer=setInterval(()=>{\n"
    "        tick();\n"
    "        check44.tick();\n"
    "        if(performance.now()-lastState>=2000)disconnect();\n"
    "      },25);\n"
    "    }\n"
```

## 22. PAGE

[esp32_wifi_link/main/ui/duty_page.inc · 반영본 31~36행](../../esp32_wifi_link/main/ui/duty_page.inc#L31-L36)

**역할**　ESP32의 기본 시험 페이지 구성을 정한다.

**연결**　page_get이 조립된 HTML을 브라우저에 보낸다.

**변경**　K1 전압 표시 아래에 진단 전용 버튼과 결과를 배치한다. 기존 구동 메뉴는 잠겨 있다.

**교체 범위**　33739570 기준 31~35행 양 끝 포함. 이 구간의 앞뒤 코드는 그대로 둔다.

```c
    "<header><span>TMR　/　SENSOR-LINK " BENCH_UI_REV "</span><span id=\"source\">직진 · 회전 · 공중 모터 측정</span></header>\n"
    "<h1>센서와 통신 확인</h1>\n"
#include "k1_panel.inc"
#include "link44.inc"
    "<p>아래 구동 메뉴는 잠겨 있어. C-44는 위의 통신 확인만 사용해.</p>\n"
    "<section><div><fieldset id=\"form\">\n"
```
