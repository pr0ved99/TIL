# TRK183 · ESP32 화면과 저장 JSON에 STM32 종료 사유 표시

**[설치 확인](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/stop_result_idle/README.md) · ESP32 두 파일, 네 블록**　기준 커밋은 `239ff223`이다. 아래 순서대로 바꾸면 원래 행 번호를 그대로 쓸 수 있다. `ui/track183.inc`는 아래쪽부터 위로 작업한다. **기존 코드는 대조용**이다. 교체 코드의 따옴표와 `\n`도 그대로 입력한다.

## 두 시험이 똑같이 보인 이유

[카펫 우회전 두 회차](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pivot_video/README.md)에서 ESP32가 정지 처리에 들어가기 전에 [다음 기동 대조 요청 `S41`](../../esp32_wifi_link/main/wifi_link_main.c#L2519-L2529)을 받아 `new_offer`를 기록했다. 기존 화면은 이 값을 종료 사유로 표시했다. STM32가 실제로 출력을 끈 이유와 시각은 같은 회차의 `R183` 행에 따로 들어 있다.

| 회차 | ESP32 기록 | STM32 기록 | 교체 후 결과 칸 |
|---|---|---|---|
| IMG_0457 | `new_offer` | `apply_late` | STM32 출력 갱신 지연 · 370 ms · 정지 확인 |
| IMG_0458 | `new_offer` | `time` | STM32 설정 시간 도달 · 2000 ms · 정지 확인 |

370 ms는 첫 PWM 출력부터 차단까지 걸린 시간이다. [STM32의 `trk_update()`](https://github.com/pr0ved99/TIL/blob/9125390e6a3560925a83f55437547ee722a105b4/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L85-L92)는 보정값이 적용 대기 상태로 20 ms 이상 남으면 `apply_late`를 반환한다. 이번 변경은 **표시와 저장**에 한정한다. 20 ms 기한, PI 계산, PWM 차단 및 정지 판정은 그대로 둔다. 첫 시험에서 갱신이 지연된 근본 원인은 아직 확인되지 않았다.

ESP32가 기존 무선 기록에서 이번 시험의 종료 행을 찾아 화면으로 보낸다. 브라우저는 기동 번호와 시험 번호를 대조하고 원문을 검사한다. 정지 여부는 기존 DISARM 회신과 두 표본으로 별도 판정한다. 정지 확인만으로 모터 전원 차단 여부까지 알 수는 없다.

## 1. `pv_snapshot()`에서 종료 행 전달

[bench/bench_web.inc · 기존 390~391행](../../esp32_wifi_link/main/bench/bench_web.inc#L390-L391)

<details>
<summary>기존 코드</summary>

```c
    return len>0 && (size_t)len<size ? len : -1;
}
```

</details>

- **역할** 브라우저 세션별로 전송할 시험 상태 `pv_state` 한 건을 만든다.
- **연결** `ws_broadcast()`가 `wifi_control_snapshot()`을 통해 호출한다. `history183_diag()`가 CRC를 검사해 저장한 행 중 `proof.stm`과 `d.base`가 일치하는 `R183` 한 건을 시험을 시작한 탭에만 보낸다.
- **변경** 기존에는 `proof47`까지 쓰고 반환했다. 이제 종료 상태에서만 160칸의 이력을 최신 순으로 검색한다. 별도 HTTP 조회가 필요 없다. 번호 뒤 쉼표까지 비교해 비슷한 번호를 배제한다. JSON에 안전한 문자와 남은 공간을 확인한 뒤 마지막 `}`를 바꿔 `r183`을 붙인다. 기존 736바이트 버퍼에 공간이 모자라거나 행이 없으면 기존 정지 증거를 그대로 반환한다. 잠금 안에서는 이력 조회와 복사만 하며 통신을 기다리지 않는다.
- **교체 범위** [기존 390~391행](../../esp32_wifi_link/main/bench/bench_web.inc#L390-L391) 전체를 교체한다. `proof47`을 쓴 뒤의 마지막 `return`부터 함수의 닫는 `}`까지다. 바로 위 `if (report47 …)` 블록과 아래 `/* Terminal snapshot only. … */` 주석을 유지한다.

```c
#if TMR_TRACK183_ENABLED
    /* Attach an optional STM32 result only to the owner's terminal snapshot. */
    if (report47 && d.base && proof.stm && len > 1 && (size_t)len < size &&
        (!strcmp(phase, "LINK_OK") || !strcmp(phase, "LINK_ABORTED") ||
         !strcmp(phase, "LINK_UNCONFIRMED"))) {
        char key[48];
        int n = snprintf(key, sizeof key, "R183,%" PRIu32 ",TRK183,base=%" PRIu32 ",",
                         proof.stm, d.base);
        if (n > 0 && (size_t)n < sizeof key) {
            xSemaphoreTake(s_stm_lock, portMAX_DELAY);
            const uint64_t head = history183_head;
            for (unsigned i = 0; i < HISTORY183_CAP && i < head; ++i) {
                const char *line = history183[(head - 1U - i) % HISTORY183_CAP].text;
                if (strncmp(line, key, (size_t)n)) continue;
                /* history183_diag checked the CRC. Keep proof47 even if full. */
                const char tag[] = ",\"r183\":\"";
                const size_t bytes = strlen(line);
                if (bytes < 192 && size - (size_t)len > sizeof tag + bytes &&
                    bytes == strspn(line, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                                          "abcdefghijklmnopqrstuvwxyz0123456789,=_-")) {
                    /* Replace the closing brace. Net growth includes the closing quote. */
                    char *p = dst + len - 1;
                    memcpy(p, tag, sizeof tag - 1U);
                    memcpy(p + sizeof tag - 1U, line, bytes);
                    memcpy(p + sizeof tag - 1U + bytes, "\"}", 3);
                    len += (int)(sizeof tag + bytes);
                }
                break;
            }
            xSemaphoreGive(s_stm_lock);
        }
    }
#endif
    return len>0 && (size_t)len<size ? len : -1;
}
```

## 2. `ws.onmessage`에서 정지 판정과 종료 사유 분리

[ui/track183.inc · 기존 389~400행](https://github.com/pr0ved99/TIL/blob/239ff22360223dc6dc8c60b4c32b8d5af4a8eb0a/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L389-L400)

<details>
<summary>기존 코드</summary>

```c
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인');\n"
    "  if(x.phase==='LINK_STOP'){\n"
    "    held=false;if(!ending)stopAt=now();\n"
    "    ending=true;result.textContent='출력 종료 · 정지 확인 중';detail.textContent=x.reason;draw();return;\n"
    "  }\n"
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
    "    const p=x.proof47,u=n=>Number.isInteger(n)&&n>=0&&n<=4294967295;\n"
    "    if(!p||p.stage!==3||!positive(p.stm)||!positive(p.stop)||![p.ack,p.first,p.second].every(u)||\n"
    "       ((p.first-p.ack)>>>0)>=1000||((p.second-p.first)>>>0)!==100||!zero(x))return finish('정지 미확인');\n"
    "    const why=x.reason==='released'&&record.stopInput?record.stopInput:x.reason;\n"
    "    return finish('종료 · '+why+' · 정지 확인',true);\n"
    "  }\n"
```

</details>

- **역할** 웹소켓으로 받은 기동·진행·종료 상태와 명령 회신을 검사해 화면을 갱신한다.
- **연결** ESP32가 보낸 마지막 `pv_state`인 `x`를 정지 판정 결과와 함께 4번의 `finish()`에 전달한다.
- **변경** 기존에는 `x.reason`을 종료 문구에 바로 넣어 서로 다른 두 시험이 똑같이 보였다. 이제 정지 확인·미확인 모두 원본 상태를 넘긴다. `LINK_STOP` 대기, 첫 표본 1,000 ms 미만, 두 번째 표본과의 간격 100 ms, 현재 PWM·속도 0 조건은 유지한다.
- **교체 범위** [기존 389~400행](https://github.com/pr0ved99/TIL/blob/239ff22360223dc6dc8c60b4c32b8d5af4a8eb0a/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L389-L400) 전체를 교체한다. `LINK_UNCONFIRMED` 검사부터 `LINK_OK`·`LINK_ABORTED` 처리의 닫는 `}`까지다. 위의 소유권 검사와 아래 `if(x.phase!=='LINK'||!x.fresh)`는 유지한다.

```c
    "  if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인',false,x);\n"
    "  if(x.phase==='LINK_STOP'){\n"
    "    held=false;if(!ending)stopAt=now();\n"
    "    ending=true;result.textContent='출력 종료 · 정지 확인 중';detail.textContent=x.reason;draw();return;\n"
    "  }\n"
    "  if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"
    "    const p=x.proof47,u=n=>Number.isInteger(n)&&n>=0&&n<=4294967295;\n"
    "    if(!p||p.stage!==3||!positive(p.stm)||!positive(p.stop)||![p.ack,p.first,p.second].every(u)||\n"
    "       ((p.first-p.ack)>>>0)>=1000||((p.second-p.first)>>>0)!==100||!zero(x))return finish('정지 미확인',false,x);\n"
    "    return finish('정지 확인',true,x);\n"
    "  }\n"
```

## 3. `ws.onmessage`에서 늦게 도착한 종료 행 보충

[ui/track183.inc · 기존 368행](https://github.com/pr0ved99/TIL/blob/239ff22360223dc6dc8c60b4c32b8d5af4a8eb0a/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L368-L368)

<details>
<summary>기존 코드</summary>

```c
    "  if(done||!['pv_state','pv_ack'].includes(x.kind))return;\n"
```

</details>

- **역할** 같은 수신 함수가 종료 뒤 도착한 상태도 구분한다.
- **연결** `finish()`가 먼저 끝났을 때 마지막 `view`와 이후 수신한 `x`를 대조한다. 같은 시험의 누락된 사유만 `showEnd()`로 넘긴다.
- **변경** 기존에는 `done`이면 이후 상태를 모두 버렸다. 이제 ESP32 기동·세션·소유자·축·종료 상태와 STM32 기동·시험·정지 번호가 모두 같을 때 첫 유효 행만 한 번 보충한다. `stopConfirmed`와 다음 시험 버튼은 그대로 둔다. 새 명령을 보내지 않는다.
- **교체 범위** [기존 368행](https://github.com/pr0ved99/TIL/blob/239ff22360223dc6dc8c60b4c32b8d5af4a8eb0a/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L368-L368) 한 줄 전체를 교체한다. 위쪽 `STM_UART`·`ESP_ONLY` 처리와 아래쪽 `tick();`는 유지한다.

```c
    "  if(done){\n"
    "    if(record?.stmResult===null&&x.r183&&x.kind==='pv_state'&&x.tx1===true&&\n"
    "       !x.ar1&&!x.gd4&&!x.gd3&&!x.gd2&&!x.gd1&&x.boot===epoch.boot&&x.session===epoch.session&&x.owner===epoch.session&&\n"
    "       x.drive===true&&x.sel===1&&x.ticket===0&&x.target===epoch.target&&\n"
    "       x.phase===view.phase&&x.reason===record.espReason&&\n"
    "       x.start67?.base===view.start67?.base&&x.proof47?.stm===view.proof47?.stm&&\n"
    "       x.proof47?.stop===view.proof47?.stop){\n"
    "      const r=readEnd(x);\n"
    "      if(!r)return;\n"
    "      showEnd(r);\n"
    "      record.events.push({ms:Math.round(now()-begin),kind:'stm_result',data:r});\n"
    "    }\n"
    "    return;\n"
    "  }\n"
    "  if(!['pv_state','pv_ack'].includes(x.kind))return;\n"
```

## 4. `readEnd()`·`showEnd()` 추가와 `finish()` 교체

[ui/track183.inc · 기존 281~290행](https://github.com/pr0ved99/TIL/blob/239ff22360223dc6dc8c60b4c32b8d5af4a8eb0a/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L281-L290)

<details>
<summary>기존 코드</summary>

```c
    "function finish(text,confirmed=false){\n"
    "  if(done)return;\n"
    "  if(record){note('end',{text,confirmed});record.result=text;record.stopConfirmed=confirmed;el('save').disabled=false}\n"
    "  el('state').textContent=confirmed?'정지 확인':'확인 필요';\n"
    "  el('feedback').textContent='마지막 수신 값 · CPS';\n"
    "  done=true;held=false;el('setup').disabled=check.disabled=true;\n"
    "  el('next').disabled=!confirmed;\n"
    "  result.textContent=text;detail.textContent=confirmed?'정지 회신과 100 ms 간격의 정지 표본 2건 확인':'실제 정지와 전원 차단을 확인해 줘.';\n"
    "  draw();\n"
    "}\n"
```

</details>

- **역할** `readEnd()`가 종료 행을 검사하고 `showEnd()`가 결과를 표시한다. `finish()`는 종료 상태와 저장·다음 시험 버튼을 확정한다.
- **연결** 2번과 3번에서 호출한다. `record`는 기존 JSON 저장 버튼이 그대로 내보낸다. 연결 종료나 화면 대기 시간 초과로 `finish()`가 호출되면 마지막 상태를 재사용하지 않는다.
- **변경** 기존에는 종료 문구와 확인 여부만 저장했다. 이제 [PC 판독기](../../../04_PC_Serial_Control/tools/monitor_c46.py#L55-L73)와 같은 형식·범위를 검사하고 CRC와 시험 번호를 대조한다. `phase=5`의 출력 시간은 32비트 시각이 한 바퀴 넘어가도 `(off-on)>>>0`으로 구한다. 출력 전 종료는 따로 표시한다. 읽을 수 없는 행은 `종료 사유 미확인`으로 남기며 정지 증거에 영향을 주지 않는다.
- **교체 범위** [기존 281~290행](https://github.com/pr0ved99/TIL/blob/239ff22360223dc6dc8c60b4c32b8d5af4a8eb0a/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L281-L290) 전체를 교체한다. `function finish(text,confirmed=false){`부터 해당 함수의 닫는 `}`까지를 세 함수로 교체한다. 위 `telemetry()`와 아래 `function lost(){`는 유지한다.

```c
    "function readEnd(x){\n"
    "  const raw=x.r183, p=x.proof47, base=x.start67?.base;\n"
    "  if(!positive(p?.stm)||!positive(base)||base>4294967295-4095||\n"
    "     (p.stop!==0&&p.stop!==base+4095)||typeof raw!=='string'||raw.length>=192)return null;\n"
    "  const m=/^R183,([0-9]{1,10}),TRK183,base=([0-9]{1,10}),phase=([1-5]),on=([0-9]{1,10}),off=([0-9]{1,10}),end=([0-9]{1,10}),reason=([a-z_]{1,24}),changes=([0-9]{1,5}),l=(-?[0-9]{1,3}),r=(-?[0-9]{1,3}),dl=(-?[0-9]{1,4}),dr=(-?[0-9]{1,4}),([0-9A-F]{4})$/.exec(raw);\n"
    "  if(!m||+m[1]!==p.stm||+m[2]!==base||crc(raw.slice(0,-5))!==m[13])return null;\n"
    "  const phase=+m[3],on=+m[4],off=+m[5],end=+m[6],reason=m[7];\n"
    "  const l=+m[9],r=+m[10];\n"
    "  if(Math.max(on,off,end)>4294967295||Math.max(Math.abs(l),Math.abs(r))>900||\n"
    "     Math.max(Math.abs(+m[11]),Math.abs(+m[12]))>=2100)return null;\n"
    "  if(phase===5?(off!==end||(!l&&!r)):(on||off||l||r||+m[8]||+m[11]||+m[12]))return null;\n"
    "  return {stm:p.stm,base,phase,on,off,end,reason,pwmMs:phase===5?(off-on)>>>0:0,raw};\n"
    "}\n"
    "function showEnd(r){\n"
    "  record.stmResult=r;\n"
    "  const labels={time:'설정 시간 도달',apply_late:'출력 갱신 지연',speed:'속도 한계',\n"
    "    distance:'변위 한계',feedback:'속도 피드백 이상',cancel:'구동 취소',estop:'비상정지'};\n"
    "  const why=r?(Object.hasOwn(labels,r.reason)?labels[r.reason]:r.reason):'종료 사유 미확인';\n"
    "  const span=r?(r.phase===5?' · '+r.pwmMs+' ms':' · 출력 전'):'';\n"
    "  const proof=record.stopConfirmed?'정지 확인':'정지 미확인';\n"
    "  record.result='STM32 '+why+span+' · '+proof;\n"
    "  result.textContent=record.result;\n"
    "  detail.textContent=(r?'STM32 '+r.reason+' · ':'')+'ESP32 '+(record.espReason||'—')+\n"
    "    (record.stopInput?' · 입력 '+record.stopInput:'')+\n"
    "    (record.stopConfirmed?' · 정지 회신 · PWM과 속도 0 표본 2건':' · 실제 정지와 전원 차단을 확인해 줘.');\n"
    "}\n"
    "function finish(text,confirmed=false,x=null){\n"
    "  if(done)return;\n"
    "  if(record){\n"
    "    record.result=text;record.stopConfirmed=confirmed;\n"
    "    if(x){record.espReason=x.reason;showEnd(readEnd(x))}\n"
    "    note('end',{text:record.result,confirmed});\n"
    "    el('save').disabled=false;\n"
    "  }\n"
    "  el('state').textContent=confirmed?'정지 확인':'확인 필요';\n"
    "  el('feedback').textContent='마지막 수신 값 · CPS';\n"
    "  done=true;held=false;el('setup').disabled=check.disabled=true;\n"
    "  el('next').disabled=!confirmed;\n"
    "  if(!x){\n"
    "    result.textContent=text;detail.textContent=confirmed?'정지 회신과 100 ms 간격의 정지 표본 2건 확인':'실제 정지와 전원 차단을 확인해 줘.';\n"
    "  }\n"
    "  draw();\n"
    "}\n"
```

## 저장 결과 확인 기준

- `stmResult.reason`과 `stmResult.pwmMs`가 위 표와 일치하고 `stmResult.raw`에는 CRC를 포함한 원문이 남는다. `espReason`은 두 회차 모두 `new_offer`이고 `stopConfirmed`는 두 회차 모두 `true`다.
- 종료 상태에서 원문이 없거나 손상됐으면 `stmResult`는 `null`이다. 나중에 같은 시험의 유효한 원문을 받으면 화면과 다음 저장본에 보충하고 `events`에 `stm_result`를 한 번 남긴다. 이미 내려받은 파일은 바뀌지 않는다.
- DISARM 회신이나 정지 표본이 부족하면 종료 사유가 있어도 `정지 미확인`을 유지하고 다음 시험 버튼은 잠긴다. 연결이 끊기거나 화면 대기 기한이 지나면 기존 종료 문구를 유지한다.

이 문서의 네 교체 블록을 추출해 임시 복사본에 적용했다. [종료 사유 검사](test_stop_result.py) 10건을 포함해 PC 검사 265건이 통과했다. 두 회차의 실제 브라우저 JSON과 무선 기록을 PC 브라우저에서 재생해 표시와 내려받은 JSON을 대조했다. 사용자가 입력한 실제 소스에서도 같은 265건이 통과했다. ESP32 빌드·설치 후 수신한 HTML로도 브라우저 검사 7건을 확인했다. 실물 구동 중 종료 보고의 전달은 다음 주행에서 확인한다. STM32와 빌드 설정은 그대로다.
