# TRK183 · P·PI 목표 속도 상한 8,000 CPS 교체 안내

**적용 결과**　`cc2eb395` 소스와 PC 검사 127건을 확인했다. 사용자가 두 보드 설치를 마쳤다. [정지 상태 226건과 빌드 대조](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/speed_8000_idle/README.md)까지 완료했다. 아래 교체 과정은 이력이다. 새 목표를 적용한 실물 주행 기록은 미확인이다.

2026-12-29 · 원본 커밋 `2e49e32b` · [현재 통합 시험](README.md) · [카펫 16회 분석](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md)

**8,000 CPS는 좌우 각각 입력할 수 있는 목표의 상한이다. 기본 목표는 400 CPS로 유지한다.** 01~12는 두 보드의 소스 변경 안내다. 13~14는 Codex가 관리하는 PC 코드의 참고 자료다. PC 코드는 직접 입력할 필요가 없다.

| 항목 | 기존 | 교체 후 |
|---|---|---|
| P·PI 목표 | 300·400·500 CPS 중 선택 | 100~8,000 CPS를 10 CPS 단위로 직접 입력 |
| 동작 중 속도 조절 | 100 CPS | 10·50·100 CPS 중 선택, 기본 100 |
| 수동 PWM과 축별 유지 상한 | 최대 90% | 유지 |
| 기동 | P·PI 100~500 ms, 기동 듀티 별도 | 유지 |
| 실제 속도와 변위 차단 | 한 축이라도 절대 속도 1,000 CPS 또는 절대 순변위 2,100카운트 도달 | 양쪽 차단 유지 |

> **입력한 목표는 제어 계산에 바로 쓰인다.** 높은 목표에서는 첫 속도 보정부터 PWM이 설정 상한까지 올라갈 수 있다. 속도 차단은 표본을 읽은 뒤에 작동하므로 출력 급증이나 순간 초과를 미리 막아 주지 않는다. 8,000 CPS는 실물 시험 권장값이 아니다. 기존 차단 조건으로는 그 속도를 유지할 수 없다. 과전류·과열 자동 차단은 없다.

## 입력 순서

1. [공용 헤더](#shared) 4곳 → [STM32](#stm) 1곳 → [ESP32](#esp) 7곳 순서다. 공용 헤더는 한 번만 수정한다. ESP32 화면 코드도 C 문자열이므로 각 줄 양끝 따옴표와 `\n`을 그대로 붙인다.
2. [PC 판독기](#reader)와 [PC 검사](#tests)는 이미 반영했다. 구형 판독기는 V 형식의 새 속도 설정 기록을 해석하지 못한다.
3. 각 파일은 **아래 행부터 위로** 교체한다. 원본 줄 번호가 밀리지 않도록 파일 전체 자동 정렬은 마지막까지 미룬다. 기존 코드와 다르면 줄 번호로 덮지 말고 본문을 대조한다. 기존 코드 접기 아래의 교체 코드만 사용한다.

## 전송과 계산

- 화면과 브라우저 JSON의 `goal`은 실제 CPS다. 새 속도 명령은 첫 글자 `V`, 선택 식별자는 `V2`를 쓴다. 예를 들어 좌 8,000·우 400은 검사값 바로 앞 여섯 자리에 `800040`으로 들어간다. 수신 측은 검사값과 범위를 확인한 후 `[8000, 400]`으로 복원한다. X로 정지시킨 축은 계속 000이다.
- 기존 `T` 명령과 `V1`은 유지한다. 예전 속도 계획의 `300500`은 300·500 CPS, 새 계획의 같은 여섯 자리는 3,000·5,000 CPS다. PWM은 계속 원래 퍼밀 단위를 쓴다. 같은 시험 도중 두 형식의 혼용은 거부한다.
- [회신 형식](../../shared/link44.h#L36-L54)은 128바이트 버퍼에 줄바꿈까지 126바이트를 쓴다. 양쪽을 네 자리로 늘리면 문자열 종료 공간이 부족하다. 10 CPS 단위로 바꾸면 현재 계획 38자, 검사값 위치와 회신 길이가 유지된다.
- 기존 [기본 듀티 표](../../shared/ground_pi.def)는 다른 시험에서도 공유한다. TRK183 안에서만 기존 세 점을 그대로 쓰고 그 사이를 보간한다. 500 CPS를 넘겨도 기본 듀티는 9%이며 속도 오차에 따른 보정만 커진다. 이 결정은 고속에서의 실제 듀티 관계를 검증할 때까지 쓸 임시 계산이다. 목표를 높이는 것만으로 카펫 좌회전 정체가 해결됐다고 볼 수 없다.
- [STM32 실측 판정](https://github.com/pr0ved99/TIL/blob/cc2eb395d35dd349bce6ea222e1f91cd03accefb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L142-L155), [ESP32 실측 대조](../../esp32_wifi_link/main/bench/link44.inc#L127-L148), [보호 기준값](../../shared/air48.h#L45-L62), `trk_update`의 기동 후 속도 피드백 검사, 비상정지·통신·전압 조건은 수정하지 않는다.

<a id="shared"></a>

## 공용 헤더 · 양쪽 보드

[03_Firmware/shared/track183.h](https://github.com/pr0ved99/TIL/blob/cc2eb395d35dd349bce6ea222e1f91cd03accefb/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h)

### 01 · trk_change_ok

<details>
<summary>기존 코드 · 96~106행</summary>

```c
static inline bool trk_change_ok(const track183_plan_t *a, const track183_plan_t *b)
{
    if (memcmp(a->text,b->text,TRK_PREFIX)) return false;
    for (unsigned i=0;i<2;++i) {
        const int delta=(int)b->goal[i]-(int)a->goal[i];
        int magnitude=delta<0?-delta:delta;
        if (a->mode=='U' ? (magnitude!=0 && magnitude!=1 && magnitude!=5 &&
                             magnitude!=10 && magnitude!=50) : magnitude>100) return false;
    }
    return true;
}
```

</details>

**교체 코드**

- **역할** 구동 도중 새 목표와 직전 목표의 차이만 검사한다.
- **연결** ESP32는 화면 요청을 받을 때, STM32는 유지 명령을 적용하기 전에 호출한다.
- **변경** 속도 변경 폭을 좌우 각각 0·10·50·100 CPS로 제한한다. 0은 해당 축을 유지할 때 쓴다. 앞 28자 대조는 유지하므로 제어 방식이나 속도 단위를 구동 중에 바꿀 수 없다. PWM의 기존 4가지 조절 폭도 유지한다.
- **교체 범위** [track183.h 기존 96~106행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L96-L106) 전체. 아래의 헤더 종료 지시문은 유지한다.

```c
static inline bool trk_change_ok(const track183_plan_t *a, const track183_plan_t *b)
{
    if (memcmp(a->text,b->text,TRK_PREFIX)) return false;
    for (unsigned i=0;i<2;++i) {
        const int delta=(int)b->goal[i]-(int)a->goal[i];
        int magnitude=delta<0?-delta:delta;
        if (a->mode=='U' ? (magnitude!=0 && magnitude!=1 && magnitude!=5 &&
                             magnitude!=10 && magnitude!=50) :
            (magnitude!=0 && magnitude!=10 && magnitude!=50 && magnitude!=100)) return false;
    }
    return true;
}
```

### 02 · trk_tag_valid

<details>
<summary>기존 코드 · 87~94행</summary>

```c
static inline bool trk_tag_valid(const char *tag)
{
    return strlen(tag)==14 && !memcmp(tag,"T183",4) &&
        (tag[4]=='A'||tag[4]=='G') && (tag[5]=='U'||tag[5]=='P'||tag[5]=='I') &&
        (tag[6]=='F'||tag[6]=='R'||tag[6]=='X') && (tag[7]=='F'||tag[7]=='R'||tag[7]=='X') &&
        (tag[6]!='X'||tag[7]!='X') && !memcmp(tag+8,"V1",2) &&
        strspn(tag+10,"0123456789ABCDEF")==4;
}
```

</details>

**교체 코드**

- **역할** 선택 단계에서 세션에 사용할 14자 식별자의 형식을 검사한다.
- **연결** 공용 link44_tag가 문자열을 넘긴다. STM32는 첫 유지 명령에서 다시 생성한 식별자와도 비교한다.
- **변경** V2는 P와 PI에만 허용한다. 기존 PWM과 구형 속도 계획은 V1을 유지한다.
- **교체 범위** [track183.h 기존 87~94행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L87-L94) 전체. 아래 trk_change_ok는 앞서 바꾼 상태로 둔다.

```c
static inline bool trk_tag_valid(const char *tag)
{
    return strlen(tag)==14 && !memcmp(tag,"T183",4) &&
        (tag[4]=='A'||tag[4]=='G') && (tag[5]=='U'||tag[5]=='P'||tag[5]=='I') &&
        (tag[6]=='F'||tag[6]=='R'||tag[6]=='X') && (tag[7]=='F'||tag[7]=='R'||tag[7]=='X') &&
        (tag[6]!='X'||tag[7]!='X') &&
        (!memcmp(tag+8,"V1",2) || (tag[5]!='U' && !memcmp(tag+8,"V2",2))) &&
        strspn(tag+10,"0123456789ABCDEF")==4;
}
```

### 03 · trk_tag

<details>
<summary>기존 코드 · 82~85행</summary>

```c
static inline void trk_tag(const track183_plan_t *t, char tag[15])
{
    snprintf(tag,15,"T183%.4sV1%.4s",t->text+1,t->text+TRK_BODY);
}
```

</details>

**교체 코드**

- **역할** 시험 방향과 제어 방식, 속도 단위 버전, 최초 계획의 검사값을 한 식별자로 묶는다.
- **연결** ESP32가 선택 명령에 넣고 STM32의 trk_keep가 같은 값인지 확인한다.
- **변경** 새 속도 계획에 V2를 붙인다. 구형 STM32는 V2 선택 단계에서 거부하므로 800을 800 CPS로 오인해 구동하지 않는다.
- **교체 범위** [track183.h 기존 82~85행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L82-L85) 전체. 다음 trk_tag_valid는 유지한다.

```c
static inline void trk_tag(const track183_plan_t *t, char tag[15])
{
    const char version = t->text[0]=='V' ? '2' : '1';
    snprintf(tag,15,"T183%.4sV%c%.4s",t->text+1,version,t->text+TRK_BODY);
}
```

### 04 · trk_decode

<details>
<summary>기존 코드 · 38~73행</summary>

```c
static inline bool trk_decode(const char *s, size_t n, track183_plan_t *out)
{
    if (n != TRK_LEN || s[0] != 'T' || (s[1] != 'A' && s[1] != 'G') ||
        (s[2] != 'U' && s[2] != 'P' && s[2] != 'I')) return false;
    for (unsigned i=5; i<TRK_BODY; ++i)
        if (s[i] < '0' || s[i] > '9') return false;
    char crc[5];
    snprintf(crc, sizeof crc, "%04X", trk_crc(s, TRK_BODY));
    if (memcmp(s+TRK_BODY, crc, 4)) return false;
    track183_plan_t t = {.mode=s[2], .boost_ms=trk_num(s+11), .kp=trk_num(s+20),
        .ki=trk_num(s+23), .seconds=10U*(s[26]-'0')+(s[27]-'0')};
    if (t.seconds > 60 || t.boost_ms > 500 || t.kp > 300 || t.ki > 500 ||
        (t.mode != 'I' && t.ki) || (t.mode == 'U' && t.kp) ||
        (t.mode != 'U' && t.boost_ms < 100)) return false;
    for (unsigned i=0; i<2; ++i) {
        char d=s[3+i];
        if (d!='X' && d!='F' && d!='R') return false;
        t.sign[i] = d=='X' ? 0 : d=='F' ? 1 : -1;
        t.launch[i]=trk_num(s+5+i*3);
        t.cap[i]=trk_num(s+14+i*3);
        t.goal[i]=trk_num(s+28+i*3);
        if (!t.sign[i]) {
            if (t.launch[i] || t.goal[i] || t.cap[i]) return false;
            continue;
        }
        if (!t.cap[i] || t.cap[i]>TRK_MAX || t.launch[i]>TRK_MAX ||
            (!!t.boost_ms != !!t.launch[i])) return false;
        if (t.mode=='U') {
            if (t.goal[i]>t.cap[i]) return false;
        } else if (t.goal[i]!=300 && t.goal[i]!=400 && t.goal[i]!=500) return false;
    }
    if (!t.goal[0] && !t.goal[1]) return false;
    memcpy(t.text, s, n);
    *out = t;
    return true;
}
```

</details>

**교체 코드**

- **역할** 한 번에 받은 38자 시험 계획을 확인하고 제어에 사용할 수치로 복원한다.
- **연결** ESP32의 WebSocket 요청 처리와 STM32의 trk_keep가 같은 헤더를 사용한다. 두 보드 모두 goal에 실제 CPS를 저장한다.
- **변경** 새 V 형식의 활성 축은 010~800을 100~8,000 CPS로 복원한다. 정지 축 X는 계속 000이다. T 형식의 P·PI는 과거 300·400·500만 허용한다. 검사값은 변환 전 원문으로 검사하며 PWM은 T 형식만 쓴다.
- **교체 범위** [track183.h 기존 38~73행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L38-L73) 전체. 앞의 trk_num과 뒤의 trk_start_valid는 유지한다.

```c
static inline bool trk_decode(const char *s, size_t n, track183_plan_t *out)
{
    if (n != TRK_LEN || (s[0]!='T' && s[0]!='V') || (s[1] != 'A' && s[1] != 'G') ||
        (s[2] != 'U' && s[2] != 'P' && s[2] != 'I')) return false;
    const bool scaled = s[0]=='V';
    if (scaled && s[2]=='U') return false;
    for (unsigned i=5; i<TRK_BODY; ++i)
        if (s[i] < '0' || s[i] > '9') return false;
    char crc[5];
    snprintf(crc, sizeof crc, "%04X", trk_crc(s, TRK_BODY));
    if (memcmp(s+TRK_BODY, crc, 4)) return false;
    track183_plan_t t = {.mode=s[2], .boost_ms=trk_num(s+11), .kp=trk_num(s+20),
        .ki=trk_num(s+23), .seconds=10U*(s[26]-'0')+(s[27]-'0')};
    if (t.seconds > 60 || t.boost_ms > 500 || t.kp > 300 || t.ki > 500 ||
        (t.mode != 'I' && t.ki) || (t.mode == 'U' && t.kp) ||
        (t.mode != 'U' && t.boost_ms < 100)) return false;
    for (unsigned i=0; i<2; ++i) {
        char d=s[3+i];
        if (d!='X' && d!='F' && d!='R') return false;
        t.sign[i] = d=='X' ? 0 : d=='F' ? 1 : -1;
        t.launch[i]=trk_num(s+5+i*3);
        t.cap[i]=trk_num(s+14+i*3);
        t.goal[i]=trk_num(s+28+i*3);
        if (!t.sign[i]) {
            if (t.launch[i] || t.goal[i] || t.cap[i]) return false;
            continue;
        }
        if (!t.cap[i] || t.cap[i]>TRK_MAX || t.launch[i]>TRK_MAX ||
            (!!t.boost_ms != !!t.launch[i])) return false;
        if (t.mode=='U') {
            if (t.goal[i]>t.cap[i]) return false;
        } else if (scaled) {
            /* V carries 10 CPS per unit. All callers use actual CPS. */
            if (t.goal[i]<10U || t.goal[i]>800U) return false;
            t.goal[i]*=10U;
        } else if (t.goal[i]!=300 && t.goal[i]!=400 && t.goal[i]!=500) return false;
    }
    if (!t.goal[0] && !t.goal[1]) return false;
    memcpy(t.text, s, n);
    *out = t;
    return true;
}
```

<a id="stm"></a>

## STM32 · 속도 보정

[03_Firmware/stm32_uart_mvp/Core/Src/track183.inc](https://github.com/pr0ved99/TIL/blob/cc2eb395d35dd349bce6ea222e1f91cd03accefb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc)

### 05 · trk_base_milli · trk_regulate

<details>
<summary>기존 코드 · 44~64행</summary>

```c
/* Same fixed-point units as g179_pi. Compute from a complete speed window,
 * without integrating at rest or against an output limit. */
static int trk_regulate(unsigned i, int cps, unsigned dt)
{
    const track183_plan_t *p=&trk.plan;
    const int err=(int)p->goal[i]-cps;
    const int ff=ground_base_milli((int)p->goal[i]);
    const int cap=(int)p->cap[i]*1000000;
    const int base=(ff+(int)p->kp*err)*1000;
    if (p->mode=='I') {
        int sum=trk.integral[i]+(int)p->ki*err*(int)dt;
        const int high=p->goal[i]==400 ? 12000000 : 10000000;
        if (sum>high) sum=high;
        if (sum< -10000000) sum= -10000000;
        if (!((err>0 && base+sum>=cap) || (err<0 && base+sum<500000)))
            trk.integral[i]=sum;
    }
    const int command=base+trk.integral[i];
    if (command<500000) return 0;
    return command>=cap ? (int)p->cap[i] : (command+500000)/1000000;
}
```

</details>

**교체 코드**

- **역할** trk_base_milli가 목표에 해당하는 기본 듀티를 구한다. trk_regulate는 속도 오차에 따른 P·I 보정을 더해 축별 PWM 크기를 반환한다.
- **연결** 기동 후 trk_update가 방향을 반영한 양의 CPS와 100~120 ms 구간 길이를 넘긴다. 반환값에 방향을 붙이고 기존 출력 검사를 거친다.
- **변경** 기존 표 밖에서 0을 반환하는 문제와 32비트 곱셈 넘침을 함께 해결한다. 목표 8,000, 실측 10, Kp 입력 0.300이면 기본값과 P항의 내부 합이 2,487,000,000이다. 오차부터 64비트로 계산한 뒤 제한 후에만 int로 바꾼다. 0·300·400·500 사이를 직선으로 잇고, 500 이상에서는 기본값 9%를 유지한다. 표 바깥은 임시 처리이며 고속 실측 보정값은 없다. 적분 제한과 포화 방지 조건은 유지한다.
- **교체 범위** [track183.inc 기존 44~64행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L44-L64) 전체. 기존 주석부터 함수 끝까지 바꿔 두 함수로 만든다. 다음 trk_update는 유지한다.

```c
/* TRK183 only. Retain the original three calibration points.
 * No high-speed feedforward data: hold the 500 CPS baseline above it. */
static int trk_base_milli(unsigned goal)
{
    if (goal >= 500U) return ground_base_milli(500);
    const int lo = goal < 300U ? 0 : (goal < 400U ? 300 : 400);
    const int hi = lo ? lo + 100 : 300;
    const int a = lo ? ground_base_milli(lo) : 0;
    const int b = ground_base_milli(hi);
    return a + ((b-a)*((int)goal-lo) + (hi-lo)/2)/(hi-lo);
}

/* Form the PI sum in 64 bits. Narrow only after the limits apply. */
static int trk_regulate(unsigned i, int cps, unsigned dt)
{
    const track183_plan_t *p=&trk.plan;
    const int64_t err=(int64_t)p->goal[i]-cps;
    const int ff=trk_base_milli(p->goal[i]);
    const int64_t cap=(int64_t)p->cap[i]*1000000;
    const int64_t base=(ff+p->kp*err)*1000;
    if (p->mode=='I') {
        int64_t sum=trk.integral[i]+p->ki*err*dt;
        const int high=p->goal[i]==400 ? 12000000 : 10000000;
        if (sum>high) sum=high;
        if (sum< -10000000) sum= -10000000;
        if (!((err>0 && base+sum>=cap) || (err<0 && base+sum<500000)))
            trk.integral[i]=(int)sum;
    }
    const int64_t command=base+trk.integral[i];
    if (command<500000) return 0;
    if (command>=cap) return (int)p->cap[i];
    return (int)((command+500000)/1000000);
}
```

<a id="esp"></a>

## ESP32 · 시험 화면

[03_Firmware/esp32_wifi_link/main/ui/track183.inc](https://github.com/pr0ved99/TIL/blob/cc2eb395d35dd349bce6ea222e1f91cd03accefb/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc)

### 06 · 조절 폭 이벤트

<details>
<summary>기존 코드 · 309행</summary>

```c
    "check.onchange=el('step').onchange=draw;\n"
```

</details>

**교체 코드**

- **역할** 조절 폭을 선택하는 즉시 버튼의 활성 상태를 다시 계산한다.
- **연결** 체크박스와 두 메뉴는 기존 draw를 호출한다.
- **변경** 상한 근처에서 100 CPS 대신 10 CPS를 선택했을 때 증가 버튼이 즉시 갱신된다. 변경만으로 목표를 보내지 않는다.
- **교체 범위** [track183.inc 기존 309행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L309-L309) 전체. 위 arm.onclick과 아래 stopBtn.onclick은 유지한다.

```c
    "check.onchange=el('step').onchange=el('speedStep').onchange=draw;\n"
```

### 07 · candidate

<details>
<summary>기존 코드 · 207~214행</summary>

```c
    "function candidate(which,delta){\n"
    "  if(!editable())return null;\n"
    "  const step=pwm()?Number(el('step').value):100;\n"
    "  const goal=axes((s,i)=>plan.goal[i]+(plan.dirs[i]!=='X'&&(which===s||which==='both')?delta*step:0));\n"
    "  if(goal.every((v,i)=>v===plan.goal[i]))return null;\n"
    "  if(goal.some((v,i)=>plan.dirs[i]!=='X'&&(pwm()?v<0||v>plan.cap[i]:v<300||v>500)))return null;\n"
    "  return goal;\n"
    "}\n"
```

</details>

**교체 코드**

- **역할** 버튼이나 방향키로 바꿀 다음 좌우 목표를 계산한다.
- **연결** 화면의 draw와 adjust가 호출한다. 다음 유지 명령에서 encode가 바뀐 목표를 보낸다.
- **변경** 속도도 화면에서 선택한 폭을 따른다. 두 축을 함께 바꿀 때 하나라도 범위를 벗어나면 양쪽 모두 기존 값을 유지한다. 이전 목표의 회신을 기다리는 조건도 남긴다.
- **교체 범위** [track183.inc 기존 207~214행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L207-L214) 전체. 아래 adjust는 유지한다.

```c
    "function candidate(which,delta){\n"
    "  if(!editable())return null;\n"
    "  const step=Number(el(pwm()?'step':'speedStep').value);\n"
    "  const goal=axes((s,i)=>plan.goal[i]+(plan.dirs[i]!=='X'&&(which===s||which==='both')?delta*step:0));\n"
    "  if(goal.every((v,i)=>v===plan.goal[i]))return null;\n"
    "  if(goal.some((v,i)=>plan.dirs[i]!=='X'&&(pwm()?v<0||v>plan.cap[i]:v<100||v>8000)))return null;\n"
    "  return goal;\n"
    "}\n"
```

### 08 · readPlan

<details>
<summary>기존 코드 · 162행</summary>

```c
    "    const n=pwm()?val('duty'+s,10):Number(el('speed'+s).value);\n"
```

</details>

**교체 코드**

- **역할** 유효한 입력만 모아 브라우저의 시험 계획을 만든다.
- **연결** 화면 표시, 저장, 불러오기, 준비 버튼에서 공통으로 호출한다.
- **변경** 숫자 입력칸에 이미 쓰는 val로 빈칸·범위·10 CPS 간격을 검사한다. 정지 축은 앞에서 0으로 처리한다.
- **교체 범위** [track183.inc 기존 162행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L162-L162) 전체. readPlan 안에서 n을 정하는 한 줄만 바꾼다.

```c
    "    const n=pwm()?val('duty'+s,10):val('speed'+s);\n"
```

### 09 · encode

<details>
<summary>기존 코드 · 145~150행</summary>

```c
    "function encode(a){\n"
    "  const field=n=>String(n).padStart(3,'0');\n"
    "  const body='T'+a.surface+a.mode+a.dirs+[...a.launch,a.ms,...a.cap,a.kp,a.ki].map(field).join('')+\n"
    "    String(a.seconds).padStart(2,'0')+a.goal.map(field).join('');\n"
    "  return body+crc(body);\n"
    "}\n"
```

</details>

**교체 코드**

- **역할** 화면의 설정을 검사값이 붙은 38자 명령으로 만든다.
- **연결** 첫 요청과 유지 요청, 현재 목표 반영 확인, JSON 변경 이력에 같은 변환을 쓴다.
- **변경** 속도 모드에서만 V를 붙이고 좌우 목표를 각각 10으로 나눈다. 화면과 JSON의 goal은 실제 CPS를 유지한다. 기동값·상한·PWM 목표의 퍼밀 단위는 그대로다.
- **교체 범위** [track183.inc 기존 145~150행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L145-L150) 전체. 앞의 crc와 뒤의 readPlan은 유지한다.

```c
    "function encode(a){\n"
    "  const field=n=>String(n).padStart(3,'0');\n"
    "  const speed=a.mode!=='U';\n"
    "  const targets=a.goal.map(n=>field(speed?n/10:n)).join('');\n"
    "  const body=(speed?'V':'T')+a.surface+a.mode+a.dirs+\n"
    "    [...a.launch,a.ms,...a.cap,a.kp,a.ki].map(field).join('')+\n"
    "    String(a.seconds).padStart(2,'0')+targets;\n"
    "  return body+crc(body);\n"
    "}\n"
```

### 10 · sync

<details>
<summary>기존 코드 · 124~126행</summary>

```c
    "  el('step').disabled=!u;\n"
    "  el('unit').textContent=u?'유지 듀티 요청':'속도 요청 · 100 CPS씩';\n"
    "  el('info').textContent='시간 0은 G 유지 방식. '+(u?'기동 시간 0은 유지 듀티로 바로 시작.':'기동 시간 100~500 ms. 속도 피드백이 없으면 종료.')+' 기동 듀티는 유지 상한과 별도야.';\n"
```

</details>

**교체 코드**

- **역할** 제어 방식에 맞춰 입력칸과 안내 문구를 갱신한다.
- **연결** 제어 방식·방향·설정을 바꾸면 호출하며 아래의 기존 확인란 해제와 draw 호출은 유지한다.
- **변경** PWM 퍼센트포인트와 CPS 조절 폭을 분리한다. 목표 상한과 실측 차단 기준을 한 화면에 표시한다.
- **교체 범위** [track183.inc 기존 124~126행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L124-L126) 전체. sync 안의 세 줄만 바꾼다. 다음 axes 호출은 유지한다.

```c
    "  el('pwmStepLabel').hidden=!u;\n"
    "  el('speedStepLabel').hidden=u;\n"
    "  el('unit').textContent=u?'유지 듀티 요청':'목표 속도';\n"
    "  el('info').textContent=u?\n"
    "    '시간 0은 G 유지 방식. 기동 시간 0은 유지 듀티로 바로 시작. 기동 듀티는 유지 상한과 별도야.':\n"
    "    '목표 100~8,000 CPS · 10 단위. 실측 1,000 CPS에서 종료. 높은 목표는 첫 속도 보정부터 PWM 상한에 닿을 수 있어. 기동 100~500 ms · 피드백 없으면 종료.';\n"
```

### 11 · axes · 목표 입력

<details>
<summary>기존 코드 · 113행</summary>

```c
    "    '<label id=\"speedRow'+s+'\">목표 (CPS)<select id=\"speed'+s+'\"><option>300</option><option selected>400</option><option>500</option></select></label></div>');\n"
```

</details>

**교체 코드**

- **역할** 왼쪽과 오른쪽의 목표 입력칸을 생성한다.
- **연결** 기존 speedL·speedR 식별자를 유지하므로 저장한 300·400·500 설정을 읽을 수 있다.
- **변경** 세 가지 선택지를 숫자 입력으로 바꾼다. 기본 목표는 400 CPS다. 최대값을 기본값으로 넣지 않는다.
- **교체 범위** [track183.inc 기존 113행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L113-L113) 전체. 바로 앞 dutyRow와 아래 meters 코드는 유지한다.

```c
    "    '<label id=\"speedRow'+s+'\">목표 (CPS)<input id=\"speed'+s+'\" type=\"number\" min=\"100\" max=\"8000\" step=\"10\" value=\"400\" required></label></div>');\n"
```

### 12 · PAGE · 조절 폭

<details>
<summary>기존 코드 · 87행</summary>

```c
    "<div class=\"row\"><b id=\"unit\">유지 듀티 요청</b><label>조절 폭　<select id=\"step\"><option value=\"1\">0.1%p</option><option value=\"5\">0.5%p</option><option selected value=\"10\">1%p</option><option value=\"50\">5%p</option></select></label></div>\n"
```

</details>

**교체 코드**

- **역할** 실시간 조절 폭을 고르는 두 메뉴를 만든다.
- **연결** sync가 해당 모드의 메뉴만 보여 주고 candidate가 활성 메뉴의 값을 읽는다.
- **변경** 속도 조절 폭을 10·50·100 CPS로 고를 수 있다. 기존 기본 폭 100 CPS를 유지한다.
- **교체 범위** [track183.inc 기존 87행](https://github.com/pr0ved99/TIL/blob/2e49e32bfb0ac6fc44634bf3b03f035de9a5410c/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L87-L87) 전체. 위 캔버스 범위와 아래 adjust 영역은 그대로 둔다.

```c
    "<div class=\"row\"><b id=\"unit\">유지 듀티 요청</b>\n"
    "<label id=\"pwmStepLabel\">조절 폭　<select id=\"step\"><option value=\"1\">0.1%p</option><option value=\"5\">0.5%p</option><option selected value=\"10\">1%p</option><option value=\"50\">5%p</option></select></label>\n"
    "<label id=\"speedStepLabel\" hidden>조절 폭　<select id=\"speedStep\"><option>10</option><option>50</option><option selected>100</option></select> CPS</label></div>\n"
```

<a id="reader"></a>

## PC 판독기 · 무선 기록 · 참고용

[04_PC_Serial_Control/tools/wifi183.py](../../../04_PC_Serial_Control/tools/wifi183.py)

### 13 · settings

<details>
<summary>기존 코드 · 89~96행</summary>

```python
def settings(plan):
    require(re.fullmatch(r"T[AG][UPI][XFR]{2}[0-9]{29}[A-F0-9]{4}", plan)
            and crc(plan[:34]) == plan[34:], "plan")
    return dict(surface=plan[1], mode=plan[2], directions=plan[3:5],
                launch_pm=[int(plan[5:8]), int(plan[8:11])], boost_ms=int(plan[11:14]),
                cap_pm=[int(plan[14:17]), int(plan[17:20])], kp=int(plan[20:23]),
                ki=int(plan[23:26]), seconds=int(plan[26:28]),
                targets=[int(plan[28:31]), int(plan[31:34])], wire=plan)
```

</details>

**교체 코드**

- **역할** 무선 시험 기록의 명령 원문을 사람이 읽는 설정값으로 변환한다.
- **연결** proof가 호출해 시험 JSON의 esp_result.requested에 기록한다. 보드에 명령을 보내지 않는다.
- **변경** V 형식에서만 10배로 복원한다. wire에는 원문을 남긴다. 예전 T 형식과 기존 PWM 기록은 기존 단위로 읽는다.
- **교체 범위** [wifi183.py 기존 89~96행](../../../04_PC_Serial_Control/tools/wifi183.py#L89-L96) 전체. 아래 proof는 유지한다.

```python
def settings(plan):
    require(re.fullmatch(r"(?:T[AG][UPI]|V[AG][PI])[XFR]{2}[0-9]{29}[A-F0-9]{4}", plan)
            and crc(plan[:34]) == plan[34:], "plan")
    targets = [int(plan[28:31]), int(plan[31:34])]
    if plan[0] == "V":
        require(plan[3:5] != "XX" and all(
            (v == 0 if d == "X" else 10 <= v <= 800)
            for d, v in zip(plan[3:5], targets)), "speed targets")
        targets = [v * 10 for v in targets]
    return dict(surface=plan[1], mode=plan[2], directions=plan[3:5],
                launch_pm=[int(plan[5:8]), int(plan[8:11])], boost_ms=int(plan[11:14]),
                cap_pm=[int(plan[14:17]), int(plan[17:20])], kp=int(plan[20:23]),
                ki=int(plan[23:26]), seconds=int(plan[26:28]),
                targets=targets, wire=plan)
```

<a id="tests"></a>

## PC 검사 · 브라우저와 두 보드 모형 · 참고용

[03_Firmware/tests/track_183/test_track183.py](test_track183.py)

### 14 · test_browser_plan · speed_plan · 속도 경계 검사

<details>
<summary>기존 코드 · 349~350행</summary>

```python
        assert js("encode(plan)")==value(mode='I',surface='A',dirs='XR',goals=(0,400),
                ms=250,launch=(0,120),kp=100,ki=200)
```

</details>

**교체 코드**

- **역할** 브라우저 기본 목표, 전송 형식, 상한과 기존 차단 조건을 PC 모형에서 확인한다.
- **연결** pytest가 로컬 Chrome과 모의 STM32·ESP32, 무선 판독기를 호출한다. 실물 하드웨어를 구동하지 않는다.
- **변경** 기존 시험은 화면이 구형 T 형식으로 P·PI를 전송한다고 가정한다. 새 기대값은 별도 함수로 구성한다. 기존 T 명령 생성기와 기존 제어 시험은 그대로 유지한다.
- **교체 범위** [test_track183.py 기존 349~350행](test_track183.py#L349-L350) 전체. test_browser_plan 마지막 두 줄을 교체한다. 새 함수들은 들여쓰기 없이 시작하며 다음 test_start_and_wake_zero_track은 유지한다.

```python
        assert js("encode(plan)")==speed_plan("I",(0,400),surface="A",dirs="XR")
        js("el('speedR').value=8000;sync()")
        assert js("encode(plan)")==speed_plan("I",(0,8000),surface="A",dirs="XR")
        for n in ("", "90", "105", "8001", "8010"):
            js(f"el('speedR').value='{n}';sync()")
            assert js("plan===null && arm.disabled")


def speed_plan(mode, goals, *, surface="G", dirs="FR", kp=100, ki=200):
    # Generate a V plan independently of the page. Include invalid boundary cases.
    assert all(g % 10 == 0 for g in goals)
    old_frame = value(mode=mode, surface=surface, dirs=dirs, ms=250,
                      goals=tuple(g//10 for g in goals), launch=(120,120),
                      kp=kp, ki=ki if mode=="I" else 0)
    body = "V" + old_frame[1:34]
    return body + f"{binascii.crc_hqx(body.encode(),65535):04X}"


@pytest.mark.parametrize("mode", ["P","I"])
def test_speed_wire_and_limits(boards,mode):
    from wifi183 import settings
    v = speed_plan(mode,(8000,3000),kp=300,ki=500)
    assert settings(v)["targets"] == [8000,3000]
    final = speed_plan(mode,(7900,3010),kp=300,ki=500)
    s,p,w,_ = run(boards,v,motion=(1,2),changes={1300:final})
    assert s["reason"] == "released" and any("V2" in x for x in w)
    assert p[0][1:] == (120,-120)
    assert p[-1][1] == 900 and -900 <= p[-1][2] < 0


@pytest.mark.parametrize("n", [0,90,8010,9990])
def test_speed_reject(boards,n):
    v = speed_plan("I",(n,400))
    assert boards[1](870,"BV,TX1_RUN,b=99,s=1,q=1,k=1,v="+v) == ["WS 0"]


@pytest.mark.parametrize("step,why", [(5,"speed"),(4,"distance"),(0,"feedback")])
def test_speed_guard(boards,step,why):
    v = speed_plan("I",(8000,8000))
    s,p,w,row = run(boards,v,motion=(step,step),stop=3800)
    assert p and "reason="+why+"," in row, (s,row)
```

## PC 검증 결과

저장된 펌웨어 소스와 PC 코드로 아래 두 검사 파일을 실행해 **127건이 통과했다.** 최초 교체안에 무선 JSON의 단위 복원과 잘못된 설정 거부 10건, 모의 보드에서 JSON까지 목표 전달 1건, 동작 중 형식 변경 및 큰 폭 변경 거부 2건을 추가했다. [무선 판독기 검사](../../../04_PC_Serial_Control/tests/test_monitor_wifi183.py)에서 구형과 신형을 함께 확인한다.

아래 표는 최초 교체안을 임시 사본에서 검증한 결과다. 실물 보드 빌드, 설치, 구동은 포함하지 않는다.

| 확인 항목 | 결과 |
|---|---|
| 원본 TRK183·Wi-Fi 검사 | 105건 통과 |
| 교체 후 같은 두 검사 파일 | 기존 기대값을 새 형식에 맞추고 9건을 추가해 114건 통과 |
| 임시 추가 검사 | 5건 통과. 저장·복원과 조절, 구형과 신형의 단위 구분 및 혼용 거부, 350·450 CPS, V 형식 PWM 거부, 큰 폭 변경 거부 |
| 수치 경계 | 100~8,000 CPS의 791개 목표를 양축으로 복원했다. Kp 0.300, Ki 0.500, 120 ms 조건에서 실측 1~999 CPS를 대입한 790,209회 계산에 미정의 동작 진단이 없었고 결과가 0~900‰에 들었다. |
| 보호 | PC 모형에서 기존 speed·distance·feedback 차단과 90% 상한을 확인했다. 기존 통신 단절·비상정지·정지 회신 검사도 통과했다. |

프로젝트 폴더 기준으로 두 검사 파일을 함께 실행하는 명령은 아래와 같다. 임시 추가 검사와 수치 경계 검사는 이 명령에 포함되지 않는다.

```bash
python3 -B -m pytest -q 03_Firmware/tests/track_183/test_track183.py 04_PC_Serial_Control/tests/test_monitor_wifi183.py
```

8,000 CPS 경계는 PC 모형으로 확인한다. 보드별 실행 시간, 실제 속도 응답, 부하별 기본 듀티와 PI 게인 검증은 남아 있다.
