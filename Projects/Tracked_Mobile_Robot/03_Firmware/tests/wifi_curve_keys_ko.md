# SENSOR-LINK-13 · 긴 곡선을 키 하나로 유지하기

**ESP32 웹 화면 입력안** · 사용자가 [오프라인에서 W 반복 0회, D 반복 34회](../../assets/logs/sensor_design/2026-12-13_sensor_link_12/keyboard_wd.png)를 확인했다. 이번 작업은 소스 저장과 PC 검사까지다. [S0 잠금 감지](../../assets/logs/sensor_design/2026-12-13_sensor_link_11/README.md)가 확인될 때까지 실물 조종은 보류한다.

| Q | W | E |
|:---:|:---:|:---:|
| 전진 + 좌회전 ↖ | 전진 ↑ | 전진 + 우회전 ↗ |
| **A** 제자리 좌회전 | **S** 후진 ↓ | **D** 제자리 우회전 |
| **Z** 후진 + 좌회전 | | **C** 후진 + 우회전 |

좌우는 로봇의 앞머리가 도는 방향이다. Z와 C의 선속도는 음수다. 기존 WASD와 두 키 조합은 그대로 둔다. 긴 곡선은 **단독 키**를 쓴다.

## 왜 E 하나만 기록할까?

```text
실제 입력       마지막 입력 시각을 관리하는 키        계산할 방향       전송값 (mm/s, mrad/s)
W + D     →    W, D 각각 확인                  →  W + D      →  100, −250
E         →    E 하나만 확인                   →  W + D      →  100, −250
```

D 반복으로 W 시각까지 갱신하면 W 해제를 놓쳤을 때 전진이 남을 수 있다. 따라서 물리 키와 방향 계산을 분리한다. E 반복은 E 시각만 갱신한다. 명령 전송은 기존 주기와 응답 확인 경로에서 처리한다. W+D를 길게 누를 때 W 반복이 끊기면 기존처럼 1.2초에 해제될 수 있다.

## 입력할 곳 4개

[ESP32의 wifi_link_main.c](../esp32_wifi_link/main/wifi_link_main.c)에서 아래 순서대로 교체한다. **아래 행부터 위로** 작업하면 앞쪽 행 번호가 유지된다. 행 번호는 12/13 사용자 입력 전 기준이다. 각 코드 블록 안의 큰따옴표와 `\n`도 C 문자열의 일부다. STM32와 다른 파일은 그대로 둔다.

### 1. 667행 교체

`updateButtons()`에서 `canMove?'WASD 또는 방향 버튼으로 조종'`으로 시작하는 한 줄이다.

```c
    "  canMove?'WASD · 곡선 Q/E/Z/C · 방향 버튼':'ARM 후 ACTIVE에서 방향 입력 가능';\n"
```

### 2. 565행 교체

`keydown`에서 `if(!['KeyW','KeyA','KeyS','KeyD'].includes(code))return;` 한 줄이다. 다음 줄의 `if(releaseZero||` 조건은 유지한다.

```c
    " if(!['KeyW','KeyA','KeyS','KeyD'].includes(code)&&!CURVE_KEYS.has(code))return;\n"
```

### 3. 541~544행 교체

`function applyDriveKeys(keys){`부터 `if(!keys.size||(w&&s)||(a&&d)){`까지 네 줄을 교체한다. 바로 아래 `clearMotion();releaseZero=true;`는 남겨 둔다. `CURVE_KEYS`는 함수 밖에 둔다.

```c
    "const CURVE_KEYS=new Map([\n"
    " ['KeyQ','WA'],['KeyE','WD'],\n"
    " ['KeyZ','SA'],['KeyC','SD']\n"
    "]);\n"
    "function applyDriveKeys(keys){\n"
    " if(!motionReady()){stopLocal(true);return;}\n"
    " const curve=[...keys.keys()].find(code=>CURVE_KEYS.has(code));\n"
    " const pair=CURVE_KEYS.get(curve)||'';\n"
    " const held=k=>keys.has('Key'+k)||pair.includes(k);\n"
    " const w=held('W'),s=held('S'),a=held('A'),d=held('D');\n"
    " if(!keys.size||(curve&&keys.size>1)||(w&&s)||(a&&d)){\n"
```

### 4. 277행 교체

`주행 제어` 제목 바로 아래 `ARM 후 조종 창을 선택한 상태에서 WASD`가 들어 있는 한 줄을 교체한다. 다음 줄은 `arm-row`다.

```c
    "<p class='sub-note'>ARM 후 WASD로 조종하세요. 두 키를 오래 누르면 제어가 풀릴 수 있습니다.<br>긴 곡선은 한 키만 사용하세요. Q=W+A · E=W+D · Z=S+A · C=S+D<br>곡선 키와 다른 방향 키가 겹치면 속도 0을 요청합니다.</p>\n"
```

## 동작과 확인 기준

| 입력 | 기대 동작 |
|---|---|
| Q / E / Z / C 하나를 반복 | 각각 WA / WD / SA / SD의 선속도·각속도 유지. 반복 자체는 CMD를 추가 송신하지 않는다. |
| 마지막 키 해제 또는 곡선 키와 다른 방향 키가 겹침 | 보류 중인 응답이 있으면 기다린 뒤 속도 0을 우선 요청한다. 이전 키의 반복만으로 재출발하지 않는다. |
| 키 해제와 반복이 모두 끊김 | 새 상태와 정상 응답이 계속 들어와도 마지막 키 갱신에서 1,200 ms가 지나면 제어 해제를 요청한다. |
| Space, Esc, 포커스 상실, 탭 숨김 | 입력을 지우고 연결 중이면 DISARM을 요청한다. 전송 실패 시 기존 보드 측 정지 기한이 유지된다. |

[PC 검사](test_wifi_curve_keys.py) · [검증 결과](../../assets/logs/sensor_design/2026-12-13_sensor_link_13/README.md). 실제 보드 빌드, 플래시, 무선 연결에서의 거절, 물리적 정지와 S0 상태는 별도 확인 대상이다.
