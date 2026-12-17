# SENSOR-LINK-75 · 전진 300 CPS에서만 출발을 7%에서 9%로 변경

**PC 검증을 마친 입력안이다.** 72회차 소스 기준으로 STM32 한 곳과 ESP32 다섯 곳을 수정한다. ESP32는 아래에 있는 줄부터 수정하면 안내된 줄 번호가 유지된다. 한 번에 한 블록을 교체하고 두 파일을 저장한다.

## 동작 순서

1. 사용자가 전진 300 CPS를 고르면 OFF·P·PI 모두 화면에 +90‰가 표시된다. 280·320 CPS와 후진은 기존 70‰를 유지한다. 300 CPS는 목표 속도이고 90‰는 출발 PWM이다.
2. 브라우저가 화면에 표시한 출발값을 보낸다. ESP32와 STM32가 방향·목표에 맞는 값을 각각 검사한다. 오래된 화면이 출발값을 생략하거나 두 보드가 다른 출발값을 기대하면 구동을 거부한다.
3. [기존 전환 조건](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1211)에 따라 좌우 모두 회전을 확인하고 엔코더 시각이 맞으면 제어를 넘긴다. [제어기](../../../../03_Firmware/stm32_uart_mvp/Core/Src/speed_controller.c#L86)는 직전 출력을 이어받고 새 100 ms 구간이 끝난 뒤 기존 OFF·P·PI 계산을 시작한다. 5초에 출발 시간도 포함된다.
4. 100‰ 상한, 미출발·회전 멈춤·키 해제·통신 중단 보호, 정지 확인 조건, 일반 조종과 기존 듀티 시험은 유지한다. 9%에서 속도가 순간적으로 목표를 넘을 수 있다. [74회차](../2026-12-17_sensor_link_74/README.md)의 `point_mismatch`는 별도 문제다.

## STM32 · speed_plan_ok

[uart_mvp_protocol.c 1169행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1169)을 교체한다. 부호가 있는 목표값을 확인한다. 후진은 −300이므로 기존 70‰가 적용된다.

```c
        p->target == DUTY_BOTH && p->mode == DUTY_DOWN && p->high == (speed.target == 300 ? 90U : 70U) &&
```

## ESP32 · pv_parse

[wifi_link_main.c 4426~4432행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L4426)을 교체한다. 웹에서 출발값을 필수로 읽고 정수 범위를 확인한 뒤 단일 단계로 설정한다. 바로 아래 ctl 처리와 dp_search_valid 호출을 유지한다.

```c
        uint32_t goal, start;
        if (pv_take(&p,",d=F")) dir=1;
        else if (pv_take(&p,",d=R")) dir=-1;
        else return false;
        if (!pv_number(&p,",cps=",&goal) || goal>320U) return false;
        if (!pv_number(&p,",start=",&start) || start>100U) return false;
        msg.plan=(dp_plan_t){.mode=DP_DOWN, .direction=dir,
                             .low=(uint16_t)start, .high=(uint16_t)start, .step=1,
                             .target=DP_BOTH, .speed_cps=dir*(int)goal};
```

## ESP32 · dp_search_valid

[wifi_link_main.c 3758행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3758)을 교체한다. 선택값이 목표에 맞고 최소·최대가 같은지 확인한다.

```c
            plan.low==(plan.speed_cps==300 ? 90U : 70U) && plan.high==plan.low && plan.step==1;
```

## ESP32 · SPEED5 전송

[wifi_link_main.c 714행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L714)을 교체한다. 화면에 사용한 듀티 크기를 요청에 넣는다. 방향은 d로 구분한다.

```c
    "      send('SPEED5',',k='+state.ticket+',d='+p.d+',cps='+Math.abs(p.goal)+',start='+p.lo+',ctl='+p.ctl);\n"
```

## ESP32 · plan

[wifi_link_main.c 340~341행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L340)을 교체한다. 출발값을 한 번만 결정해 화면 표시와 요청에 함께 사용한다.

```c
    "    const start=d==='F' && goal==='300' ? 90 : 70;\n"
    "    return {ctl,goal:sign*Number(goal),d,lo:start,hi:start,step:1,m:'DOWN',\n"
    "            target:0,down:true,restart:false,seek:false,key:d==='F'?'W':'S',value:sign*start};\n"
```

## ESP32 · 화면 상단

[wifi_link_main.c 290행](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L290)을 교체한다. 이전 화면과 구분하기 위해 회차 번호를 바꾼다.

```c
    "<header><span>TMR　/　SENSOR-LINK 75</span><span id=\"source\">모터 구동 · 공중 고정 전용</span></header>\n"
```

## 검증 범위

[검증 스크립트](../../../../03_Firmware/tests/speed_start_75/check75.py)는 PC 임시 폴더에 두 상태 기계와 가상 엔코더를 구성한다. 실제 펌웨어 파일은 변경하지 않는다. 브라우저도 외부 연결 없이 동작한다.

- [정상 출력·5초와 기존 듀티 1초](normal.csv) 218건
- [보고 시각 경계](timing.csv) 324건
- [중단·오류 처리](faults.csv) 100건
- [출발값 누락·위조 요청 거부](rejected.csv) 28건
- [구버전과 신버전 보드를 섞은 전진 300 요청 거부](mixed.csv) 6건
- [화면·요청·키 해제와 결과](browser.csv) 27건

총 703건이 예상과 일치했다. 정상 5초 시험은 첫 PWM, 47회 제어 보고, 2/2 완료, 최종 출력과 속도 0을 확인했다. 오류 시험은 의도한 거부 또는 중단을 확인했다. 모터의 기동력과 속도 추종 성능은 실물 검증 전이다.

입력 뒤 PC에서 실제 소스를 검사할 때는 검증 스크립트 폴더에서 다음 두 명령을 사용한다. 보드 빌드와 다운로드는 별도 단계다.

```bash
python3 -B check75.py --installed
python3 -B check75.py --installed --browser
```
