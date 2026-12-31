# C-47 · 브라우저 통신 시험에서 누가 언제 중단했는지 확인하기

**ESP32 소스에 반영한 코드의 대조용 안내서다. 다시 입력할 필요가 없다.** STM32는 C-45를 유지한다. 이번 작업은 S0 잠금, 양쪽 저전압, 센서 전용 구동 차단 상태의 통신 시험에만 적용한다.

[C-46 원본과 당시 관찰](../../../assets/logs/pcb_design/2026-12-22_first_board/monitor_c46/README.md)에서는 사용자가 세 번 선택했고 PC가 명령 번호 변화 두 번을 관측했다. 그때는 클릭과 브라우저의 중단 사유를 기록하지 않아 두 번째 시험이 왜 멈췄는지 확정할 수 없다. C-47부터는 시험마다 **어디까지 진행했는지** 다음 순서로 읽는다.

| 확인할 질문 | JSON에서 볼 값 | 해석 |
|---|---|---|
| 사용자가 어느 쪽을 선택했나 | `side`, `utc`, `events[0]` | L은 왼쪽, R은 오른쪽이다. 통신 번호를 기다리는 동안에도 클릭은 기록한다. |
| 브라우저가 선택을 전송했나 | `sent`, `ws_send` 이벤트 | `true`는 WebSocket 전송 호출이 성공했다는 뜻이다. `false`인 채 취소되면 보드의 명령 번호가 바뀔 이유가 없다. |
| ESP32가 선택을 수락했나 | `accepted`, `pv_ack`의 `q` | 첫 요청 `q=1`에 대한 회신이다. 거부는 `false`, 미수신은 `null`이다. 이후 유지와 중단 요청 회신도 번호로 구별한다. |
| 중단을 먼저 요청한 쪽은 어디인가 | `trigger`, `events`, `reason` | 브라우저의 첫 계기와 ESP32가 보낸 사유를 따로 본다. `blur` 뒤 `released`는 창이 초점을 잃어 브라우저가 보낸 중단을 ESP32가 받은 경우다. `trigger=null`이면 브라우저의 요청 계기가 기록되지 않았다. |
| 통신이 몇 회까지 진행됐나 | `phase`, `echoes` | 마지막으로 수신한 ESP32 상태다. 정상 완료는 `LINK_OK`와 45회다. 중단 후 정지를 확인해도 통신 45회 완료로 집계하지 않는다. |
| STM32 정지 회신이 왔나 | `proof`, `end`, `result` | 요청 수락과 정지 회신을 분리한다. 아래 판정표와 대조한다. |

## 정지 확인을 표시하는 기준

[기존 ESP32 통신 판정](../../esp32_wifi_link/main/bench/link44.inc)과 [ACK 검사](../../esp32_wifi_link/main/bench/bench_feedback.inc)가 먼저 끝난다. ESP32가 그 결과를 `pv_state.proof47`에 실어 시험을 시작한 세션에만 보낸다. 통신 명령, UART 송신 내용, 구동 허가와 정지 시간 제한은 유지한다.

| `proof.stage` | ESP32가 확인한 마지막 단계 | 브라우저의 저장 내용 |
|---|---|---|
| `proof=null` | 해당 정보가 도착하지 않음 | 상태를 추측하지 않는다. |
| 0 | DISARM 전체 송신을 확인하지 못함 | `stop`, `ack`와 두 시각이 `null`이다. |
| 1 | DISARM 전체 송신 | `stop`에 명령 번호가 있다. 아직 회신을 확인하지 못했다. |
| 2 | 같은 명령 번호의 DISARM ACK 수신 | `ack`는 STM32의 회신 시각이다. 정지 표본 두 개가 남았다. |
| 3 | ACK 이후 같은 정지 번호로 100ms 간격의 정지 표본 두 개 확인 | `first`와 `second`에 STM32 표본 시각이 있다. |

브라우저는 기동 번호와 세션, 시험 소유자와 선택 번호를 먼저 확인한다. 회신 단계가 뒤로 가거나 앞서 본 기동 번호·정지 번호·ACK 시각이 달라지면 그 자료로 확인을 확정하지 않는다. 최종 상태가 `LINK_OK` 또는 `LINK_ABORTED`일 때만 좌우 PWM과 속도가 모두 0이고 3단계 근거가 유효해야 **정지 확인**을 표시한다. `LINK_UNCONFIRMED`, 근거 누락과 연결 중단은 각각 구별한다. 구동 차단 중의 통신 판정이므로 실제 부하에서의 제동 성능은 판단할 수 없다.

- `boot`는 ESP32 기동 번호, `proof.stm`은 STM32 기동 번호다. `session`은 브라우저 연결 번호, `q`는 해당 연결의 요청 번호다.
- `utc`는 PC 시계 기준 클릭 시각이다. `events[].ms`는 클릭 이후 경과 시간이다. `ack`, `first`, `second`는 STM32의 32비트 밀리초 시각이다. 서로 다른 시계의 숫자를 직접 빼지 않는다. 시각 0도 유효하다.
- ESP32의 기존 두 번째 표본 마감은 ACK 기준 500ms 미만이다. 화면은 두 표본 간격 100ms와 첫 표본까지 400ms 미만을 확인한다. STM32 시각이 최댓값에서 0으로 돌아와도 같은 규칙을 적용한다.

## 기록 보관과 PC 대조

화면에 최근 3건을 표시하고 같은 브라우저와 주소의 `localStorage`에 최근 20건을 보관한다. 시험 중에는 메모리에만 쌓고 종료 시 저장한다. 이벤트가 300개를 넘으면 `truncated`를 표시하고 종료 이벤트는 남긴다. 통신 허가 번호와 송신 원문은 저장하지 않는다. 저장된 기록을 다시 열어도 시험을 재개하지 않는다. 한 탭에서 사용한다.

저장소가 차단됐거나 용량이 부족하면 **이 탭에만 보관**이 표시된다. 이때는 탭을 닫기 전에 **JSON 저장**을 누른다. 탭을 강제 종료하거나 저장 전에 브라우저가 멈추면 기록을 잃을 수 있다. ESP32에는 이력이 남지 않는다. 이미 종료된 통신 시험은 JSON을 저장하기 위해 반복하지 않는다.

[PC 대조 도구](../../../04_PC_Serial_Control/tools/link_history_c47.py)는 저장된 파일 두 개만 읽는다. 프로젝트 폴더에서 실제 파일 경로를 넣어 실행한다.

```bash
python3 -B 04_PC_Serial_Control/tools/link_history_c47.py TMR_C47_기록.json 기록폴더/status.jsonl
```

[통합 모니터](../../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)가 수신한 `boot_id`, `pair41.stm`, `last_seq`와 `stm_t_ms`가 전부 일치해야 같은 표본으로 본다. `both_seen`은 두 시각 모두에서 구동 차단, S0 잠금 신호, 엔코더 유효, PWM·속도 0을 대조한 경우다. `partial`은 한 시각만, `not_seen`은 두 시각 모두 PC에서 보지 못한 경우다. PC 조회 간격 때문에 건너뛴 표본이 있을 수 있다. `no_pair`는 화면의 정지 표본 쌍이 없을 때, `invalid_pair`는 기록의 단계·시각·결과가 맞지 않을 때, `conflict`는 같은 식별자와 시각에서 PC 관측 조건이 어긋날 때다. PC는 보드의 최종 판정을 덮어쓰지 않는다.

## 함수별로 읽는 순서

1. `linkPanel44.start → submit → send`에서 클릭과 전송을 나눈다. `stop`과 `tick`은 전송 전에 선택을 취소하거나 이미 전송했다면 한 번만 중단을 요청한다.
2. `pv_publish_locked → pv_snapshot`에서 ESP32가 UART 판정의 결과를 복사해 전송한다. 신규 명령이나 추가 조회가 필요 없다.
3. `receive → history47.state → finish`에서 현재 결과를 표시한다. `connectPreview.disconnect`가 먼저 실행돼도 종료 기록은 한 건이다.

| `history47` 안의 함수 | 입력과 결과 |
|---|---|
| `read`, `draw`, `save.onclick` | 기존 JSON을 읽어 최근 요약을 일반 텍스트로 표시한다. 시험 중에는 내보내기를 잠근다. |
| `start`, `note` | 좌우 선택과 대기 여부로 새 기록을 만들고 브라우저 경과 시간을 붙인다. |
| `trigger` | 첫 중단 계기를 유지한다. 후속 계기도 이벤트에 남긴다. |
| `sent`, `ack` | LINK·HOLD·RELEASE의 전송과 ESP32 회신을 요청 번호로 구분한다. |
| `state` | 단계·회신 수·사유가 달라질 때 이벤트를 남긴다. 이번 표본의 정지 근거가 유효한지 반환한다. |
| `end` | 종료 코드와 표시 문구를 보존하고 최근 기록을 저장한다. 저장 실패 시 이 탭 안에서만 유지한다. |

## 재검사

[대조 스크립트](check.py)의 `--guide-only`는 `093b1221`에 아래 11개 블록을 적용하고 C-47 당시 커밋 `8f67791e`의 세 파일과 비교한다. 원본의 행 번호는 안내서 복원에 사용한다. 현재 [화면 선택기](../../esp32_wifi_link/main/ui/duty_page.inc#L1-L8)에서 기본 시험 화면을 선택하면 [TMR 176](../../esp32_wifi_link/main/ui/duty176.inc)이 [C-47 패널](../../esp32_wifi_link/main/ui/link44.inc)을 포함한다.

프로젝트 폴더에서 첫 명령으로 당시 코드 설명을 검증하고 두 번째 명령으로 지금 제공되는 기본 시험 화면을 검증한다. 둘 다 PC에서 실행한다.

```bash
python3 -B 03_Firmware/tests/history_c47/check.py --guide-only
python3 -B -m pytest -q -p no:cacheprovider 03_Firmware/tests/history_c47/test_c47.py::test_served_page
```

`--installed`는 현재 소스 세 파일도 C-47과 완전히 같아야 통과한다. TRK183 작업 트리에서는 불일치가 정상이다. C-47 소스와 해당 빌드가 함께 있을 때만 `--bin`에 BIN 경로를 지정한다. 이 옵션은 현재 소스 대조 후 같은 위치의 ELF와 BIN에서 화면과 회신 형식을 찾는다.

[통신·브라우저 검사](test_c47.py)와 [PC 대조 검사](../../../04_PC_Serial_Control/tests/test_link_history_c47.py)는 정상 완료, 사용자 중단, 응답 누락, 순번 불일치, 저장 차단, 페이지 재진입, PC 관측 누락과 충돌을 다룬다. PC 검사의 통과 기준은 이전 구동 차단과 송신 순서를 유지하고, 전송 전 취소가 재실행되지 않으며, ACK와 정지 표본 두 개를 갖추지 못한 시험을 정지 확인으로 표시하지 않는 것이다.

2026-12-24 PC 회귀 검사 783건이 통과했다. 사용자가 ESP32 빌드 성공을 보고했다. BIN 946,480바이트와 ELF 9,393,200바이트에서 PC의 화면 57,188바이트가 각각 일치했다. 이후 [기동 조건 비교 7건](test_restart.py)을 포함해 PC 검사 790건이 통과했다. [설치와 실측 결과](../../../assets/logs/pcb_design/2026-12-22_first_board/history_c47/README.md)에서 ESP32만 재기동한 구간의 자동 중단 세 건과 두 보드를 함께 켠 뒤 11/45에서 Space로 중단한 한 건을 구별했다. 네 건 모두 ACK와 정지 표본 두 개가 기록됐다. ESP32 단독 재기동 뒤 첫 회신 전에 자동 중단된 실물 원인은 아직 확정하지 않았다.

## 교체 코드 사용법

기준은 `093b1221`이다. 링크는 적용 후 소스이며 교체 범위는 적용 전의 양 끝 행을 모두 포함한다. 같은 파일에서 아래쪽을 먼저 바꾸면 위쪽 원래 행 번호가 유지된다. 각 파일에서 지정한 구간 외에는 그대로 둔다.

## 1. pv_snapshot · 시험 소유자에게 정지 근거 전달

[bench/bench_web.inc 적용본 280~300행](../../esp32_wifi_link/main/bench/bench_web.inc#L280-L300)

**역할**　현재 세션이 볼 수 있는 상태를 하나의 JSON으로 만든다.

**연결**　wifi_control_snapshot이 호출한다. 브라우저의 receive가 pv_state와 proof47을 받는다.

**변경**　함수 끝에서 소유자 여부와 정지 근거를 같은 잠금 안에서 복사한다. 잠금을 푼 뒤 JSON을 덧붙인다. 다른 탭에는 이 필드를 보내지 않는다. 640바이트 송신 버퍼가 부족하면 잘린 응답을 보내지 않고 실패를 반환한다.

**교체 범위**　수정 전 기준 253~261행. 기존 비소유자용 기록 복사 주석부터 함수 끝까지 바꾼다. 위쪽 상태 계산과 아래 room_csv_get은 유지한다.

```c
    /* Copy only a completed trial for a non-owner. Format after unlocking. */
    const bool include = preview_owner.finished && s->id != preview_owner.session &&
                         (pv_trace.flags & TR_DECIDED);
    trial_trace_t snapshot;
    if (include) snapshot = pv_trace;
    const bool report47 = dry && s->id == preview_owner.session &&
                          (preview_owner.finished || pv_public.proof.stage);
    const stop_evidence47_t proof = pv_public.proof;
    xSemaphoreGive(s_stm_lock);
    if (include) len = append_trial_trace(&snapshot, dst, size, len);
    if (report47 && len > 1 && (size_t)len < size) {
        size_t room = size - (size_t)len + 1U;
        int more = snprintf(dst + len - 1, room,
            ",\"proof47\":{\"stage\":%u,\"stm\":%" PRIu32 ",\"stop\":%" PRIu32
            ",\"ack\":%" PRIu32 ",\"first\":%" PRIu32 ",\"second\":%" PRIu32 "}}",
            proof.stage, proof.stm, proof.stop, proof.ack, proof.first, proof.second);
        if (more <= 0 || (size_t)more >= room) return -1;
        len += more - 1;
    }
    return len>0 && (size_t)len<size ? len : -1;
}
```

## 2. pv_publish_locked · 검증 단계 보존

[bench/bench_web.inc 적용본 21~55행](../../esp32_wifi_link/main/bench/bench_web.inc#L21-L55)

**역할**　UART 태스크가 확정한 시험 진행 상태를 웹 송신용 구조체에 복사한다.

**연결**　preview_finish_locked와 preview_step에서 s_stm_lock을 잡고 호출한다. pv_snapshot이 사본을 읽는다.

**변경**　기존 상태 전이에서 DISARM 전체 송신, 동일 번호 ACK, 정지 표본 두 개를 차례로 관찰한다. 통신 시험을 정리할 때 근거도 지운다. 이 함수는 dp와 preview_owner의 판정을 바꾸지 않는다.

**교체 범위**　수정 전 기준 14~28행. 호출 조건 주석부터 함수 끝까지 교체한다. 다음 pv_receive는 유지한다.

```c
/* Called at the end of a UART decision with s_stm_lock already held. */
static void pv_publish_locked(void)
{
    pv_public.phase = dp.phase;
    pv_public.index=dp.points;
    pv_public.edge=dp.point_tick;
    pv_public.corrections=dp.corrections;
    pv_public.cap_left=dp.cap_left;
    pv_public.cap_right=dp.cap_right;
    pv_public.misses=dp.misses;
    pv_public.sides=dp.sides;
    pv_public.level=dp.point_value;
    pv_public.proposed = dp.phase == DP_PASS ? dp.expected : 0;
    pv_public.reason = dp.failure;

    /* Observe transitions already validated by the UART task. Never infer
     * receipt from a write, or a stopped pair from an idle snapshot. */
    stop_evidence47_t *p = &pv_public.proof;
    if (!preview_owner.dry44) {
        *p = (stop_evidence47_t){0};
        return;
    }
    if (!p->stm) p->stm = pair41.stm;
    if (dp.phase == DP_STOP && dp.waiting && p->stage == 0) {
        p->stop = bench_command_sequence();
        p->stage = 1;
    } else if (dp.phase == DP_STOP_TEL && p->stage == 1) {
        p->ack = dp.last_ack_tick;
        p->stage = 2;
    } else if (dp.phase == DP_ABORTED && p->stage == 2) {
        p->first = dp.zero_tick;
        p->second = dp.last_tel_tick;
        p->stage = 3;
    }
}
```

## 3. stop_evidence47_t와 pv_public · 기록 구조

[bench/bench_web.inc 적용본 1~19행](../../esp32_wifi_link/main/bench/bench_web.inc#L1-L19)

**역할**　한 시험의 마지막 진행 단계와 시각을 구조체에 보관한다.

**연결**　pv_publish_locked가 쓰고 pv_snapshot이 읽는다. 두 경로는 기존 잠금을 공유한다.

**변경**　추가한 stage로 시각 0과 미수신을 구분한다. stm은 STM32 기동 번호, stop은 DISARM 명령 번호다.

**교체 범위**　수정 전 기준 1~12행. 파일 첫 주석부터 pv_public 선언 끝까지 교체한다. 그 아래 함수는 앞 단계 결과를 유지한다.

```c
/* Read-only DISARM evidence for the link test. A tick of zero is valid. */
typedef struct {
    unsigned stage; /* 0 no write, 1 written, 2 ACK, 3 stopped TEL pair */
    uint32_t stm, stop, ack, first, second;
} stop_evidence47_t;

/* Publish progress under s_stm_lock. CSV snapshots copy the completed
 * rows under that same lock before writing the HTTP response. */
static struct {
    dp_phase_t phase;
    int proposed;
    unsigned index, sides, corrections;
    uint32_t edge;
    unsigned cap_left, cap_right;
    uint64_t misses;
    int level;
    const char *reason;
    stop_evidence47_t proof;
} pv_public;
```

## 4. linkPanel44.receive와 clear · 회신과 종료 판정

[ui/link44.inc 적용본 187~249행](../../esp32_wifi_link/main/ui/link44.inc#L187-L249)

**역할**　수신한 WebSocket 메시지의 세션과 시험 소유권을 검사하고 다음 화면을 결정한다.

**연결**　connectPreview에서 메시지마다 호출한다. history47.ack와 state가 기록하고 finish가 결과를 확정한다.

**변경**　현재 요청과 늦게 도착한 회신을 구분한다. 보드가 성공 또는 중단을 보냈어도 정지 근거를 확인해야 한다. LINK_STOP에서는 ACK 대기와 정지 표본 대기를 구별한다. clear는 먼저 끝난 결과를 보존한다.

**교체 범위**　수정 전 기준 63~114행. receive 선언부터 linkPanel44의 마지막 닫는 중괄호까지 교체한다. 마지막 script 종료 태그는 유지한다.

```c
    "  function receive(x){\n"
    "    if(done)return !!q;\n"
    "    if(!q){\n"
    "      if(x.kind!=='pv_state')return false;\n"
    "      const offered=valid(x.k44)&&x.wait44===undefined;\n"
    "      const renewing=x.k44===0&&x.wait44===true;\n"
    "      const ok=x.phase==='WAIT'&&x.drive===false&&x.fresh===true&&(offered||renewing)&&\n"
    "        valid(x.boot)&&valid(x.session)&&x.ticket===0&&x.owner===0&&x.sel===0;\n"
    "      if(choice){\n"
    "        const why=document.hidden?'hidden':x.boot!==last.boot||x.session!==last.session?'identity':\n"
    "          !ok?'not_ready':now()-choice.time>=150||now()-at>=150?'offer_timeout':null;\n"
    "        if(why){stop(why);return true}\n"
    "      }\n"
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
    "    if(x.boot!==last.boot||x.session!==last.session){lost('identity');return true}\n"
    "    if(x.kind==='pv_ack'){\n"
    "      if(valid(x.q)&&x.q<=q)log.ack(x);\n"
    "      if(x.q===pending){\n"
    "        pending=0;\n"
    "        if(!x.accepted&&!ending){\n"
    "          if(x.q===1)finish('선택 거부 · 통신 확인을 시작하지 못했어','reject');\n"
    "          else{\n"
    "            // A HOLD can arrive after the ESP has already sent DISARM.\n"
    "            log.trigger('hold_rejected');\n"
    "            ending=true;cancel.disabled=true;result.textContent='유지 종료 · 정지 확인 중';\n"
    "          }\n"
    "        }\n"
    "      }\n"
    "      return true;\n"
    "    }\n"
    "    if(x.phase==='WAIT'&&pending===1)return true;\n"
    "    if(x.owner!==last.session||x.sel!==1||x.drive!==false||x.ticket!==0||\n"
    "       !Number.isInteger(x.echoes)||x.echoes<0||x.echoes>45){lost('bad_state');return true}\n"
    "    const verified=log.state(x);\n"
    "    tick();if(done)return true;\n"
    "    at=now();\n"
    "    if((x.phase==='LINK_OK'||x.phase==='LINK_ABORTED')&&!verified)\n"
    "      finish('정지 미확인 · 회신 확인 필요','bad_proof');\n"
    "    else if(x.phase==='LINK_OK')finish('통신 45 / 45 · 정지 확인','complete');\n"
    "    else if(x.phase==='LINK_UNCONFIRMED')finish('정지 미확인 · 추가 시험 보류','unconfirmed');\n"
    "    else if(x.phase==='LINK_ABORTED')finish('중단 · 정지 확인 · '+x.reason,'aborted');\n"
    "    else if(x.phase==='LINK_STOP'){\n"
    "      ending=true;cancel.disabled=true;\n"
    "      result.textContent=x.proof47?.stage===2?'정지 회신 수신 · 정지 표본 확인 중':'정지 회신 대기 중';\n"
    "    }\n"
    "    else if(x.phase==='LINK'&&!ending){\n"
    "      result.textContent='통신 확인 중 · '+x.echoes+' / 45';\n"
    "      if(!pending&&valid(x.k44)&&now()-lastSend>=75)send('HOLD',',k='+x.k44+',sel=1');\n"
    "    }\n"
    "    return true;\n"
    "  }\n"
    "  return {receive,tick,clear(why){if(!done)finish(q?'연결 종료 · 정지 미확인':'연결 종료',why)}};\n"
    "}\n"
```

## 5. linkPanel44.tick · 자동 중단 이유

[ui/link44.inc 적용본 178~186행](../../esp32_wifi_link/main/ui/link44.inc#L178-L186)

**역할**　선택 유효 시간, 수신 공백, 응답 대기 시간과 시험 전체 시간을 확인한다.

**연결**　기존 25ms 타이머와 receive에서 호출한다. stop과 lost가 각 사유를 받는다.

**변경**　통신 번호 대기 150ms, 상태나 요청 회신 지연 150ms, 연결 종료 500ms, 전체 제한 8초를 구분해 남긴다. 기존 제한을 유지한다.

**교체 범위**　수정 전 기준 56~62행. tick 함수만 교체한다. 양옆 이벤트 등록과 receive는 각각의 교체 범위에서 다룬다.

```c
    "  function tick(){\n"
    "    if(done)return;\n"
    "    if(choice&&(now()-choice.time>=150||now()-at>=150))return stop('offer_timeout');\n"
    "    if(!q){if(now()-at>=150)enable(false);return}\n"
    "    if(now()-at>=500)return lost('state_timeout');\n"
    "    if(now()-started>=8000)return lost('limit');\n"
    "    if(now()-at>=150)stop('stale');\n"
    "    else if(pending&&now()-lastSend>=150)stop('ack_timeout');\n"
    "  }\n"
```

## 6. linkPanel44.submit과 start · 클릭부터 기록

[ui/link44.inc 적용본 155~177행](../../esp32_wifi_link/main/ui/link44.inc#L155-L177)

**역할**　사용자가 선택한 쪽과 최신 통신 번호를 확인한 뒤 유효할 때만 전송한다.

**연결**　두 선택 버튼은 start를 호출한다. 새 번호를 기다리는 경우 receive가 submit을 호출한다.

**변경**　전송 전에 취소된 선택도 기록한다. 중단 버튼, Space, 포커스 이탈과 탭 숨김을 구별한다. 시험 태그와 번호 사용 조건을 유지한다.

**교체 범위**　수정 전 기준 38~55행. submit 선언부터 visibilitychange 등록까지 교체한다. 다음 tick 함수는 유지한다.

```c
    "  function submit(tag){\n"
    "    choice=null;started=now();\n"
    "    result.textContent='통신 확인 중 · 0 / 45';\n"
    "    send('LINK',',k='+last.k44+',p='+tag);\n"
    "  }\n"
    "  function start(tag,side){\n"
    "    if(choice||q||done)return;\n"
    "    log.start(side,last);\n"
    "    if(!last||now()-at>=150||document.hidden){\n"
    "      result.textContent='선택 취소 · 전송 전';\n"
    "      return log.end(result.textContent,document.hidden?'hidden':'stale');\n"
    "    }\n"
    "    enable(false);cancel.disabled=false;\n"
    "    if(valid(last.k44))return submit(tag);\n"
    "    choice={tag,time:now()};\n"
    "    result.textContent='새 통신 번호 대기 중';\n"
    "  }\n"
    "  left.onclick=()=>start('MXULF090050143','L');\n"
    "  right.onclick=()=>start('MXURF090050167','R');\n"
    "  cancel.onclick=()=>stop('button');\n"
    "  addEventListener('keydown',e=>{if(e.code==='Space'&&(choice||q)&&!done){e.preventDefault();stop('space')}});\n"
    "  addEventListener('blur',()=>stop('blur'));\n"
    "  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop('hidden')});\n"
```

## 7. linkPanel44.send, lost, stop · 전송과 중단

[ui/link44.inc 적용본 136~154행](../../esp32_wifi_link/main/ui/link44.inc#L136-L154)

**역할**　요청 번호를 매겨 메시지를 보내고 중단 또는 연결 손실을 처리한다.

**연결**　submit과 receive가 send를 호출한다. 사용자 조작과 타이머가 stop을 호출한다. 전송 장애는 lost로 보낸다.

**변경**　WebSocket 전송 호출이 성공한 뒤에만 요청 종류와 번호를 기록한다. 전송 전 취소에는 RELEASE를 보내지 않는다. 전송 후 중단은 기존처럼 한 번만 요청한다.

**교체 범위**　수정 전 기준 22~37행. send 선언부터 stop 함수 끝까지 교체한다. 앞의 finish와 다음 submit은 유지한다.

```c
    "  function send(op,suffix){\n"
    "    if(ws.readyState!==WebSocket.OPEN)return lost('close');\n"
    "    if(ws.bufferedAmount>0)return lost('buffer');\n"
    "    pending=++q;lastSend=now();\n"
    "    try{ws.send('BV,'+op+',b='+last.boot+',s='+last.session+',q='+q+suffix)}\n"
    "    catch{return lost('send_error')}\n"
    "    log.sent(op,q);\n"
    "  }\n"
    "  function lost(why){\n"
    "    if(!done)finish(q?'연결 끊김 · 정지 미확인':'연결 종료',why);\n"
    "    ws.close();\n"
    "  }\n"
    "  function stop(why){\n"
    "    if(done||ending||(!q&&!choice))return;\n"
    "    log.trigger(why);\n"
    "    if(choice)return finish('선택 취소 · 전송 전',why);\n"
    "    ending=true;cancel.disabled=true;result.textContent='중단 요청 · 정지 확인 중';\n"
    "    send('RELEASE',',sel=1');\n"
    "  }\n"
```

## 8. linkPanel44 초기화와 finish · 한 선택을 한 번만 종료

[ui/link44.inc 적용본 124~135행](../../esp32_wifi_link/main/ui/link44.inc#L124-L135)

**역할**　통신 확인 화면의 세션별 상태와 화면 요소를 관리한다.

**연결**　connectPreview에서 소켓 하나마다 생성한다. 종료 경로들이 finish를 공유한다.

**변경**　현재 탭의 기록기를 만들고 종료 판정을 먼저 표시한다. 저장은 현재 호출이 끝난 뒤 실행해 접속 종료 처리와 중단 요청이 저장을 기다리지 않게 한다.

**교체 범위**　수정 전 기준 12~21행. linkPanel44 선언부터 내부 finish 끝까지 교체한다. send부터는 앞서 넣은 내용을 유지한다.

```c
    "function linkPanel44(ws){\n"
    "  const get=id=>document.getElementById(id), result=get('result44'), cancel=get('stop44');\n"
    "  const left=get('test44L'), right=get('test44R'), now=()=>performance.now();\n"
    "  const valid=v=>Number.isInteger(v)&&v>0&&v<=0xffffffff;\n"
    "  let last=null, at=0, started=0, lastSend=0, q=0, pending=0, ending=false, done=false;\n"
    "  let choice=null;\n"
    "  const log=history47(get,now);\n"
    "  function enable(ok){left.disabled=right.disabled=!ok}\n"
    "  function finish(text,why){\n"
    "    choice=null;done=true;enable(false);cancel.disabled=true;result.textContent=text;\n"
    "    queueMicrotask(()=>log.end(text,why));\n"
    "  }\n"
```

## 9. 통신 패널과 history47 · 저장과 JSON 내보내기

[ui/link44.inc 적용본 1~123행](../../esp32_wifi_link/main/ui/link44.inc#L1-L123)

**역할**　시도별 이벤트와 정지 근거를 모아 요약하고 JSON 파일로 내보낸다.

**연결**　linkPanel44에서 버튼과 회신을 전달한다. read와 draw가 최근 기록을 복원하고 end가 종료 결과를 저장한다.

**변경**　첫 동작부터 저장하되 기존 기록은 표시와 파일 내보내기에만 쓴다. 현재 시험의 근거만 판정에 사용한다. 저장 권한이나 공간이 없을 때 탭 안에서 내보내기를 유지한다.

**교체 범위**　수정 전 기준 1~11행. 파일 처음부터 기존 script 시작 태그까지 교체한다. 다음 linkPanel44 선언을 중복해서 넣지 않는다.

```c
    "<section id=\"test44\" style=\"display:block;padding:16px;border:1px solid #c6d7dd;border-radius:12px;background:white\">\n"
    "  <strong>공중 시험 통신 확인 · C-47</strong>\n"
    "  <p>모터 출력 차단 · S0 잠금 유지 · USB 전원 전용</p>\n"
    "  <div class=\"row\" style=\"flex-wrap:wrap\">\n"
    "    <button disabled id=\"test44L\">왼쪽 통신 확인</button>\n"
    "    <button disabled id=\"test44R\">오른쪽 통신 확인</button>\n"
    "    <button disabled id=\"stop44\" style=\"color:#983d1f\">중단 · Space</button>\n"
    "  </div>\n"
    "  <p id=\"result44\" role=\"status\">두 보드와 센서 확인 중</p>\n"
    "  <div style=\"border-top:1px solid #dce5e9;padding-top:12px\">\n"
    "    <div class=\"row\"><strong>통신 기록</strong><button disabled id=\"save47\">JSON 저장</button></div>\n"
    "    <small id=\"store47\"></small>\n"
    "    <div id=\"rows47\" style=\"white-space:pre-line;overflow-wrap:anywhere;font-size:14px;line-height:1.8\"></div>\n"
    "  </div>\n"
    "</section>\n"
    "<script>\n"
    "// Browser-only journal. Never replay tickets or use stored data to admit a test.\n"
    "function history47(get,now){\n"
    "  const key='tmr.link.c47', status=get('store47'), save=get('save47'), list=get('rows47');\n"
    "  let rows=[], local=true, run=null, base=0;\n"
    "  const labels={\n"
    "    button:'중단 버튼',space:'Space',blur:'창 초점 이탈',hidden:'탭 숨김',\n"
    "    offer_timeout:'통신 번호 대기 만료',stale:'상태 지연',not_ready:'선택 조건 해제',\n"
    "    identity:'기동 또는 세션 변경',ack_timeout:'요청 응답 지연',reject:'선택 거부',\n"
    "    state_timeout:'상태 수신 만료',limit:'전체 시간 초과',buffer:'송신 지연',\n"
    "    send_error:'송신 실패',bad_state:'상태 불일치',bad_json:'응답 형식 오류',\n"
    "    offline:'오프라인',pagehide:'페이지 종료',close:'연결 종료',error:'연결 오류',\n"
    "    hold_rejected:'유지 거부',bad_proof:'정지 회신 불충분'\n"
    "  };\n"
    "  function read(){\n"
    "    const a=JSON.parse(localStorage.getItem(key)||'[]');\n"
    "    if(!Array.isArray(a))throw Error();\n"
    "    return a.slice(-20).filter(r=>r&&typeof r.summary==='string'&&r.schema===47);\n"
    "  }\n"
    "  function draw(){\n"
    "    save.disabled=!rows.length||!!run;\n"
    "    status.textContent=local?'이 브라우저에 최근 20건 자동 저장':'이 탭에만 보관 · 닫기 전에 JSON 저장';\n"
    "    list.textContent=rows.slice(-3).reverse().map(r=>r.summary).join('\\n')||'아직 기록 없음';\n"
    "  }\n"
    "  try{rows=read()}catch{local=false}\n"
    "  draw();\n"
    "  save.onclick=()=>{\n"
    "    if(run||!rows.length)return;\n"
    "    try{\n"
    "      const a=document.createElement('a');\n"
    "      a.href=URL.createObjectURL(new Blob([JSON.stringify(rows,null,2)],{type:'application/json'}));\n"
    "      a.download='TMR_C47_'+Date.now()+'.json';\n"
    "      a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);\n"
    "    }catch{status.textContent='JSON 저장 실패 · 탭을 유지해 줘'}\n"
    "  };\n"
    "  function note(event,data={}){\n"
    "    if(!run)return;\n"
    "    if(run.events.length<300||event==='end')run.events.push({ms:Math.round(now()-base),event,...data});\n"
    "    else run.truncated=true;\n"
    "  }\n"
    "  function start(side,x){\n"
    "    base=now();\n"
    "    run={schema:47,utc:new Date().toISOString(),side,boot:x?.boot,session:x?.session,\n"
    "      sent:false,accepted:null,trigger:null,phase:null,reason:'',echoes:null,proof:null,truncated:false,events:[]};\n"
    "    save.disabled=true;\n"
    "    note('click',{waiting:x?.wait44===true});\n"
    "  }\n"
    "  function trigger(why){\n"
    "    if(run&&!run.trigger)run.trigger=why;\n"
    "    note('trigger',{why});\n"
    "  }\n"
    "  function sent(op,q){\n"
    "    if(op==='LINK')run.sent=true;\n"
    "    note('ws_send',{op,q});\n"
    "  }\n"
    "  function ack(x){\n"
    "    if(x.q===1&&run.sent&&run.accepted===null&&typeof x.accepted==='boolean')run.accepted=x.accepted;\n"
    "    note('pv_ack',{q:x.q,accepted:x.accepted,late:x.aborted_sel===1});\n"
    "  }\n"
    "  function state(x){\n"
    "    const p=x.proof47, u=n=>Number.isInteger(n)&&n>=0&&n<=0xffffffff;\n"
    "    const terminal=x.phase==='LINK_ABORTED'||(x.phase==='LINK_OK'&&x.echoes===45);\n"
    "    const zero=x.left===0&&x.right===0&&x.lc===0&&x.rc===0;\n"
    "    let verified=false;\n"
    "    if(p&&u(p.stage)&&p.stage<=3&&u(p.stm)&&p.stm&&\n"
    "       (!p.stage||(u(p.stop)&&p.stop))&&(p.stage<2||u(p.ack))&&\n"
    "       (p.stage<3||(terminal&&zero&&u(p.first)&&u(p.second)&&((p.second-p.first)>>>0)===100&&\n"
    "                    ((p.first-p.ack)>>>0)<400))){\n"
    "      const {stage,stm}=p;\n"
    "      const prior=run.proof;\n"
    "      if(!prior||(stage>=prior.stage&&prior.stm===stm&&(!prior.stage||prior.stop===p.stop)&&\n"
    "                  (prior.stage<2||prior.ack===p.ack))){\n"
    "        run.proof={stage,stm,stop:stage?p.stop:null,ack:stage>=2?p.ack:null,\n"
    "                   first:stage===3?p.first:null,second:stage===3?p.second:null};\n"
    "        if(stage!==prior?.stage)note('stop',{stage});\n"
    "        verified=stage===3;\n"
    "      }\n"
    "    }\n"
    "    const {phase,echoes}=x, reason=typeof x.reason==='string'?x.reason:'';\n"
    "    if(run.phase!==phase||run.echoes!==echoes||run.reason!==reason){\n"
    "      Object.assign(run,{phase,echoes,reason});\n"
    "      note('pv_state',{phase,echoes,reason});\n"
    "    }\n"
    "    return verified;\n"
    "  }\n"
    "  function end(text,why){\n"
    "    if(!run)return;\n"
    "    note('end',{why});\n"
    "    const r=run;\n"
    "    run=null;\n"
    "    r.end=why;r.result=text;\n"
    "    const receipt=!r.sent?'전송 전':r.accepted===true?'ESP 수락':r.accepted===false?'ESP 거부':'ESP 응답 미확인';\n"
    "    const p=r.proof;\n"
    "    const stop=!p?.stage?'':('DISARM #'+p.stop+' · '+['','ACK 미확인','ACK 수신','ACK 및 정지 2건'][p.stage]);\n"
    "    const board={released:'중단 요청 수신',hold_timeout:'유지 시간 초과',queue_timeout:'선택 대기 초과',\n"
    "      ack_timeout:'보드 응답 지연',link_reply:'회신 불일치',link_inputs:'입력 조건 변경',\n"
    "      link_tel:'상태 표본 오류',stop_timeout:'정지 확인 시간 초과'}[r.reason]||r.reason;\n"
    "    const result={complete:'완료',aborted:'중단',unconfirmed:'정지 미확인'}[why];\n"
    "    r.summary=[new Date(r.utc).toTimeString().slice(0,8),r.side==='L'?'왼쪽':'오른쪽',receipt,\n"
    "      labels[r.trigger],r.echoes===null?'':r.echoes+'/45',board,why!==r.trigger&&labels[why],stop,result]\n"
    "      .filter(Boolean).join(' · ');\n"
    "    if(local)try{rows=read()}catch{local=false}\n"
    "    rows=rows.concat(r).slice(-20);\n"
    "    if(local)try{localStorage.setItem(key,JSON.stringify(rows))}catch{local=false}\n"
    "    draw();\n"
    "  }\n"
    "  return {start,sent,ack,state,trigger,end};\n"
    "}\n"
```

## 10. connectPreview와 disconnect · 연결 종료 사유

[ui/duty_page.inc 적용본 651~697행](../../esp32_wifi_link/main/ui/duty_page.inc#L651-L697) · [현재 본문](../../esp32_wifi_link/main/ui/duty176.inc#L650-L696)

**역할**　시험 화면, 전압 표시와 기존 WebSocket 한 개를 연결하고 종료 시 타이머를 해제한다.

**연결**　페이지가 connectPreview를 한 번 호출한다. disconnect가 check44.clear에 종료 이유를 넘긴다.

**변경**　offline, pagehide, close, error, 수신 형식 오류와 상태 시간 초과를 구분한다. 이전 연결에서 완료한 시험은 다시 저장하지 않는다.

**교체 범위**　수정 전 기준 651~697행. connectPreview 선언부터 함수 끝까지 교체한다. 그 아래 connectPreview 호출 한 줄은 유지한다.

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
    "      function disconnect(event){\n"
    "        if(ended)return;\n"
    "        ended=true;\n"
    "        check44.clear(event?.type||event||'close');\n"
    "        k1Panel.clear('연결 종료');\n"
    "        clearInterval(timer);\n"
    "        lost();\n"
    "        ws.close();\n"
    "      }\n"
    "      ws.onopen=()=>{if(!ended)ws.send('HELLO')};\n"
    "      ws.onmessage=e=>{\n"
    "        if(ended)return;\n"
    "        let x;\n"
    "        try{x=JSON.parse(e.data)}catch{disconnect('bad_json');return}\n"
    "        if(!x || typeof x!=='object'){disconnect('bad_json');return}\n"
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
    "        if(performance.now()-lastState>=2000)disconnect('state_timeout');\n"
    "      },25);\n"
    "    }\n"
    "  });\n"
    "}\n"
```

## 11. PAGE · 시험 범위 안내

[ui/duty_page.inc 적용본 35~35행](../../esp32_wifi_link/main/ui/duty_page.inc#L35-L35) · [현재 본문](../../esp32_wifi_link/main/ui/duty176.inc#L34-L34)

**역할**　현재 사용할 수 있는 통신 확인과 잠긴 구동 메뉴를 구분한다.

**연결**　page_get이 전달하는 HTML에서 통신 패널 바로 아래에 표시한다.

**변경**　패널과 안내 문구의 버전을 C-47로 맞춘다. 기존 구동 메뉴는 잠긴 채로 둔다.

**교체 범위**　수정 전 기준 35~35행. 안내 문단 한 줄만 바꾼다. 위의 include와 아래 form은 유지한다.

```c
    "<p>아래 구동 메뉴는 잠겨 있어. C-47은 위의 통신 확인만 사용해.</p>\n"
```
