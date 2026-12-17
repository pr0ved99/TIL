# SENSOR-LINK-85 · 보정 직전에 들어온 한 바이트까지 읽기

> [86회차 실물 결과](../2026-12-17_sensor_link_86/README.md)에서 새 빌드 다운로드를 확인했다. P 320 CPS는 39회 뒤 수신 대기로 중단했다. 아래는 당시 PC 검사와 빌드 기록이다.

**STM32 저장본 PC 검사 2,039건 통과 · CubeIDE 빌드 성공 · 실물 확인 전**　[84회차](../2026-12-17_sensor_link_84/README.md)에서 P 320 CPS가 15번 보고한 다음 멈췄다. STM32가 41바이트를 읽은 순간 대기열에 1바이트가 더 있었다. 그 바이트의 내용은 실물 기록에 없다.

기존에는 대기열에 데이터가 남았다는 이유만으로 시험을 끝냈다. 이번에는 **새 PWM을 쓰기 전에 기존 수신 코드로 딱 한 번 더 읽는다.** 그 결과가 정상 유지 명령이면 이어 가고, 취소 문자나 오류면 출력을 0으로 내린다. 재확인 후에도 보정에 필요한 판단이 불가능하면 중단한다.

## 저장본 확인

사용자가 [2066행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2066)의 함수명 오타를 `process_rx85`로 고쳤다. 세 구간 모두 반영했다. 검증안과 다른 부분은 `return budget;` 앞 빈 줄 하나뿐이다. [PC 검사기](../../../../03_Firmware/tests/speed_guard_77/check85.py)는 비교할 때만 그 빈 줄을 허용하고 컴파일에는 저장본을 그대로 사용했다. [저장본 결과](installed/)의 CSV 15개가 검증안과 바이트 단위로 일치했다. [저장본 해시](installed/expected.json)와 [84회차 조건 재현 결과](installed/replay84_at85.csv)를 남겼다.

## 입력 당시 변경 위치

아래 번호는 변경 전 기준이며 입력을 마쳤다. 다시 적용하지 않는다.

STM32의 [Core/Src/uart_mvp_protocol.c](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) 한 파일만 바꾼다. 아래는 83회차 저장본 기준이다. **파일 아래에서 위로** 진행하면 줄 번호가 밀리지 않는다. 바뀌는 줄만 아래에 모았고 [수정 후 세 함수 구간 전체](blocks.md)도 같은 검증 코드로 만들었다. 두 가지 중 한 가지 방식만 사용한다. ESP32, 헤더, main.c, 제어 이득과 듀티 상한은 그대로 둔다.

### 1. 수신 처리와 출력 판단 순서

기존 수신 반복문을 별도 함수로 묶는다. 한 번에 64바이트까지만 읽고, 두 번째에는 첫 번째에서 남은 한도만 쓴다. 송신 처리는 기존처럼 함수 시작과 끝에 하고, 주기 보고 시점은 한 번만 확인한다.

**[2048~2055행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2048)**　마지막 수신 반복문의 닫는 중괄호 바로 다음 빈 줄부터 기존 `preview_poll();` 아래 `#endif`까지 교체한다. 다음 줄은 `if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){`다.

```c
    return budget;
}

void uart_mvp_process(void){
    uart_tx_poll();
#if TMR_DUTY_BENCH_ENABLED
    uint32_t budget = UART_RX_POLL_BYTE_BUDGET;
    for (unsigned pass = 0; pass < 2U; ++pass) {
        budget = process_rx85(budget);
        bool retry_rx = false;
        preview_poll(pass == 0U && budget ? &retry_rx : NULL);
        if (!retry_rx) break;
    }
#else
    (void)process_rx85(UART_RX_POLL_BYTE_BUDGET);
#endif
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    delayed_disarm_ack_poll();
#endif
```

**[1969~1973행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1969)**　기존 `void uart_mvp_process(void){`부터 첫 `uart_tx_poll();`까지 교체한다. 바로 다음 `for(; budget != 0U; budget--){`와 반복문 안은 그대로 둔다.

```c
static uint32_t process_rx85(uint32_t budget){
    uint8_t byte;
```

### 2. 다시 읽어야 할 때 계산을 보류

출력 계산은 복사본에서 진행한다. 다시 읽을 때는 그 계산을 버린다. 다음 판단에서 현재 시각과 정지 상태를 다시 읽으므로 같은 속도 표본을 두 번 적분하거나 보고하지 않는다.

**[1523행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1523)**　`if (speed.enabled)` 안에서 `apply68`을 호출하는 한 줄을 교체한다.

```c
        if (!apply68(next, proposed, now, retry_rx)) return;
```

**[1502행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1502)**　`preview_poll` 함수의 선언 한 줄을 교체한다. 다음 줄의 여는 중괄호는 남긴다.

```c
static void preview_poll(bool *retry_rx)
```

### 3. 재확인을 요청할 수 있는 조건

기존 중단 사유가 우선이다. 기한을 넘겼거나 첫 보정, OFF, 연속 보류 등으로 이미 중단해야 할 때는 다시 읽지 않는다. 기존 유지 명령 검사까지 도달한 상태에서 대기열에 데이터가 있을 때만 기회를 한 번 쓴다.

**[1364~1370행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1364)**　`uint32_t age = now - proposed.loop.window_ms;` 아래의 `unsigned queued`부터 `if (why) return rx_abort83(...);`까지 교체한다. 아래의 기존 PWM 유지 코드는 그대로 둔다.

```c
            const char *block = !update ? "no_update" :
                                !reports69 ? "first" :
                                mode70 == MODE70_OFF ? "off" :
                                speed.held ? "repeat" :
                                age > 5U ? "old_sample" : NULL;
            if (!check_keep85(now, age, block, retry_rx)) return false;
```

**[1346~1348행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1346)**　`speed.waiting_keep` 안의 `unsigned queued`부터 `if (why) return rx_abort83(...);`까지 교체한다.

```c
                const char *block = age > 5U ? "timeout" : NULL;
                if (!check_keep85(now, age, block, retry_rx)) return false;
```

**[1333행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1333)**　기존 `static bool apply68(...)` 한 줄을 아래 코드로 교체한다. 기존 함수의 여는 중괄호는 그대로 둔다.

```c
/* Only an unread byte may request one more pass. Never renew a lease here. */
static bool check_keep85(uint32_t now, uint32_t age, const char *block, bool *retry_rx)
{
    unsigned queued = ring_buffer_available(&s_rx_rb);
    if (block) return rx_abort83(now, block, queued, age);
    if (queued && retry_rx) {
        *retry_rx = true;
        return false;
    }
    const char *why = keep_block83(queued);
    if (why) return rx_abort83(now, why, queued, age);
    return true;
}

static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now, bool *retry_rx)
```

## 다시 읽어도 계속할 수 있는 경우

- 시험 중 100 ms마다 좌우 속도를 보고 다음 PWM을 계산한다. 이때 읽지 못한 바이트가 생겼다면 이번 계산을 버리고 수신 처리로 한 번 돌아간다. `retry_rx`는 이 요청만 전달한다. 두 번째 판단에는 `NULL`을 넘겨 세 번째 시도를 막는다.
- 정상 `DUTY_KEEP` 한 줄이 완성되면 기존 검사로 순번과 시험 번호를 확인한다. 아직 일부만 왔다면 현재 시험에서 예상한 명령의 앞부분과 2바이트 이상 일치해야 한다. 이때는 이전 PWM과 PI 누적값을 한 표본 유지한다. 실제 명령을 끝까지 검증할 때까지 구동 허가 시각은 갱신하지 않는다.
- 기존 5 ms는 한 표본 보류 후 명령이 완성될 기한이다. 수신을 다시 읽는다고 5 ms가 새로 생기지 않는다. 대기 명령을 따로 넣지 않는다. 취소 문자·비상정지·통신 오류는 기존 정지 경로로 간다. 0 출력은 재확인보다 우선한다.

## 확인한 결과

|PC에 넣은 조건|결과|
|---|---|
|84회차처럼 41바이트 처리 직후 정상 유지 명령의 42번째 바이트 도착|기존 P는 15회에서 중단했다. 수정안은 P·PI 각각 47회, 2/2, 마지막 양쪽 PWM과 속도 0이었다. 처음부터 42바이트를 처리한 경우와 PWM을 쓴 시각과 값이 같았다.|
|같은 시점에 취소 문자, 비상정지, 수신 오류, 명령 기한 만료를 각각 적용|모의 시각 3,198 ms에 모두 PWM 0. ESP32 모형의 중단 사유는 `bad_tel`이었고 비상정지는 `UNCONFIRMED`로 남았다.|
|첫 재확인 후에도 또 한 바이트가 대기하거나 한꺼번에 데이터가 몰림|두 경우 모두 `queued`로 중단했다. 몰림 시험에서 총 64바이트 처리 후 28바이트가 남았다.|
|미완성 명령의 나머지가 5 ms에 도착하거나 6 ms까지 미도착|5 ms에 완성되면 진행했다. 6 ms에는 `timeout`으로 중단했다.|
|48바이트짜리 모의 명령의 1~47번째 바이트를 차례로 늦게 넣음|P·PI 총 94건. 재확인 후 1바이트뿐인 두 건은 `short`로 중단했다. 2~47바이트를 확인하고 나머지가 제때 도착한 92건은 끝까지 진행했다.|

[84회차 대조 26건](replay84_at85.csv) · [도착 위치 94건](cuts85.csv) · [82회차 시각 대조 20건](replay82_at85.csv) · [키 해제](release.csv) · [오류와 정지](faults81.csv) · [검사 코드](../../../../03_Firmware/tests/speed_guard_77/check85.py) · [검증한 파일 해시](expected.json)

기존 검사 1,899건은 12개 결과표가 이전 저장본과 일치했다. 새로 확인한 140건을 합쳐 2,039건이 예상한 결과와 일치해야 통과다. 의도한 중단도 포함한다. 모의 P에서 15번째와 16번째 출력은 모두 좌 71‰·우 68‰였다. PI에서는 좌 70‰·우 72‰와 적분값이 유지됐다.

84회차에서 중단까지의 엔코더 19개 구간만 실측값이다. 그 뒤에는 가상 속도 좌 320·우 270 CPS를 넣었다. 82회차의 두 중단 시점도 수신 순서를 가정한 비교다. 실제 바이트 내용, 보드 처리 시간, PI 성능과 실물 해결은 확인 전이다.

## 저장본 검사와 다음 순서

프로젝트 루트에서 저장본을 검사한 명령이다.

```sh
python3 -B 03_Firmware/tests/speed_guard_77/check85.py --installed
```

20시 06분 13초 [CubeIDE 빌드 기록](installed/cube-build.log)에서 수정한 소스 재컴파일과 오류 0건·경고 0건을 확인했다. [실행 파일 호출 관계](installed/calls.txt)에 `process_rx85`와 `check_keep85`가 모두 있다. [소스와 빌드 파일 해시](installed/checked-build.sha256)를 남겼다. 이후 다운로드와 공중 전진 P 320 CPS 한 번에서 47회·2/2, 양쪽 실제 정지, PWM·CPS 0, USB 기록과 화면 일치 여부를 확인한다. PC 검사만으로 실제 보드의 중단 문제가 해결됐는지는 확정할 수 없다.
