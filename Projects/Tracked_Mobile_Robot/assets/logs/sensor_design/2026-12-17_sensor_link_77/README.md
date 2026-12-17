# SENSOR-LINK-77 · 320 CPS 출발과 중단 사유 표시

**사용자가 입력하기 전의 PC 검증안** · STM32 두 파일과 ESP32 한 파일을 수정한다. 아래 순서대로 파일별로 큰 행 번호부터 교체하면 원래 행 번호를 그대로 쓸 수 있다. 기준은 76회차에서 빌드한 SENSOR-LINK 75 소스다. 파일 전체를 바꿀 필요가 없다.

전진 300·320 CPS를 모두 9%로 출발시켜 목표 속도를 비교한다. 전진 280 CPS와 후진은 7%를 유지한다. 보정에 들어가면 기존 OFF·P·PI 계산을 사용한다. 320 CPS는 기존 설정 중 가장 높은 값이다. 주행 적정 속도는 아직 평가하지 않았다.

[지난 P 시험](../2026-12-17_sensor_link_76/README.md)에서는 보고 4회 뒤 중단 사유가 `model_guard`로 기록됐고 실제 정지도 확인됐다. 이때 화면이 정지 확인에 실패했다고 표시했다. 이제 수신 데이터를 처리하는 도중 출력을 바꿔야 하는 경우를 다음처럼 구분한다.

| 번호 | 화면에서 구분하는 시점 | 기록 |
|---|---|---|
| 13 | 처음 출력을 넣기 직전 | `rx_start` |
| 14 | 속도 제어로 넘어가는 순간 | `rx_attach` |
| 15 | 속도 제어가 출력을 바꾸려는 순간 | `rx_update` |

세 번호 모두 STM32에 처리하지 않은 입력이 남아 있을 때만 사용한다. 아직 읽지 않은 바이트가 있거나 한 줄이 완성되기 전일 수 있다. 어떤 명령인지 확정할 수 없으므로 기다렸다가 구동하지 않는다. 다른 구동 허가 문제는 `model_guard`로 유지한다. 중단 사유와 정지 확인은 각각 표시한다.

## 입력할 코드

### 1. duty_trial.h

`03_Firmware/stm32_uart_mvp/Core/Inc/duty_trial.h`

**[40행](../../../../03_Firmware/stm32_uart_mvp/Core/Inc/duty_trial.h#L40) · 중단 사유 번호**

기존 코드

```c
    DUTY_NO_START, DUTY_STOPPED, DUTY_UNCONFIRMED, DUTY_IDLE_MOVED
```

교체 코드

```c
    DUTY_NO_START, DUTY_STOPPED, DUTY_UNCONFIRMED, DUTY_IDLE_MOVED,
    DUTY_RX_START = 13, DUTY_RX_ATTACH = 14, DUTY_RX_UPDATE = 15
```

### 2. uart_mvp_protocol.c

`03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c`

**[1283행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1283) · apply68 · 중단 시점 구분**

기존 코드

```c
            bench_fault(DUTY_PERMISSION, 0U, now);
```

교체 코드

```c
            duty_reason_t reason = DUTY_RX_START;
            if (proposed.tracking != speed.tracking) reason = DUTY_RX_ATTACH;
            else if (speed.tracking) reason = DUTY_RX_UPDATE;
            bench_fault(reason, 0U, now);
```

**[1169행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1169) · speed_plan_ok · 전진 300과 320의 출발값**

기존 코드

```c
        p->target == DUTY_BOTH && p->mode == DUTY_DOWN && p->high == (speed.target == 300 ? 90U : 70U) &&
```

교체 코드

```c
        p->target == DUTY_BOTH && p->mode == DUTY_DOWN &&
        p->high == ((speed.target == 300 || speed.target == 320) ? 90U : 70U) &&
```

### 3. wifi_link_main.c

`03_Firmware/esp32_wifi_link/main/wifi_link_main.c`

**[3859행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3859) · accept_abort · 검증한 중단 사유 전달**

기존 코드

```c
    dp.sides=sides;
```

교체 코드

```c
    dp.sides=sides;
    if (code==DUTY_RX_START)  { dp_cancel("rx_start");  return; }
    if (code==DUTY_RX_ATTACH) { dp_cancel("rx_attach"); return; }
    if (code==DUTY_RX_UPDATE) { dp_cancel("rx_update"); return; }
```

**[3843행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3843) · accept_abort · 속도 시험의 단계와 대상 확인**

기존 코드

```c
        !(((code==DUTY_PERMISSION || code==DUTY_NOT_STILL || code==DUTY_OUTPUT) && sides==0) ||
```

교체 코드

```c
        !(((code==DUTY_PERMISSION || code==DUTY_NOT_STILL || code==DUTY_OUTPUT) && sides==0) ||
          (dp.plan.speed_cps && sides==0 &&
           ((code==DUTY_RX_START && dp.points==0U && !dp.corrections) ||
            (code==DUTY_RX_ATTACH && dp.points==1U && !dp.corrections) ||
            (code==DUTY_RX_UPDATE && dp.points==1U))) ||
```

**[3828행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3828) · STM32와 같은 사유 번호**

기존 코드

```c
       DUTY_NO_START=9, DUTY_STOPPED=10, DUTY_UNCONFIRMED=11, DUTY_IDLE_MOVED=12 };
```

교체 코드

```c
       DUTY_NO_START=9, DUTY_STOPPED=10, DUTY_UNCONFIRMED=11, DUTY_IDLE_MOVED=12,
       DUTY_RX_START=13, DUTY_RX_ATTACH=14, DUTY_RX_UPDATE=15 };
```

**[3759행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3759) · dp_search_valid · 잘못된 출발값 거부**

기존 코드

```c
            plan.low==(plan.speed_cps==300 ? 90U : 70U) && plan.high==plan.low && plan.step==1;
```

교체 코드

```c
            plan.low==((plan.speed_cps==300 || plan.speed_cps==320) ? 90U : 70U) &&
            plan.high==plan.low && plan.step==1;
```

**[590행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L590) · 정지 미확인일 때도 중단 사유는 별도 표시**

기존 코드

```c
    "      const why=['stopped','no_start','reverse','motion_unknown','idle_moved'].includes(x.reason)\n"
```

교체 코드

```c
    "      const why=['stopped','no_start','reverse','motion_unknown','idle_moved',\n"
    "                 'model_guard','rx_start','rx_attach','rx_update'].includes(x.reason)\n"
```

**[390행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L390) · abortHint · 정지 판정과 중단 사유 구분**

기존 코드

```c
    "  if(x.reason==='model_guard')return '정지 확인 실패 · 시험 중단';\n"
```

교체 코드

```c
    "  if(x.reason==='model_guard')return '구동 허가 조건 불충족';\n"
    "  if(x.reason==='rx_start')return '출발 직전에 처리 중인 수신 데이터가 있어 중단';\n"
    "  if(x.reason==='rx_attach')return '속도 제어로 전환할 때 처리 중인 수신 데이터가 있어 중단';\n"
    "  if(x.reason==='rx_update')return '출력을 바꾸기 직전에 처리 중인 수신 데이터가 있어 중단';\n"
```

**[340행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L340) · plan · 전진 300과 320의 출발 표시와 요청**

기존 코드

```c
    "    const start=d==='F' && goal==='300' ? 90 : 70;\n"
```

교체 코드

```c
    "    const start=d==='F' && (goal==='300' || goal==='320') ? 90 : 70;\n"
```

**[290행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L290) · 화면 회차 표시**

기존 코드

```c
    "<header><span>TMR　/　SENSOR-LINK 75</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
```

교체 코드

```c
    "<header><span>TMR　/　SENSOR-LINK 77</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
```

## 저장 후 확인

1. 세 파일을 저장한다. PC 검증기는 화면·ESP32·STM32의 출발값 세 곳이 동일한 규칙을 따르는지 검사한다. 320 CPS 전진은 +90‰, 후진은 −70‰다. 75회차 화면의 전진 320 CPS +70‰ 요청은 새 ESP32가 거부해야 한다.
2. 정지 명령·구동 허가·비상정지·수신 대기 조건과 100‰ 상한을 유지한다. 첫 출력이 0이어야 하는 오류에서는 구동 금지, 구동 중 오류에서는 출력 해제와 정지 확인을 각각 검사한다. 정지 근거가 부족하면 계속 재시도를 잠근다.
3. [검증 스크립트](../../../../03_Firmware/tests/speed_guard_77/check77.py)가 있는 폴더에서 입력 후 `python3 -B check77.py --installed`로 저장된 소스를 대조할 수 있다. 실물 빌드와 플래시는 별도 단계다. 이번에는 두 보드의 실제 소스를 수정하지 않았다.

## PC 검증 결과

727건 모두 예상과 일치했다.

[정상 경로](normal.csv) · [시각 경계](timing.csv) · [오류 처리](faults.csv) · [잘못된 요청](rejected.csv) · [브라우저](browser.csv) · [수신 중단과 오류 응답](pending.csv) · [중단 화면](messages.csv) · [두 버전 혼용](mixed.csv)

PC에서 가상 엔코더와 메모리상의 UART를 사용했다. 300과 320 CPS에서 각각 5번째 보정 직전에 유지 명령 중 11바이트만 도착하게 하자 4회 보고 후 `rx_update`로 중단했다. 정상 전달에서는 47회 완료했다. 76회차의 실제 UART 상태는 알 수 없고, 이 진단으로 중단 발생 자체를 없애지는 않는다.
