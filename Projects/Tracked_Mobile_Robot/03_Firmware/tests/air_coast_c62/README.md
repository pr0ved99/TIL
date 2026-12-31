# C-62 · 공중 전진 시험의 정지 판정과 엔코더 기록

**STM32 직접 입력용 코드** · 기준 커밋 `f591db29` · C-55 이후 동일한 두 소스 파일을 사용한다. 이 문서는 보드 설치나 구동 지시를 포함하지 않는다.

[C-61 오른쪽 시험](../../../assets/logs/pcb_design/2026-12-22_first_board/air_right_c61/README.md)에서 PWM 5초가 끝나고 53ms 뒤 STM32가 `reverse`를 기록했다. 2,219에서 2,218로 감소한 표본은 그보다 늦다. 최초 변화량과 실제 되돌림 원인은 미확인이다. 1카운트와 100ms는 첫 1회 감소를 PC에서 평가하기 위한 후보값이다. 100ms는 기존 속도 계산 한 주기에서 따왔다. 실제 차체의 허용 오차로 검증되지 않았다.

누계와 속도는 갱신 주기가 다르다. [STM32 속도 계산](../../stm32_uart_mvp/Core/Src/encoder_speed.c#L117-L160)은 변화량 × 1,000을 실제 시간 간격으로 나누고 정수로 자른다. 예를 들어 100ms 동안 5카운트 전진하고 1카운트 줄었다면 속도는 +40 CPS다. 같은 시간 동안 1카운트만 줄었다면 −10 CPS다. [ESP32도 음수 속도를 별도로 차단한다](../../esp32_wifi_link/main/bench/link44.inc#L14-L27). 두 보드 모두 음수 속도는 즉시 중단하도록 유지한다.

## 12/26 소스와 빌드 확인

[사용자 Debug 빌드 기록](../../../assets/logs/pcb_design/2026-12-22_first_board/air_coast_c62/build.json) · 소스 `9c3dd50b`와 교체 블록 여섯 곳이 일치한다. 23시 24분 44초 CubeIDE 증분 빌드는 오류·경고가 모두 0건이었다. `main.c`와 `uart_mvp_protocol.c`에 `TMR_AIR48_ENABLED=1`이 적용됐다. ARM ELF에서 352바이트 버퍼와 새 종료 형식, 출력 정지 호출을 확인했다. 로컬 Debug 옵션이며 새 환경에서 기본으로 활성화되지는 않는다. ESP32는 기존 C-48을 유지한다.

[다운로드 후 USB 기록](../../../assets/logs/pcb_design/2026-12-22_first_board/air_coast_c62/README.md) · 사용자가 STM32 다운로드를 완료했다. 두 보드를 함께 다시 켠 뒤 ESP32 응답 419건 모두 `MATCH`·`ESTOP_ACTIVE`·양쪽 저전압·좌우 PWM과 속도 0이었다. 시험 종료 행은 아직 없어 실물 정지 판정은 미검증이다.

## 적용 순서

[air48.inc](https://github.com/pr0ved99/TIL/blob/9c3dd50bafd0cd0089fede085d50c92e68711663/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc) 다섯 곳을 **아래 번호 순서대로 원본의 아래쪽부터** 교체하고 [main.c](../../stm32_uart_mvp/Core/Src/main.c) 한 곳을 바꾼다. 각 항목의 교체 범위는 입력 전 행 번호다. 제목 아래 링크의 행 번호는 교체 완료 후 위치다. 여섯 곳을 모두 저장한 뒤 함께 검사한다. ESP32, PWM, 속도 계산식과 엔코더 입력 필터는 그대로 둔다.

## 판정 순서와 한계

| 구간 | 판정 |
|---|---|
| PWM 인가 중 | 선택한 쪽 카운트가 1이라도 줄거나 속도가 음수면 즉시 중단한다. |
| PWM 종료 경계 | 이전 표본이 출력 종료 시각이거나 그 이전이면 감소를 허용하지 않는다. |
| PWM 종료 후 첫 100ms | 양쪽 출력이 0이고 두 표본이 모두 종료 뒤이며 선택한 쪽의 속도가 음수가 아닐 때만 딱 한 번 −1을 기록하고 정지 대기를 다시 센다. |
| 두 번째 감소, 2카운트 이상 감소, 100ms 초과 뒤 감소 | 즉시 중단한다. |
| 음수 속도 | 같은 −1이 뒤늦게 속도에 반영되더라도 중단한다. 출력을 다시 켜지 않는다. |
| 정지 확인 | 200ms 정지 뒤 REST를 제안하고 상대의 확인과 400ms 정지가 있어야 DONE이다. REST 제안 뒤의 변화와 반대쪽 움직임은 계속 중단한다. |

승인·출력·통신·센서 검사, 1,600ms 관성 제한과 정지 회신 확인은 유지한다. 100ms는 정지 확인을 생략하거나 PWM을 연장하는 시간이 아니다. 한 카운트가 실제로 뒤로 움직인 결과여도 조건이 맞으면 정지 대기를 계속하므로 적용 범위는 공중 단측 시험에 한정한다.

## 1. link44_request

[air48.inc · link44_request](https://github.com/pr0ved99/TIL/blob/9c3dd50bafd0cd0089fede085d50c92e68711663/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L302-L309)

**역할**　새 시험의 선택 번호를 묶고, 선택한 쪽의 엔코더 기준을 저장한 뒤 준비와 정지 회신 순서를 관리한다.

**연결**　첫 SEL 요청에서만 아래 초기화가 실행된다. 이후 air48_guard가 같은 시험의 감소 횟수를 추적한다.

**변경**　새 시험에서만 감소 기록을 비운다. 전진이 다시 관측되거나 KEEP이 와도 사용 횟수는 복원되지 않는다.

**교체 범위**　`f591db29` 기준 271~275행. 바로 위 dry44.right 대입과 바로 아래 else if (index == 1U)부터는 유지한다.

```c
        air48.prev = air48.plan.side == 1U ? dry44.left : dry44.right;
        air48.last_sample = s_encoder_sample.sample_ms;
        air48.back_ms = 0U;
        air48.back_prev = 0;
        air48.back_cps = 0;
        air48.phase = A48_SEL;
        air48.poll = now;
        dry44.active = true;
```

## 2. air48_guard

[air48.inc · air48_guard](https://github.com/pr0ved99/TIL/blob/9c3dd50bafd0cd0089fede085d50c92e68711663/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L171-L190)

**역할**　명령 처리와 송신 직전에 입력·통신·센서·출력과 엔코더를 검사한다. 중단 사유가 있으면 호출자가 air48_trip을 실행한다.

**연결**　선택한 쪽의 직전 누계와 현재 누계, 속도, PWM 종료 시각을 사용한다. 감소가 허용되더라도 아래의 기존 정지 대기 시간 계산까지 계속 실행한다.

**변경**　두 표본 모두 출력 종료 뒤이고 아직 REST를 제안하지 않은 첫 100ms 안에 1카운트 감소가 한 번만 생기면 기록하고 관찰을 계속한다. 음수 속도와 두 번째 감소는 중단한다. 부호 있는 64비트의 경계에서도 차 계산이 넘치지 않게 했다.

**교체 범위**　`f591db29` 기준 153~159행. 위의 idle_moved 검사와 아래의 distance 검사부터 함수 끝까지 유지한다.

```c
    int64_t count = left ? e.left_count : e.right_count;
    int32_t cps = left ? s_left_cps : s_right_cps;
    bool changed = count != air48.prev;
    if (e.sample_ms == air48.last_sample && (changed || cps != air48.cps)) return "sample";
    if (air48.phase < A48_RUN && (changed || cps)) return "not_still";
    if (cps < 0) return "reverse";
    if (cps >= MOTOR_BENCH_MAX_CPS) return "speed";
    if (count < air48.prev) {
        /* Both samples must follow PWM off. Never grant a second step. */
        const uint32_t age = now - air48.off;
        const uint32_t before_ms = air48.last_sample - air48.off;
        const uint32_t after_ms = e.sample_ms - air48.off;
        if (air48.phase != A48_COAST || air48.offered || air48.back_ms ||
            age > 100U || !before_ms || before_ms >= after_ms || after_ms > age ||
            (uint64_t)air48.prev - (uint64_t)count != 1U) return "reverse";
        air48.back_ms = after_ms;
        air48.back_prev = air48.prev;
        air48.back_cps = cps;
        /* Fall through: movement must restart the existing quiet period. */
    }
```

## 3. air48_log

[air48.inc · air48_log](https://github.com/pr0ved99/TIL/blob/9c3dd50bafd0cd0089fede085d50c92e68711663/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L60-L80)

**역할**　보류된 시험 종료 기록 한 건을 ST-LINK USB로 전송할 문자열로 만든다.

**연결**　main.c의 link_diagnostics_process가 호출하고 PC의 monitor_c46.py가 AIR48 한 줄을 읽는다.

**변경**　기존 ADC 항목 뒤에 종료 표본과 관성 구간의 첫 감소 기록을 붙인다. 64비트 카운트는 기존 i64_to_decimal을 재사용한다. 서식 변환은 모터 출력이 이미 차단된 뒤에 수행한다.

**교체 범위**　`f591db29` 기준 50~62행. air48_log 함수 전체를 바꾼다. 아래 air48_preempt는 유지한다.

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
    char prev[21], count[21], back_prev[21];
    i64_to_decimal(air48.end_prev, prev);
    i64_to_decimal(air48.end_count, count);
    i64_to_decimal(air48.back_prev, back_prev);
    return snprintf(dst, size,
        "AIR48,base=%lu,tag=%s,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "pub=%lu,dma=%lu,ndtr=%lu,sync=%lu,"
        "valid=%u,sample=%lu,prev=%s,count=%s,cps=%ld,back=%lu,bprev=%s,bcps=%ld\r\n",
        (unsigned long)dry44.id.base, dry44.id.tag, air48.end_phase,
        (unsigned long)air48.on, (unsigned long)air48.off,
        (unsigned long)air48.end_ms, air48.reason,
        (unsigned long)air48.end_adc.published, (unsigned long)air48.end_adc.completed,
        (unsigned long)air48.end_adc.remaining, (unsigned long)air48.syncs,
        (unsigned)air48.end_valid, (unsigned long)air48.end_sample,
        prev, count, (long)air48.end_cps, (unsigned long)air48.back_ms,
        back_prev, (long)air48.back_cps);
}
```

## 4. air48_trip

[air48.inc · air48_trip](https://github.com/pr0ved99/TIL/blob/9c3dd50bafd0cd0089fede085d50c92e68711663/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L32-L58)

**역할**　시험 종료 시 양쪽 출력을 끄고 최초 사유를 저장한 뒤 시험과 승인 상태를 해제한다.

**연결**　air48_guard의 거부, 비상정지, 센서 오류와 정상 종료가 이 함수를 거친다. 이후 air48_log가 고정된 값을 읽는다.

**변경**　기존 출력 차단 뒤에 선택 채널의 직전 채택 카운트, 최신 표본의 누계·시각·유효 비트와 속도를 복사한다. 다음 표본으로 바뀌기 전에 저장한다.

**교체 범위**　`f591db29` 기준 28~48행. air48_trip 함수 전체를 바꾼다. 바로 위 air48_encoder_time은 유지한다.

```c
void air48_trip(const char *reason)
{
    if (!dry44.active) return;
    motor_output_stop_all();
    air48.end_ms = HAL_GetTick();
    air48.end_phase = air48.phase;
    air48.end_adc = air48_adc_snapshot();
    const bool left = air48.plan.side == 1U;
    air48.end_valid = s_encoder_sample.valid;
    air48.end_sample = s_encoder_sample.sample_ms;
    air48.end_prev = air48.prev;
    air48.end_count = left ? s_encoder_sample.left_count : s_encoder_sample.right_count;
    air48.end_cps = left ? s_left_cps : s_right_cps;
    if (air48.phase == A48_RUN) air48.off = air48.end_ms;
    air48.reason = reason;
    air48.log_pending = true;
    dry44.active = false;
    dry44.pending = 0;
    s_encoder_arm_valid = s_encoder_sample.arm_valid = false;
    s_encoder_arm_seq = s_encoder_sample.arm_seq = 0;
    s_has_accepted_cmd = false;
    if (!estop_enforce_latch()) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
    pair41_clear();
}
```

## 5. air48 상태 구조체

[air48.inc · air48 상태 구조체](https://github.com/pr0ved99/TIL/blob/9c3dd50bafd0cd0089fede085d50c92e68711663/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L5-L23)

**역할**　단일 공중 시험의 단계와 시간, 엔코더, ADC 상태를 메인 루프에 보관한다.

**연결**　link44_request와 air48_guard가 감소 이력을 관리하고 air48_trip이 종료 표본을 저장한다.

**변경**　첫 감소 시각과 종료 시각을 분리한다. back_ms가 0이면 허용된 감소가 없다.

**교체 범위**　`f591db29` 기준 5~19행. static struct 시작부터 } air48;까지 바꾼다. 위의 enum과 아래 air48_encoder_time은 유지한다.

```c
static struct {
    unsigned phase, good;
    motor_bench_t plan;
    uint32_t poll, since, on, off, still, usb, window, sample, left_ms, right_ms;
    int64_t prev, baseline;
    int32_t cps;
    uint32_t last_sample;
    bool window_seen, offered, confirmed, log_pending, idle_fault;
    const char *reason;
    uint32_t end_ms;
    unsigned end_phase;
    air48_adc_t end_adc;
    uint32_t syncs, wait_seq;
    bool waiting_irq;
    uint32_t back_ms, end_sample;
    int64_t back_prev, end_prev, end_count;
    int32_t back_cps, end_cps;
    bool end_valid;
} air48;
```

## 6. link_diagnostics_process

[main.c · link_diagnostics_process](../../stm32_uart_mvp/Core/Src/main.c#L1068-L1075)

**역할**　USB 송신 가능 여부를 확인하고 시험 종료·센서·진단 기록을 순서대로 전송한다.

**연결**　air48_log에 넘긴 버퍼는 비동기 전송이 끝날 때까지 유효해야 하므로 static을 유지한다.

**변경**　공중 시험 구성만 256바이트에서 352바이트로 늘린다. 필드의 최대 자릿수를 합하면 줄 끝을 포함해 336바이트이며 마지막 널 문자까지 들어간다.

**교체 범위**　`f591db29` 기준 1068~1071행. main.c에서 함수 선언부터 last_enc_ms, seq 선언까지 바꾼다. 아래 uint32_t now부터는 유지한다.

```c
static void link_diagnostics_process(void)
{
#if TMR_AIR48_ENABLED
  static char line[352];
#else
  static char line[256];
#endif
  static uint32_t last_enc_ms, seq;
```

## PC에서 비교한 사례

2026-12-26에 임시 복사본으로 C-62 시나리오 18건과 공중 시험·PC 판독기 회귀 검사를 합쳐 179건이 통과했다. 사용자가 여섯 블록을 모두 입력한 뒤 실제 저장 파일로 같은 검사 179건이 다시 통과했다.

[모의 실험](cases.py)은 같은 STM32·ESP32 처리 코드를 두 개의 PC 프로세스에서 실행한다. 입력 핀과 엔코더 변화, PWM 레지스터는 모의 값이다. [C-61 당시 판정](../air_drive_c48/test_c61.py)은 수정 전 두 파일을 불러와 그대로 확인한다.

| PWM 종료 기준으로 주입한 표본 | 기대 결과 |
|---|---|
| +23ms와 +33ms에 각각 +1, +53ms에 −1 | 양쪽 각각 정지 대기 후 REST, DONE, 정지 확인. 최초 감소 시각은 53ms |
| +53ms에 −1만 발생한 뒤 속도 창이 −10 CPS로 갱신 | 감소를 일단 기록하고 +110ms에 음수 속도로 중단. 이때 직전·현재 누계는 같다. |
| +23ms에 +1, +100ms에 −1 | 감소 한 번 기록 후 정지 확인 |
| +101ms에 −1 또는 첫 표본 쌍이 PWM 종료 시각에 걸침 | 허용 기록 없이 중단 |
| 두 번 감소, 한 번에 2 감소, 반대쪽 이동, 비상정지, REST 뒤 추가 변화 | 중단과 PWM 0 확인 |

C-61에서 관측한 +2,219 → +2,218은 중단 뒤의 변화다. 모의 사례를 실제 중단 순간의 궤적으로 해석하지 않는다. 특히 여러 번 카운트가 감소했다면 이 후보에서도 중단한다.

## 저장 후 확인

프로젝트 루트에서 `python3 -B 03_Firmware/tests/air_coast_c62/check.py --installed`로 두 파일을 대조한다. 기본 실행은 임시 폴더에서 안내서의 코드를 재구성해 PC에서 검사한다. [PC 모니터 설명](../../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)에 USB 기록 형식을 정리했다.

기대 결과는 구동 도중의 −1, 정지 후 반복 감소, 음수 속도, 반대쪽 움직임, 정지 확인 후 움직임이 각각 중단되는 것이다. 감속 도중 −1 이후 속도가 음수로 바뀌지 않고 멈추면 5초 PWM을 그대로 종료하고 REST와 DONE 및 별도의 정지 확인까지 끝내야 한다. PC 검사로 MCU 실행 시간과 실제 엔코더 파형은 확인할 수 없다.
