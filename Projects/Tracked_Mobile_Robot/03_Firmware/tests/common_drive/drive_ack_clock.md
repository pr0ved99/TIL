# DV1 · 회신을 만들 때와 UART 송신을 요청할 때를 구분하기

2026-12-31 · [실물 인계 2차 기록](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_02/README.md) · [이전판 재생](replay_ack_clock_before.py) · [수정판 검사](../track_183/test_drive_ack_clock.py) · [목표 기한 판정](../../shared/drive_set_timing.h#L27-L46)

**후속 변경**　아래 코드는 송신 시각을 수정한 당시의 기록이다. 현재 선언과 `uart_tx_poll`의 DV1 송신 조건은 [종료 회신 우선 처리](drive_off_order.md)에 있다.

**STM32가 이전 회신을 보내기 위해 기다린 시간까지 다음 속도 명령의 전달 지연으로 계산하던 부분을 고쳤다.** 목표 하나의 최대 유효시간은 그대로 200 ms다. ESP32 펌웨어와 통신 형식은 유지했다. 두 STM32 파일에는 아래 코드가 이미 반영돼 있다.

## 337 ms 만에 멈춘 기록으로 본 차이

브라우저가 2초 주행을 요청했다. 이 2초는 주행의 전체 상한이고 각 속도 명령인 `SET`은 그 안에서도 계속 갱신돼야 한다. 실물에서 STM32는 14번까지 접수·적용한 후 `TARGET_EXPIRED`로 출력을 껐다. ROS 2에는 아직 제어권이 넘어가지 않았다.

1. **기록에서 확인한 값**　14번을 보낼 때 ESP32는 200 ms에서 이미 지난 81 ms와 여유 2 ms를 뺀 117 ms를 보냈다. 직전 회신을 받고 기다린 시간의 하한 `hold`는 20 ms였다. STM32의 14번 접수는 88,316 ms, 출력 종료는 88,379 ms였다. 기록에서 역산한 14번의 잔여 시간은 61~63 ms다.
2. **기존 계산에서 생긴 문제**　STM32가 13번 직접 회신 `A`를 만들 때 이미 상태 보고 `TEL`을 보내고 있다면 `A`는 대기한다. ESP32가 `A`를 받기 전의 이 대기는 `hold`에 잡히지 않는다. 기존에는 STM32가 회신을 만든 순간부터 경과 시간을 재므로 이 대기까지 14번의 전달 시간에 더했다.
3. **새 기준**　STM32가 `HAL_UART_Transmit_IT`를 호출하기 직전에 자체 시각을 읽는다. HAL이 송신 시작을 승인한 `A`에 한해 회신 내용과 그 시각을 같이 저장한다. 다음 SET을 받을 때 이 값을 쓴다. 시각을 읽은 뒤의 HAL 처리 시간과 선로 전송 시간은 계속 포함한다. 송신 완료 인터럽트나 ESP32 수신 시각으로 기준을 옮기면 직전 회신의 전달 시간을 빠뜨릴 수 있다.

### 같은 명령을 PC에서 재생하면

실물의 14→15번 ESP32 전송 기록 간격은 70 ms였다. 아래에서는 **STM32에서도 두 명령 사이에 70 ms가 지났다고 가정**한다. 시각은 모두 STM32 기준 ms다. 13번 회신 생성은 88,244 ms로 두고 TEL이 88,242 ms부터 UART를 쓰는 시간을 세 가지로 바꿨다. PC 검사는 모든 시각에서 87,042를 뺀 수를 쓴다.

| 계산 기준 | 기준 시각 | 14번에서 더 빼는 시간 | 14번 잔여 시간 | 70 ms 후 15번 |
|---|---:|---:|---:|---|
| 기존 회신 생성 | 88,244 | 54 | 63 | 7 ms 전에 이미 만료 |
| 새 송신 요청 · TEL 19 ms | 88,261 | 37 | 80 | 접수, 10 ms 여유 |
| 새 송신 요청 · TEL 20 ms | 88,262 | 36 | 81 | 접수, 11 ms 여유 |
| 새 송신 요청 · TEL 25 ms | 88,267 | 31 | 86 | 접수, 16 ms 여유 |

25 ms 조건에서 이전 계산은 `117 − ((88,316 − 88,244) + 2 − 20) = 63 ms`다. 수정 후에는 `117 − ((88,316 − 88,267) + 2 − 20) = 86 ms`다. 차이 23 ms는 13번 회신이 생성된 뒤 UART를 기다린 시간이다. TEL의 전체 길이 25 ms를 일괄 가산하지 않는다.

**실물에서 13번의 송신 시작과 15번의 STM32 도착 여부는 기록되지 않았다.** 15번이 실제로 유실됐거나 새 기한까지 도착하지 않았다면 수정판도 멈춘다. 이 변경으로 당시 중단 원인 전체가 밝혀졌다고 볼 수 없다.

## 메인 루프 안의 처리 순서

| 순서 | 함수 | 남기는 값 |
|---|---|---|
| 1 | `dv_ack` | 다음에 보낼 `dv.reply`에 요청 번호·CRC와 직접 회신 표시 `A`를 남긴다. |
| 2 | `uart_tx_poll → dv_prepare_feedback` | UART가 비었을 때 최신 상태를 담아 송신 버퍼에 쓴다. 직전 성공 회신 `dv.ack`은 아직 보존한다. |
| 3 | `uart_tx_poll → dv_finish_feedback` | HAL 호출 직전 시각과 반환 결과를 받아 성공한 `A`만 `dv.ack`과 `dv.ack_tx_ms`로 확정한다. |
| 4 | `dv_set` | 현재 목표가 살아 있는지 먼저 검사한다. 새 SET이 인용한 회신 번호와 세션을 검증하고 경과 상한에서 `hold`를 뺀 만큼만 차감한다. |

적용·정지 상태를 알리는 `E`는 기준을 바꾸지 않는다. 송신 요청이 거절되면 [기존 UART 오류 처리](https://github.com/pr0ved99/TIL/blob/744dc8700e77bf0f337a167a4ccb3425e01b626a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L487-L501)가 출력을 끈다. HAL이 시작을 승인한 뒤 전송이 끝나지 않는 경우에도 기존 `s_tx_started_ms` 기반 감시는 유지한다. [PI 적용과 회신 대기 분리](drive_mailbox.md), 20 ms PWM 적용 기한, 300 ms 통신 감시와 비상정지 처리는 그대로다.

## 검증 결과와 통과 기준

- **이전판 비교 3건**　`cf2df20f`의 STM32 송신·주행 파일을 PC 임시 폴더에 읽어 세 조건에 재생했다. 모두 출력 시작 후 337 ms에 `TARGET_EXPIRED`로 끝나고 뒤늦은 15번으로 재출발하지 않았다.
- **수정판 17건**　세 조건 모두 15번이 70 ms 뒤에 오거나 만료 1 ms 전에 오면 접수했다. 기한과 동시에 도착하거나 누락되거나 새 SET 자체의 잔여 시간이 부족하면 기존 목표의 기한에 출력이 0이 됐다. 중간에 `APPLIED` 알림이 와도 기준이 바뀌지 않았다. 추가로 `HAL_BUSY`를 모의해 직전 12번 회신과 시각 보존, 출력 0과 후속 재출발 차단을 확인했다. 마지막 한 건은 15번까지 저장된 명령을 쓰고 16번부터 50 ms마다 가상의 유효 목표를 보내 2,000 ms에 `OUTPUT_OFF`, 이후 `STOPPED`와 `TIME_LIMIT`를 확인했다.
- **전체 PC 검사 552건 통과**　수정판 17건을 포함한다. TRK183·MAN181, ROS 2 로컬 통신, USB·Wi-Fi 모니터 검사다. 이전판 3건은 별도다. 공통 헤더 및 ESP32 호스트 검사는 ASan·UBSan으로도 통과했다. 시험에서 실제 모터나 보드에 명령을 보내지 않았다.
- **사용자 STM32 Debug 빌드**　03시 20분 06초 KST의 `stm32_uart_mvp.elf`에서 `TMR_TRACK183_ENABLED=1`과 `TMR_AIR48_ENABLED=0` 구성의 코드를 대조했다. 빌드 정의는 `Debug/Core/Src/subdir.mk`에서 확인했다. ELF SHA-256은 `de2720dd6dcb1f4cfc8033f2c9ad87fb4daf0901b0ac43ce5345069bad305ff0`이다.
- **ARM 코드 대조**　`uart_tx_poll`에서 `dv_prepare_feedback` 호출 위치 `0x080073e4`, `HAL_GetTick` `0x08007532`, `HAL_UART_Transmit_IT` `0x08007542`, `dv_finish_feedback` `0x0800756e` 순이다. `dv_ack`의 시각 읽기가 없어졌고 `dv_finish_feedback`에서 성공 여부와 `'A'`를 확인한다.
- **실물 확인 범위**　[STM32 Run과 USB 준비 잠금](../../../assets/logs/sensor_design/2026-12-31_common_drive/ack_clock_idle/README.md)을 확인했다. 늦은 USB 인식과 겹친 STM32 재기동 뒤 ESP32만 다시 기동해 MATCH를 확인했다. [수정판 주행과 인계 3차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_handoff_03/README.md)에서 14→15번의 ESP32 전송 간격은 61·79 ms였고 두 건 모두 15번을 접수해 2초에 `TIME_LIMIT`·`STOPPED`를 보고했다. 첫 주행과 같은 기동에서 ROS 2 좌우 0 접수·적용·반납까지 확인했다. 이전판에서 15번이 실제로 도착했는지는 여전히 미확정이다.

### PC 비교 다시 실행하기

`Projects/Tracked_Mobile_Robot` 폴더에서 실행한다. 이전판 재생에는 로컬 Git의 `cf2df20f` 객체가 필요하다. 작업 중인 소스와 보드 빌드 파일은 그대로 둔다.

~~~bash
python3 -B -m pytest -p no:cacheprovider -q \
    03_Firmware/tests/common_drive/replay_ack_clock_before.py \
    03_Firmware/tests/track_183/test_drive_ack_clock.py
~~~

## 함수별 변경 6곳

기존 범위는 수정 전 `cf2df20f`의 소스로, 교체 후 범위는 `744dc870`의 소스로 연결된다. 아래 여섯 블록을 원본 범위에 대입한 결과를 현재 두 파일 전체와 대조했다.

## drive_runtime.inc

### 1. dv 상태와 ack_tx_ms

**기존 코드**　`cf2df20f`의 `drive_runtime.inc` 9~17행

~~~c
static struct {
    bool active, ending, started, changing;
    drive_begin_t begin;
    drive_feedback_frame_t ack, reply;
    drive_timed_target_t mailbox;
    uint32_t ack_ms, first_on, pi_dt, sampled, idle_since;
    int64_t left, right;
    unsigned quiet;
} dv;
~~~

**교체 코드**

- **역할**　현재 주행 세션, 다음 제어에 쓸 목표, 보낼 회신과 이미 보낸 직접 회신을 보관한다.
- **연결**　메인 루프에서 `dv_finish_feedback`이 `dv.ack`과 `dv.ack_tx_ms`를 함께 쓰고 `dv_set`이 두 값을 함께 읽는다.
- **변경**　`ack_ms`를 `ack_tx_ms`로 바꿔 시각의 의미를 명시한다. 기존 필드를 재사용하므로 시각 저장 공간이 추가되지 않는다.
- **교체 범위**　[`drive_runtime.inc` 기존 9~17행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L9-L17) 전체를 교체한다. 앞의 소유권 주석과 뒤의 `dv_deadline` 부분은 유지한다. [교체 후 9~17행](https://github.com/pr0ved99/TIL/blob/744dc8700e77bf0f337a167a4ccb3425e01b626a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L9-L17)이다.

~~~c
static struct {
    bool active, ending, started, changing;
    drive_begin_t begin;
    drive_feedback_frame_t ack, reply;
    drive_timed_target_t mailbox;
    uint32_t ack_tx_ms, first_on, pi_dt, sampled, idle_since;
    int64_t left, right;
    unsigned quiet;
} dv;
~~~

### 2. dv_take_feedback → dv_prepare_feedback · dv_finish_feedback

**기존 코드**　`cf2df20f`의 `drive_runtime.inc` 35~48행

~~~c
static uint16_t dv_take_feedback(char *out, size_t size)
{
    drive_feedback_frame_t *f = &dv.reply;
    ++f->reply_seq;
    int n = drive_format_feedback(out, size, &dv.begin, f);
    if (!n) {
        f->kind = 0;
        if (dv.active) air48_trip("dv_format");
        return 0;
    }
    if (f->kind == 'A') dv.ack = *f;
    f->kind = 0;
    return (uint16_t)n;
}
~~~

**교체 코드**

- **역할**　보낼 회신을 UART 버퍼에 쓰고, 송신 시작 결과에 따라 다음 SET의 비교 기준을 확정한다.
- **연결**　`uart_tx_poll`이 송신 전에 `dv_prepare_feedback`을 부른다. 길이가 양수이면 HAL 호출 뒤 `dv_finish_feedback`에 성공 여부와 호출 직전 시각을 넘긴다.
- **변경**　기존에는 문자열이 만들어지면 송신이 거절돼도 기준 회신이 바뀌었다. 이제 준비 단계에서는 순번과 문자열만 만든다. 형식 오류는 기존대로 처리한다. HAL이 승인한 `A`만 기준 회신과 시각을 함께 바꾼다. `E` 또는 실패 때는 앞의 기준을 보존하고 대기 표시를 지운다.
- **교체 범위**　[`drive_runtime.inc` 기존 35~48행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L35-L48) 전체를 교체한다. 앞의 `dv_feedback_pending`과 뒤의 `dv_ack` 부분은 유지한다. [교체 후 35~57행](https://github.com/pr0ved99/TIL/blob/744dc8700e77bf0f337a167a4ccb3425e01b626a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L35-L57)이다.

~~~c
static uint16_t dv_prepare_feedback(char *out, size_t size)
{
    drive_feedback_frame_t *f = &dv.reply;
    ++f->reply_seq;
    int n = drive_format_feedback(out, size, &dv.begin, f);
    if (!n) {
        f->kind = 0;
        if (dv.active) air48_trip("dv_format");
        return 0;
    }
    return (uint16_t)n;
}

/* Main-loop only. Keep the reference and its timestamp together. The peer
 * can measure hold only after this A arrives. Queue time precedes its TX. */
static void dv_finish_feedback(bool started, uint32_t tx_ms)
{
    if (started && dv.reply.kind == 'A') {
        dv.ack = dv.reply;
        dv.ack_tx_ms = tx_ms;
    }
    dv.reply.kind = 0;
}
~~~

### 3. dv_ack

**기존 코드**　`cf2df20f`의 `drive_runtime.inc` 50~57행

~~~c
static void dv_ack(uint32_t tx, uint16_t crc)
{
    dv.reply.kind = 'A';
    dv.reply.request_tx = tx;
    dv.reply.request_crc = crc;
    /* Include the TX wait in the next SET's transit bound. */
    dv.ack_ms = HAL_GetTick();
}
~~~

**교체 코드**

- **역할**　요청을 받아 직접 회신 `A`가 필요하다고 표시한다.
- **연결**　`dv_open`, `dv_set`과 `dv_line`의 END 처리가 요청 번호와 CRC를 넘긴다. `dv_prepare_feedback`이 나중에 이 값과 당시의 보고 상태를 함께 읽는다.
- **변경**　예약할 때 시각을 읽던 줄을 뺐다. UART가 TEL을 보내는 중이라면 이때부터 송신 요청까지의 대기가 다음 목표의 지연에 잘못 포함됐기 때문이다.
- **교체 범위**　[`drive_runtime.inc` 기존 50~57행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L50-L57) 전체를 교체한다. 앞의 회신 처리 함수들과 뒤의 `dv_event` 부분은 유지한다. [교체 후 59~64행](https://github.com/pr0ved99/TIL/blob/744dc8700e77bf0f337a167a4ccb3425e01b626a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L59-L64)이다.

~~~c
static void dv_ack(uint32_t tx, uint16_t crc)
{
    dv.reply.kind = 'A';
    dv.reply.request_tx = tx;
    dv.reply.request_crc = crc;
}
~~~

### 4. dv_set

**기존 코드**　`cf2df20f`의 `drive_runtime.inc` 237~293행

~~~c
static void dv_set(const drive_rx_set_t *s, uint32_t now)
{
    const char *fault = air48_guard(&now, false);
    if (fault) { air48_trip(fault); return; }
    uint32_t left = drive_remaining_ms(dv.mailbox.remaining_ms, now - dry44.stamp);
    drive_set_check_t check = drive_check_received_set(&dv.begin, &dv.ack, left, s,
        (uint64_t)(now - dv.ack_ms) + 2U);
    if (check.action == DRIVE_SET_EXPIRED) { air48_trip("target_expired"); return; }
    if (check.action != DRIVE_SET_ACCEPT || dv.reply.kind == 'A') return;
    dv.mailbox = s->command;
    dv.mailbox.remaining_ms = check.remaining_ms;
    dry44.stamp = s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    s_last_seq = s->tx;
    drive_feedback_t *r = &dv.reply.report;
    r->accepted_seq = dv.mailbox.update.target_seq;
    r->state = DRIVE_REPLY_ACCEPTED;
    dv_ack(s->tx, s->crc);
    const drive_speed_target_t target = dv.mailbox.update.target;
    int v[] = {target.left_cps, target.right_cps};
    bool zero = !v[0] && !v[1];
    bool change = zero;
    for (unsigned i=0; i<2; ++i)
        if (v[i] && dv_sign(v[i]) != trk.plan.sign[i]) change = true;
    if (change && !dv.changing) {
        motor_output_stop_all();
        air48.on = air48.off = 0;
        dv.changing = true;
        dv.pi_dt = 0;
        dv_reset_still(now);
        memset(&g179, 0, sizeof g179);
        trk.tracking = false;
        trk.integral[0] = trk.integral[1] = 0;
        if (air48.phase != A48_ARM) air48.phase = A48_ZERO;
    }
    if (zero) {
        if (!trk_output_matches(0,0)) { air48_trip("output"); return; }
        r->applied_seq = r->accepted_seq;
        r->state = dv.quiet >= 2U ? DRIVE_REPLY_STOPPED : DRIVE_REPLY_OUTPUT_OFF;
    } else if (!dv.changing) {
        for (unsigned i=0; i<2; ++i) {
            if (v[i] || !trk.plan.sign[i]) continue;
            trk.plan.sign[i] = 0;
            trk.integral[i] = 0;
            if (air48.phase == A48_RUN) {
                /* Discard an uncommitted pair. Drop this channel at the next
                 * guarded write without changing the other channel's DIR. */
                if (!g179.pending) {
                    g179.pending = true;
                    g179.pending_ms = now;
                }
                g179.axis[i].next = 0;
                g179.axis[1U-i].next = g179.axis[1U-i].applied;
                dv.pi_dt = 0;
            }
        }
    }
}
~~~

**교체 코드**

- **역할**　새 SET의 세션·순번·기한을 검사하고 통과한 목표를 저장한다. 정지와 방향 전환에 필요한 출력 처리도 담당한다.
- **연결**　`dv_line`이 해석한 SET을 받아 `air48_guard`와 `drive_check_received_set`으로 검사한다. 통과하면 `dv.mailbox`와 접수 순번을 갱신하고 `dv_ack`을 예약한다. 이후 제어 루프가 저장된 목표를 읽는다.
- **변경**　직전 직접 회신의 송신 요청 시각으로 경과 상한을 계산한다. 32비트 시간 차를 먼저 구한 뒤 64비트로 넓혀 2 ms를 더한다. 기존 목표의 잔여 시간 `left` 검사를 유지하므로 기한이 끝난 뒤의 명령은 구동을 되살릴 수 없다.
- **교체 범위**　[`drive_runtime.inc` 기존 237~293행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L237-L293) 전체를 교체한다. 앞의 방향 전환 주석과 뒤의 `dv_ready` 및 그 주석 부분은 유지한다. [교체 후 244~300행](https://github.com/pr0ved99/TIL/blob/744dc8700e77bf0f337a167a4ccb3425e01b626a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L244-L300)이다.

~~~c
static void dv_set(const drive_rx_set_t *s, uint32_t now)
{
    const char *fault = air48_guard(&now, false);
    if (fault) { air48_trip(fault); return; }
    uint32_t left = drive_remaining_ms(dv.mailbox.remaining_ms, now - dry44.stamp);
    drive_set_check_t check = drive_check_received_set(&dv.begin, &dv.ack, left, s,
        (uint64_t)(now - dv.ack_tx_ms) + 2U);
    if (check.action == DRIVE_SET_EXPIRED) { air48_trip("target_expired"); return; }
    if (check.action != DRIVE_SET_ACCEPT || dv.reply.kind == 'A') return;
    dv.mailbox = s->command;
    dv.mailbox.remaining_ms = check.remaining_ms;
    dry44.stamp = s_last_cmd_ms = s_last_accepted_cmd_ms = now;
    s_last_seq = s->tx;
    drive_feedback_t *r = &dv.reply.report;
    r->accepted_seq = dv.mailbox.update.target_seq;
    r->state = DRIVE_REPLY_ACCEPTED;
    dv_ack(s->tx, s->crc);
    const drive_speed_target_t target = dv.mailbox.update.target;
    int v[] = {target.left_cps, target.right_cps};
    bool zero = !v[0] && !v[1];
    bool change = zero;
    for (unsigned i=0; i<2; ++i)
        if (v[i] && dv_sign(v[i]) != trk.plan.sign[i]) change = true;
    if (change && !dv.changing) {
        motor_output_stop_all();
        air48.on = air48.off = 0;
        dv.changing = true;
        dv.pi_dt = 0;
        dv_reset_still(now);
        memset(&g179, 0, sizeof g179);
        trk.tracking = false;
        trk.integral[0] = trk.integral[1] = 0;
        if (air48.phase != A48_ARM) air48.phase = A48_ZERO;
    }
    if (zero) {
        if (!trk_output_matches(0,0)) { air48_trip("output"); return; }
        r->applied_seq = r->accepted_seq;
        r->state = dv.quiet >= 2U ? DRIVE_REPLY_STOPPED : DRIVE_REPLY_OUTPUT_OFF;
    } else if (!dv.changing) {
        for (unsigned i=0; i<2; ++i) {
            if (v[i] || !trk.plan.sign[i]) continue;
            trk.plan.sign[i] = 0;
            trk.integral[i] = 0;
            if (air48.phase == A48_RUN) {
                /* Discard an uncommitted pair. Drop this channel at the next
                 * guarded write without changing the other channel's DIR. */
                if (!g179.pending) {
                    g179.pending = true;
                    g179.pending_ms = now;
                }
                g179.axis[i].next = 0;
                g179.axis[1U-i].next = g179.axis[1U-i].applied;
                dv.pi_dt = 0;
            }
        }
    }
}
~~~

## uart_mvp_protocol.c

### 5. uart_tx_poll에서 쓰는 DV1 함수 선언

**기존 코드**　`cf2df20f`의 `uart_mvp_protocol.c` 368~371행

~~~c
#if TMR_TRACK183_ENABLED
static bool dv_feedback_pending(void);
static uint16_t dv_take_feedback(char *out, size_t size);
#endif
~~~

**교체 코드**

- **역할**　송신 스케줄러가 아래에서 정의되는 DV1 회신 함수를 호출할 수 있게 한다.
- **연결**　`TMR_TRACK183_ENABLED`일 때만 `uart_tx_poll`과 `drive_runtime.inc`의 세 함수를 연결한다.
- **변경**　한 번에 회신을 꺼내던 함수의 선언을 준비와 결과 처리 두 선언으로 바꾼다. 대기 여부 검사와 조건부 컴파일 범위는 유지한다.
- **교체 범위**　[`uart_mvp_protocol.c` 기존 368~371행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L368-L371) 전체를 교체한다. 앞의 `link44_poll` 선언과 뒤의 `TMR_DRIVE_LINK_ENABLED` 블록 부분은 유지한다. [교체 후 368~372행](https://github.com/pr0ved99/TIL/blob/744dc8700e77bf0f337a167a4ccb3425e01b626a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L368-L372)이다.

~~~c
#if TMR_TRACK183_ENABLED
static bool dv_feedback_pending(void);
static uint16_t dv_prepare_feedback(char *out, size_t size);
static void dv_finish_feedback(bool started, uint32_t tx_ms);
#endif
~~~

### 6. uart_tx_poll

**기존 코드**　`cf2df20f`의 `uart_mvp_protocol.c` 559~650행

~~~c
static void uart_tx_poll(void){
    uint16_t length;
    uint32_t now_ms = HAL_GetTick();
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    link44_poll(now_ms);
#if TMR_DRIVE_LINK_ENABLED
    /* The guard can publish a newly completed K1 block. */
    now_ms = HAL_GetTick();
#endif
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
#if TMR_TRACK183_ENABLED
    /* Only serialize a DV1 report when USART1 can actually start it. */
    else if (dv_feedback_pending() && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dv_take_feedback((char *)s_tx_frame, sizeof s_tx_frame);
        if (!length) return;
    }
#endif
    else if (dry44.pending && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dry44.pending;
        dry44.pending = 0;
        memcpy(s_tx_frame, dry44.reply, length);
    }
#endif
    else if (s_tx_tel_len != 0U){
        length = s_tx_tel_len;
        s_tx_tel_len = 0U;
        /* Do not transmit a TEL that aged behind a response burst. */
        if ((uint32_t)(now_ms - s_tx_tel_ms) > UART_TX_SAMPLE_MAX_MS){
            return;
        }
        memcpy(s_tx_frame, s_tx_tel, length);
    }
#if TMR_GYRO_STREAM_ENABLED
    else if (uart_tx_select_gyro(now_ms)) {
        length = s_tx_gyro_len;
        s_tx_gyro_len = 0U;
        if ((uint32_t)(now_ms - s_tx_gyro_ms) > UART_TX_SAMPLE_MAX_MS) {
            return;
        }
        memcpy(s_tx_frame, s_tx_gyro, length);
    }
#endif
#if TMR_K1_RUNTIME_ENABLED
    else if (s_tx_k1_len != 0U) {
        length = s_tx_k1_len;
        s_tx_k1_len = 0U;
        if (now_ms - s_tx_k1_ms > UART_TX_SAMPLE_MAX_MS) return;
        memcpy(s_tx_frame, s_tx_k1, length);
    }
    else {
        length = pair41_offer((char *)s_tx_frame, sizeof s_tx_frame, now_ms);
#if TMR_TRACK183_ENABLED
        /* Monitoring never reserves a response slot or delays a queued control frame. */
        if (!length && link_synced && !s_rx_desync_pending &&
            s_rx_line_mode == UART_RX_COLLECT && !s_line_len && !ring_buffer_available(&s_rx_rb))
            length = track183_take_monitor();
#endif
        if (!length) return;
    }
#else
    else{
        return;
    }
#endif
    s_tx_started_ms = now_ms;
    s_tx_completed = 0U;
    s_tx_active = 1U;
    if (HAL_UART_Transmit_IT(s_uart, s_tx_frame, length) != HAL_OK){
        uart_tx_force_safe();
    }
}
~~~

**교체 코드**

- **역할**　진행 중인 송신을 감시하고 다음 프레임을 골라 인터럽트 방식 송신을 요청한다.
- **연결**　`uart_mvp_process`에서 호출한다. DV1 프레임은 `dv_prepare_feedback`으로 만들고 `HAL_UART_Transmit_IT` 반환값에 따라 `dv_finish_feedback`으로 건넨다. 송신 완료 인터럽트는 기존대로 완료 표시만 갱신한다.
- **변경**　`dv_selected`로 이번 프레임의 종류를 구분한다. 기존 송신 감시용 `s_tx_started_ms`를 저장한 뒤 DV1일 때만 HAL 호출 직전에 시각을 다시 읽는다. 실패하면 먼저 `uart_tx_force_safe`를 실행한다. 다른 프레임의 우선순위와 감시 기준은 그대로다.
- **교체 범위**　[`uart_mvp_protocol.c` 기존 559~650행](https://github.com/pr0ved99/TIL/blob/cf2df20fb2f461f0909a94407f0238c49d0a88ed/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L559-L650) 전체를 교체한다. 앞의 `uart_tx_select_gyro`와 뒤의 `uart_sendf` 부분은 유지한다. [교체 후 560~662행](https://github.com/pr0ved99/TIL/blob/744dc8700e77bf0f337a167a4ccb3425e01b626a/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L560-L662)이다.

~~~c
static void uart_tx_poll(void){
    uint16_t length;
    uint32_t now_ms = HAL_GetTick();
#if TMR_TRACK183_ENABLED
    bool dv_selected = false;
#endif
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    link44_poll(now_ms);
#if TMR_DRIVE_LINK_ENABLED
    /* The guard can publish a newly completed K1 block. */
    now_ms = HAL_GetTick();
#endif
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
#if TMR_TRACK183_ENABLED
    /* Only serialize a DV1 report when USART1 can actually start it. */
    else if (dv_feedback_pending() && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dv_prepare_feedback((char *)s_tx_frame, sizeof s_tx_frame);
        if (!length) return;
        dv_selected = true;
    }
#endif
    else if (dry44.pending && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dry44.pending;
        dry44.pending = 0;
        memcpy(s_tx_frame, dry44.reply, length);
    }
#endif
    else if (s_tx_tel_len != 0U){
        length = s_tx_tel_len;
        s_tx_tel_len = 0U;
        /* Do not transmit a TEL that aged behind a response burst. */
        if ((uint32_t)(now_ms - s_tx_tel_ms) > UART_TX_SAMPLE_MAX_MS){
            return;
        }
        memcpy(s_tx_frame, s_tx_tel, length);
    }
#if TMR_GYRO_STREAM_ENABLED
    else if (uart_tx_select_gyro(now_ms)) {
        length = s_tx_gyro_len;
        s_tx_gyro_len = 0U;
        if ((uint32_t)(now_ms - s_tx_gyro_ms) > UART_TX_SAMPLE_MAX_MS) {
            return;
        }
        memcpy(s_tx_frame, s_tx_gyro, length);
    }
#endif
#if TMR_K1_RUNTIME_ENABLED
    else if (s_tx_k1_len != 0U) {
        length = s_tx_k1_len;
        s_tx_k1_len = 0U;
        if (now_ms - s_tx_k1_ms > UART_TX_SAMPLE_MAX_MS) return;
        memcpy(s_tx_frame, s_tx_k1, length);
    }
    else {
        length = pair41_offer((char *)s_tx_frame, sizeof s_tx_frame, now_ms);
#if TMR_TRACK183_ENABLED
        /* Monitoring never reserves a response slot or delays a queued control frame. */
        if (!length && link_synced && !s_rx_desync_pending &&
            s_rx_line_mode == UART_RX_COLLECT && !s_line_len && !ring_buffer_available(&s_rx_rb))
            length = track183_take_monitor();
#endif
        if (!length) return;
    }
#else
    else{
        return;
    }
#endif
    s_tx_started_ms = now_ms;
    s_tx_completed = 0U;
    s_tx_active = 1U;
#if TMR_TRACK183_ENABLED
    /* Sample before HAL so the bound includes startup and serialization.
     * Leave the existing UART watchdog timestamp unchanged. */
    if (dv_selected) now_ms = HAL_GetTick();
#endif
    bool started = HAL_UART_Transmit_IT(s_uart, s_tx_frame, length) == HAL_OK;
    if (!started) uart_tx_force_safe();
#if TMR_TRACK183_ENABLED
    if (dv_selected) dv_finish_feedback(started, now_ms);
#endif
}
~~~
