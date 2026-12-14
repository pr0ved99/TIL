# 키보드로 Wi-Fi 수동 조종하기

**12/15 안내**　아래 수정 절차와 행 번호는 해당 회차의 기록이다. 재입력하지 않는다. [기존 W·A 실물 주행](../../assets/logs/sensor_design/2026-12-14_sensor_link_25/README.md)에서 키를 놓자 정지했다. [저속 모드](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)는 빌드 완료, 플래시 전이다.

**12/13 이력 안내**　후속 센서 통합 펌웨어까지 실행했다. WASD의 실제 궤도 구동과 정지는 미검증이다. [근거](../../docs/verification/52_Wireless_Sensor_Link_and_Partial_Map_2026-12-13_ko.md) 아래는 적용 당시 기록이다. 재입력할 필요가 없다.

2026-12-12 · ESP32 웹 화면 · 저장본 PC 검증 및 사용자 빌드 완료 · 당시 플래시 보류

**당시 상태** · 키마다 마지막 입력 시각을 저장하는 수정이 반영됐어. 아래 코드는 [수정 과정과 검증 방법을 남기기 위한 기록](README.md#펌웨어-수정-안내서를-남기는-이유)이야. 다시 입력할 필요 없어. 현재 저장본은 [일반 키와 곡선 입력](../esp32_wifi_link/main/wifi_link_main.c#L734-L784), [입력 표시](../esp32_wifi_link/main/wifi_link_main.c#L859-L868), [저속 입력](../esp32_wifi_link/main/wifi_link_main.c#L645)을 참조해.

**발견한 문제와 결과** · 첫 저장본은 모든 키에 공통 시각 하나를 썼어. W+A에서 W 해제 이벤트만 누락시키고 A를 계속 반복하자 1.44초 뒤에도 전진 요청이 남았어. 수정한 저장본은 모의 시계에서 W 입력이 1.2초 동안 갱신되지 않으면 DISARM을 요청해. 오프라인 Chrome에서도 A만 반복했을 때 모의 제어 상태가 ACTIVE에서 IDLE로 바뀌었어. 두 키를 각각 갱신하는 시험에서는 조합 입력이 유지됐어.

**PC 검증** · [PC 검사 출력](../../assets/logs/wifi_link/2026-12-12_wasd_saved_pc/pc_checks.txt)에서 중복을 뺀 브라우저 시험 118개와 C 모의 검사 결과를 확인할 수 있어. [오프라인 연습 화면](../../assets/logs/wifi_link/2026-12-12_wasd_saved_pc/WASD.html)은 장치에 연결하지 않고 모의 응답을 사용해.

**ESP32-S3 빌드** · 사용자가 빌드 성공을 보고했어. 저장본에서 추출한 WASD 화면 전체 45,714바이트가 `esp32_wifi_link.bin`과 `esp32_wifi_link.elf`에 각각 한 번씩 일치했어. 앱 바이너리는 901,408바이트이고 SHA-256은 `4f55ddac6a255c725cb94c531c1be18e2bb70e2169f794d00a09159d13b56616`이야.

**다음 단계** · 저장 소스는 `C1_INFO_BENCH_MODE 3`, `C1_COMBINED_STM_UART 0`인 MONITOR야. 이번 빌드의 플래시는 보류했고 실물 WASD 조종은 검증 전이야. 다음 작업은 [STM32 무구동 통합 시험](stm32_sensor_link_bench_ko.md#입력-순서)이야.

## 조작 방법

브라우저와 RViz를 나란히 두고 키보드 포커스는 조종 창에 둬. 기존 수동 ARM과 첫 속도 0 확인을 마친 뒤 ACTIVE 상태에서 새로 누른 키만 받아. 아래 수치는 프로토콜 요청값이야. 실제 속도와 회전 반경은 바닥과 궤도에 따라 달라져.

| 입력 | 동작 | 전후진 요청 mm/s | 회전 요청 mrad/s |
| --- | --- | ---: | ---: |
| W / S | 전진 / 후진 | +100 / −100 | 0 |
| A / D | 제자리 좌회전 / 우회전 | 0 | +500 / −500 |
| W+A / W+D | 전진하면서 차체 앞쪽을 왼쪽 / 오른쪽으로 돌림 | +100 | +250 / −250 |
| S+A / S+D | 후진하면서 차체 앞쪽을 왼쪽 / 오른쪽으로 돌림 | −100 | +250 / −250 |
| 마지막 키 해제, W+S 또는 A+D | 속도 0 요청 | 0 | 0 |
| Space, Esc, 창 포커스 이탈 | 제어 해제 요청 | — | — |

- W+A에서 A를 놓으면 직진, W를 먼저 놓으면 제자리 좌회전이야. 반대 방향 키가 겹치면 기존 키 상태를 지우고 속도 0 응답을 기다려. 이후 움직이려면 방향키를 새로 눌러야 해.
- [STM32 좌우 출력 계산](../stm32_uart_mvp/Core/Src/drive_command_mapper.c)은 전후진과 회전 요청을 정규화해서 합쳐. W+A에서 +100과 +500을 같이 쓰면 왼쪽 요청이 0이 돼. 그래서 이동 중 회전은 +250 또는 −250으로 시작해. 내측 궤도가 실제로 회전하는지는 실물에서 확인해야 해.
- 키 입력은 브라우저의 물리 키 위치를 사용해. 합성 이벤트, 키 자동 반복, 단축키와 편집 중 입력은 주행을 시작하지 않아. 화면 방향 버튼과 거리 전진 입력은 키보드 입력과 동시에 사용하지 않아.
- 누른 키마다 마지막 입력 시각을 따로 기록해. 다른 키의 자동 반복 또는 해제가 이 시각을 연장할 수 없어. 유지 중인 키 하나라도 1.2초 동안 갱신되지 않으면 기존 제어 루프에서 DISARM을 요청하고 모든 키를 지워. OS가 마지막 키만 반복하면 두 키를 함께 계속 누르고 있어도 1.2초 뒤 조종이 풀릴 수 있어. 이 경우 조합을 길게 유지할 수 있는지는 실물 조종 전에 PC에서 먼저 확인해.
- 키보드도 기존 `motionReady()` 검사, `sendCommand('CMD')`, 80 ms 전송 간격, 명령별 일회용 티켓과 기존 응답 처리를 공유해. 키를 놓은 순간 이전 명령이 처리 중이면 속도 0 요청이 우선되도록 `releaseZero`를 유지해. 실제 정지 시점은 통신 지연과 차체 관성의 영향을 받아.
- 포커스를 잃으면 기존 `stopLocal(true)`가 키 상태와 제어권을 지우고 연결 중이면 DISARM을 요청해. RViz를 클릭하거나 창을 전환한 뒤에는 수동 ARM이 다시 필요해. 연결이 이미 끊겼다면 브라우저의 DISARM 도착은 보장할 수 없어.

## 첫 WASD 저장본의 수정 이력

[대상 파일 wifi_link_main.c](../esp32_wifi_link/main/wifi_link_main.c)의 첫 저장본에서 642~647행을 먼저, 506~565행을 다음에 교체했어. 아래 제목은 교체 전 행 번호이며 링크는 수정 후 해당 코드로 연결돼. 키 이름과 시각을 Map에 한 쌍씩 보관하므로 화면에서는 키 이름만 꺼내서 표시해.

### [642~647행 교체](../esp32_wifi_link/main/wifi_link_main.c#L649)

`updateButtons()` 안의 `const keys=motion&&motion.keys;`부터 `ARM 후 ACTIVE에서 방향 입력 가능`이 포함된 줄까지 교체해. 아래 `let refreshAt=Infinity;`는 유지해.

```c
    " const keys=motion&&motion.keys;\n"
    " motionHint.textContent=offer&&offer.zero_only?'속도 0 전용 · 방향 입력 비활성':\n"
    "  releaseZero?'속도 0 응답 대기':\n"
    "  keys?'입력 '+[...keys.keys()].map(k=>k.slice(-1)).join('+')+' · Space로 제어 해제':\n"
    "  motion?'누르는 동안 명령 전송 · 놓으면 속도 0':\n"
    "  canMove?'WASD 또는 방향 버튼으로 조종':'ARM 후 ACTIVE에서 방향 입력 가능';\n"
```

### [506~565행 교체](../esp32_wifi_link/main/wifi_link_main.c#L506)

`const DRIVE_KEY_TIMEOUT_MS=1200;`부터 `keyup` 처리 끝까지 교체해. 아래 `function beginMotion(event,name){`은 유지해. 만료된 키를 놓거나 늦게 반복 이벤트가 들어와도 기존 명령이 다시 살아나지 않게 해.

```c
    "const DRIVE_KEY_TIMEOUT_MS=1200;\n"
    "function motionReady(){\n"
    " const now=performance.now();\n"
    " if(motion&&motion.keys){\n"
    "  for(const seenAt of motion.keys.values()){\n"
    "   if(now-seenAt>=DRIVE_KEY_TIMEOUT_MS)return false;\n"
    "  }\n"
    " }\n"
    " const age=now-latestTelAt;\n"
    " return connected()&&intent&&focused()&&controlId>0&&nextId<=4294967295&&\n"
    "  offer!==null&&offer.zero_only===false&&offer.phase==='ACTIVE'&&\n"
    "  offer.owner_session===session&&offer.control_id===controlId&&performance.now()-offerAt<200&&\n"
    "  latestTel!==null&&latestTel.source==='STM_UART'&&latestTel.startup_state==='READY'&&\n"
    "  latestTel.stm_connected&&!latestTel.stm_stale&&latestTel.stm_age_ms+age<250&&\n"
    "  latestTel.state==='ARMED'&&latestTel.command_age_ms+age<300&&\n"
    "  Math.abs(latestTel.vx_mmps)<=100&&Math.abs(latestTel.w_mradps)<=500&&\n"
    "  Math.abs(latestTel.left_pwm)<=200&&Math.abs(latestTel.right_pwm)<=200;\n"
    "}\n"
    "function clearMotion(){\n"
    " const old=motion;motion=null;releaseZero=false;\n"
    " if(old&&old.button){try{old.button.releasePointerCapture(old.pointer);}catch(error){/* already released */}}\n"
    "}\n"
    "function applyDriveKeys(keys){\n"
    " if(!motionReady()){stopLocal(true);return;}\n"
    " const w=keys.has('KeyW'),s=keys.has('KeyS'),a=keys.has('KeyA'),d=keys.has('KeyD');\n"
    " if(!keys.size||(w&&s)||(a&&d)){\n"
    "  clearMotion();releaseZero=true;\n"
    " }else{\n"
    "  const vx=w?100:s?-100:0;\n"
    "  const turn=vx===0?500:250;\n"
    "  motion={keys,button:null,pointer:null,vx,w:a?turn:d?-turn:0,distance_mm:0};\n"
    " }\n"
    " sendCommand('CMD');updateButtons();\n"
    "}\n"
    "window.addEventListener('keydown',event=>{\n"
    " if(!event.isTrusted)return;\n"
    " const code=event.code;\n"
    " if(code==='Space'||code==='Escape'){\n"
    "  event.preventDefault();stopLocal(true);return;\n"
    " }\n"
    " if(event.ctrlKey||event.altKey||event.metaKey||event.shiftKey||event.isComposing||\n"
    "    code==='Tab'||event.target?.isContentEditable||\n"
    "    ['INPUT','TEXTAREA','SELECT'].includes(event.target?.tagName)){\n"
    "  if(motion&&motion.keys)stopLocal(true);\n"
    "  return;\n"
    " }\n"
    " if(!['KeyW','KeyA','KeyS','KeyD'].includes(code))return;\n"
    " if(releaseZero||distanceTrial!==null||(motion&&!motion.keys)||!motionReady())return;\n"
    " event.preventDefault();\n"
    " const keys=motion?motion.keys:new Map();\n"
    " if(event.repeat){\n"
    "  if(keys.has(code))keys.set(code,performance.now());\n"
    "  return;\n"
    " }\n"
    " if(keys.has(code))return;\n"
    " keys.set(code,performance.now());\n"
    " applyDriveKeys(keys);\n"
    "});\n"
    "window.addEventListener('keyup',event=>{\n"
    " if(!event.isTrusted)return;\n"
    " if(event.code==='Space'){event.preventDefault();return;}\n"
    " if(!motion||!motion.keys||!motion.keys.has(event.code))return;\n"
    " event.preventDefault();\n"
    " if(!motionReady()){stopLocal(true);return;}\n"
    " motion.keys.delete(event.code);\n"
    " applyDriveKeys(motion.keys);\n"
    "});\n"
```

## 첫 저장본에 이미 반영된 구간

아래 두 구간은 유지해. WASD를 처음 적용하는 MONITOR 원본에서만 위 두 구간의 원래 범위가 각각 597~599행과 506~520행이야.

### [336~336행 교체](../esp32_wifi_link/main/wifi_link_main.c#L336)

`distanceReady()` 안에서 `return distanceTrial===null...` 한 줄을 교체해. 수동 조종 중 거리 전진 버튼을 비활성화해.

```c
    " return distanceTrial===null&&motion===null&&motionReady()&&!releaseZero&&\n"
```

### [264~271행 교체](../esp32_wifi_link/main/wifi_link_main.c#L264)

`주행 제어` 제목과 PING 버튼 아래 첫 안내 문단부터 `물리 S0` 안내 문단 바로 위까지 교체해. ARM과 DISARM 버튼, 기존 방향 버튼의 ID는 유지해.

```c
    "<p class='sub-note'>ARM 후 조종 창을 선택한 상태에서 WASD를 누르세요. 두 키를 조합할 수 있습니다.</p>\n"
    "<div class='arm-row'><button id='arm' type='button' disabled>ARM · 속도 0</button><button id='disarm' type='button' disabled>DISARM · 제어 해제</button></div>\n"
    "<div class='direction-grid'>\n"
    "<button id='forward' type='button' disabled>W ↑ 전진</button><button id='reverse' type='button' disabled>S ↓ 후진</button>\n"
    "<button id='left' type='button' disabled>A ↶ 좌회전</button><button id='right' type='button' disabled>D ↷ 우회전</button>\n"
    "<p class='hold-label'>누르는 동안<br>방향 입력</p></div>\n"
    "<p id='motion_hint' class='log-box'>방향 입력 대기</p>\n"
    "<p class='sub-note foot-note'>마지막 키나 버튼 해제 → 속도 0 요청 · Space / Esc → DISARM<br>요청값 · 전후진 ±100 mm/s · 제자리 ±500 mrad/s · 이동 중 회전 ±250 mrad/s</p>\n"
```

## PC 확인 기준

[브라우저 모의 시험](test_wifi_wasd_page.js)은 기존 가상 시계·화면·WebSocket 환경에서 페이지를 실행해. `03_Firmware`에서 `node tests/test_wifi_wasd_page.js esp32_wifi_link/main/wifi_link_main.c --candidate`로 입력 전 임시 복사본을 검사해. 입력 후에는 `--candidate`를 빼고 실제 저장본을 검사해.

- MONITOR, ARM 전, 첫 속도 0 처리 중, 속도 0 전용 상태에서 WASD가 이동을 시작하지 않아야 해.
- 여덟 방향과 한 키씩 놓는 동작, 반대 방향 충돌, 지연된 응답 중 키 해제, 버튼과 키보드의 상호 배타 처리를 확인해.
- Space와 Esc, 창 전환, 숨김, 소유권 상실, 통신 끊김 뒤 자동으로 주행을 재개하지 않아야 해.
- W+A에서 한쪽 키만 반복될 때 1.2초 경계에서 DISARM을 요청해야 해. 두 키 모두 반복되면 입력을 유지하고, 한 키를 놓아도 남은 키의 유효 시간은 그대로여야 해.
- PC 검사는 실물 Wi-Fi 전송, 정지 시간, 주행 방향 또는 지도 작성 성공을 입증하지 않아. 1.2초는 입력 공백 판정 기준이야. 실제 정지 시간은 별도로 측정해야 해.
