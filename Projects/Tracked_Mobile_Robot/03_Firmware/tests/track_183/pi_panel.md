# TRK183 · PI 설정창 교체 코드

**적용 완료** · `bbd2afe4` · [실제 화면·정지 상태 대조](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_panel_idle/README.md)

**교체 이력** · 2026-12-29 · 원본 `979366f3` · [기존 화면](README.md) · [카펫 13번 기록](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/pi_handoff.md)

PI를 선택하고 궤도 방향을 정한 뒤 **PI 설정 · 미리보기**를 연다. 예시 속도를 바꿔도 구동 명령은 전송되지 않는다. **시험 설정에 적용**은 다음 시험의 설정만 바꾼다. 취소와 Esc는 변경을 버린다.

![13번의 좌우 속도를 입력해 첫 보정 출력을 비교한 PC 화면](pi_panel.png)

## 변경 이유

[자동 FF 표](../../shared/ground_pi.def)는 목표 500 CPS 이상에서 9%를 사용한다. 13번에서 기동 듀티를 15%로 줘도 첫 보정값은 좌 +7.0%와 우 −8.8%였다. 유지 상한을 90%로 높여도 기본 출력은 그대로였다. 그래서 기본 출력과 속도 오차를 보정하는 두 이득을 궤도별로 나눴다.

| 설정창 항목 | 바꿀 수 있는 값 | 계산에서 하는 일 |
|---|---|---|
| 목표 속도 | 좌우 100~8,000 CPS, 10 단위 | 후진도 양수로 입력하고 방향은 따로 선택한다. |
| 기동 듀티와 시간 | 좌우 0.1~90%, 공통 100~500 ms | 속도 보정 전의 출력이다. 유지 상한과 독립이다. |
| 유지 상한 | 좌우 0.1~90% | 기동 이후 각 축의 최대 출력이다. |
| 기본 출력 FF | 좌우 자동 또는 0%부터 유지 상한까지, 0.1%p 단위 | 자동은 목표 속도에 따라 기존 표를 사용한다. 고정값은 목표가 바뀌어도 유지한다. |
| 비례 이득 Kp | 좌우 0~0.300 ‰/CPS, 0.001 단위 | 현재 오차에 곱한다. 100 CPS 느릴 때 0.100이면 +1%p다. |
| 적분 이득 Ki | 좌우 0~0.500 ‰/(CPS·s), 0.001 단위 | 누적 오차에 적용한다. 100 CPS 느릴 때 0.200이면 100 ms당 +0.2%p다. |
| 적분 한계 | 공통 감소폭과 증가폭을 각각 0~90%p, 0.1%p 단위로 설정 | 감소폭 2와 증가폭 3은 −2~+3%p다. 자동은 −1~+1%p이며 목표 400 CPS인 축은 +1.2%p까지다. 좌우 누적값은 따로 계산한다. |

**계산 예시**　왼쪽은 목표 500에서 방향 기준 속도 670을 빼면 −170 CPS다. 이전 적분이 0이고 표본 간격이 100 ms일 때 9 − 1.7 − 0.34 = 6.96%가 되어 +7.0%를 낸다. 후진 중인 오른쪽은 예시 칸에 520을 넣으면 9 − 0.2 − 0.04 = 8.76%가 되어 −8.8%를 낸다. 같은 표본에서 FF만 각각 15%로 바꾸면 +13.0%와 −14.8%다. 이 비교는 주어진 속도에 대한 첫 출력 계산이다. 실제 속도 변화, 정지 원인, 적절한 FF는 추가 실측이 필요하다.

실물 계산은 기존 100~120 ms 유효 표본 간격을 쓴다. 출력이 상한에 닿거나 하한 아래로 더 내려가는 방향이면 그 표본의 적분 갱신을 보류한다. [기존 정지 조건](https://github.com/pr0ved99/TIL/blob/bbd2afe4f0ecfcdb557bf84f7695e56895be4f1b/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/ground179.inc#L128-L181), 키 해제, S0, 통신 및 전압 감시를 유지한다. 명령 방향 속도가 0 이하이거나 계산이 0.05% 미만이면 양쪽 출력을 종료한다. **실측 1,000 CPS 또는 순변위 2,100카운트 도달 시 종료한다.** 8,000 CPS와 90%는 입력 한계다. 과전류·과열 자동 차단은 없다.

## 입력 순서

| 순서 | 파일과 범위 |
|---|---|
| [01~03](#shared) | 공용 `shared/track183.h` 한 번만 수정 |
| [04](#stm) | STM32 `Core/Src/track183.inc` |
| [05](#new) | ESP32 `main/ui/pi183.inc` 새 파일 한 개 |
| [06~11](#esp) | ESP32 `main/ui/track183.inc` |

각 파일의 **뒤쪽부터** 번호순으로 진행한다. 기존 코드 접기를 열어 원본이 맞는지 확인하고 그 아래 교체 코드 전체를 넣는다. ESP32 화면은 C 문자열의 따옴표와 `\n`까지 그대로 쓴다. 05는 `PAGE` 안에서 이어지는 조각이라 변수 선언과 끝 세미콜론을 붙이지 않는다. 두 보드의 기존 TRK183 빌드 설정은 유지한다.

**전송 원칙**　기존 T·V는 유지한다. 확장 PI만 W와 V3를 쓴다. [회신 길이](../../shared/link44.h#L36-L54)를 유지하도록 명령 38자 중 6~28번째 23자에 좌우별 기동·상한·FF 5자와 이득 3자씩, 공통 감소폭 2자와 증가폭 2자, 기동 시간·시험 시간 3자를 담는다. 목표 6자리와 CRC 4자리 위치는 같다. 구형 펌웨어는 V3를 거절한다. 준비 이후에는 설정창을 잠그고 기존 ±와 ↑·↓로 목표 속도만 조절한다.

<a id="shared"></a>

## 공용 헤더

### 01 · trk_tag · trk_tag_valid

<details>
<summary>기존 코드 · 90~101행</summary>

```c
    const char version = t->text[0]=='V' ? '2' : '1';
    snprintf(tag,15,"T183%.4sV%c%.4s",t->text+1,version,t->text+TRK_BODY);
}

static inline bool trk_tag_valid(const char *tag)
{
    return strlen(tag)==14 && !memcmp(tag,"T183",4) &&
        (tag[4]=='A'||tag[4]=='G') && (tag[5]=='U'||tag[5]=='P'||tag[5]=='I') &&
        (tag[6]=='F'||tag[6]=='R'||tag[6]=='X') && (tag[7]=='F'||tag[7]=='R'||tag[7]=='X') &&
        (tag[6]!='X'||tag[7]!='X') &&
        (!memcmp(tag+8,"V1",2) || (tag[5]!='U' && !memcmp(tag+8,"V2",2))) &&
        strspn(tag+10,"0123456789ABCDEF")==4;
```

</details>

- **역할**　출력을 요청하기 전에 시험의 종류와 원본 검사값을 선택 식별자에 묶는다.
- **연결**　ESP32에서 만든 식별자를 STM32가 선택과 첫 계획 수신 때 대조한다.
- **변경**　기존 V2로는 새 필드의 유무를 알 수 없다. W에만 V3를 배정해 PI에서만 통과시킨다. 구형 보드는 V3를 받아들이지 않는다. 실행 중 목표 외 변경을 막는 trk_change_ok는 유지한다.
- **교체 범위**　[shared/track183.h 원본 90~101행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L90-L101) 전체를 아래 코드로 교체한다. 다음 줄의 `}`부터는 유지한다.

```c
    const char version = t->text[0]=='W' ? '3' : t->text[0]=='V' ? '2' : '1';
    snprintf(tag,15,"T183%.4sV%c%.4s",t->text+1,version,t->text+TRK_BODY);
}

static inline bool trk_tag_valid(const char *tag)
{
    return strlen(tag)==14 && !memcmp(tag,"T183",4) &&
        (tag[4]=='A'||tag[4]=='G') && (tag[5]=='U'||tag[5]=='P'||tag[5]=='I') &&
        (tag[6]=='F'||tag[6]=='R'||tag[6]=='X') && (tag[7]=='F'||tag[7]=='R'||tag[7]=='X') &&
        (tag[6]!='X'||tag[7]!='X') &&
        (!memcmp(tag+8,"V1",2) || (tag[5]!='U' && !memcmp(tag+8,"V2",2)) ||
         (tag[5]=='I' && !memcmp(tag+8,"V3",2))) &&
        strspn(tag+10,"0123456789ABCDEF")==4;
```

### 02 · trk_pi_fields · trk_decode

<details>
<summary>기존 코드 · 38~59행</summary>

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
```

</details>

- **역할**　38자 명령의 형식, 검사값과 수치 범위를 확인하고 완전한 계획만 돌려준다.
- **연결**　ESP32의 TX1_RUN·TX1_HOLD와 STM32의 trk_keep가 같은 검사를 거친다. 뒤에 남기는 목표·방향·상한 검사가 세 형식 모두에 적용된다.
- **변경**　회신은 128바이트 버퍼 중 126바이트를 쓴다. 길이를 늘리면 회신이 잘릴 수 있다. W는 기존 고정 영역 23자리만 다시 배치한다. 직접 입력한 FF가 그 축 유지 상한을 넘거나 정지 축에 값이 있으면 거절한다. 기존 T와 V의 단위를 그대로 둔다.
- **교체 범위**　[shared/track183.h 원본 38~59행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L38-L59) 전체를 아래 코드로 교체한다. 다음 줄의 `t.goal[i]=trk_num(s+28+i*3);`부터는 유지한다.

```c
/* Each group has at most 30 bits. Reject every non-alphabet byte. */
static inline bool trk_pi_fields(const char *s, track183_plan_t *t)
{
    static const char alphabet[] =
        "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_";
    const unsigned widths[] = {5,3,5,3,2,2,3};
    unsigned group[7]={0};
    unsigned pos=5;
    for (unsigned g=0; g<7; ++g) {
        for (unsigned j=0; j<widths[g]; ++j) {
            const char c=s[pos++];
            const char *p=strchr(alphabet,c);
            if (!c || !p) return false;
            group[g]=(group[g]<<6) | (unsigned)(p-alphabet);
        }
    }
    for (unsigned i=0; i<2; ++i) {
        const unsigned drive=group[2*i], gains=group[2*i+1];
        t->launch[i]=drive>>20;
        t->cap[i]=(drive>>10)&1023U;
        t->ff_pm[i]=drive&1023U;
        t->axis_kp[i]=gains>>9;
        t->axis_ki[i]=gains&511U;
        if (t->axis_kp[i]>300 || t->axis_ki[i]>500 ||
            (t->ff_pm[i]!=TRK_AUTO && t->ff_pm[i]>t->cap[i]) ||
            (s[3+i]=='X' && (drive || gains))) return false;
    }
    t->i_minus_pm=group[4];
    t->i_plus_pm=group[5];
    t->boost_ms=group[6]>>6;
    t->seconds=group[6]&63U;
    return (group[4]==TRK_AUTO && group[5]==TRK_AUTO) ||
           (group[4]<=TRK_MAX && group[5]<=TRK_MAX);
}

static inline bool trk_decode(const char *s, size_t n, track183_plan_t *out)
{
    if (n!=TRK_LEN || (s[1]!='A' && s[1]!='G') ||
        (s[2]!='U' && s[2]!='P' && s[2]!='I')) return false;
    const bool custom=s[0]=='W', scaled=custom || s[0]=='V';
    if ((!scaled && s[0]!='T') || (scaled && s[2]=='U') || (custom && s[2]!='I'))
        return false;
    for (unsigned i=custom ? TRK_PREFIX : 5U; i<TRK_BODY; ++i)
        if (s[i]<'0' || s[i]>'9') return false;
    char crc[5];
    snprintf(crc, sizeof crc, "%04X", trk_crc(s, TRK_BODY));
    if (memcmp(s+TRK_BODY, crc, 4)) return false;
    track183_plan_t t = {.mode=s[2]};
    if (custom) {
        if (!trk_pi_fields(s,&t)) return false;
    } else {
        t.boost_ms=trk_num(s+11);
        t.kp=trk_num(s+20);
        t.ki=trk_num(s+23);
        t.seconds=10U*(s[26]-'0')+(s[27]-'0');
        for (unsigned i=0; i<2; ++i) {
            t.launch[i]=trk_num(s+5+i*3);
            t.cap[i]=trk_num(s+14+i*3);
        }
    }
    if (t.seconds > 60 || t.boost_ms > 500 || t.kp > 300 || t.ki > 500 ||
        (t.mode != 'I' && t.ki) || (t.mode == 'U' && t.kp) ||
        (t.mode != 'U' && t.boost_ms < 100)) return false;
    for (unsigned i=0; i<2; ++i) {
        char d=s[3+i];
        if (d!='X' && d!='F' && d!='R') return false;
        t.sign[i] = d=='X' ? 0 : d=='F' ? 1 : -1;
```

### 03 · track183_plan_t

<details>
<summary>기존 코드 · 9~20행</summary>

```c
/* One exact decimal representation on WebSocket and UART. The session tag
 * binds the first command. Only the last two targets may change while held.
 * T, surface, mode, L/R direction, launch L/R, boost ms, cap L/R, Kp/Ki,
 * time s, targets L/R, CRC16. No separators inside the action. */
enum { TRK_PREFIX = 28, TRK_BODY = 34, TRK_LEN = 38, TRK_MAX = 900 };
_Static_assert(MOTOR_OUTPUT_MAX_DUTY_PERMILLE == TRK_MAX, "TRK183 cap");
typedef struct {
    char text[TRK_LEN + 1];
    char mode;
    int sign[2];
    unsigned launch[2], boost_ms, cap[2], kp, ki, seconds, goal[2];
} track183_plan_t;
```

</details>

- **역할**　두 보드가 한 번의 시험에 쓸 계획을 같은 단위로 보관한다.
- **연결**　ESP32와 STM32가 같은 헤더를 포함한다. trk_decode가 채우고 STM32에서 trk_regulate가 읽는다.
- **변경**　기존에는 좌우가 kp와 ki를 공유했다. 좌우 FF와 이득, 공통 음·양 적분 한계를 더한다. 0은 실제 0으로 쓰고 1023은 자동 선택으로 구분한다.
- **교체 범위**　[shared/track183.h 원본 9~20행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/shared/track183.h#L9-L20) 전체를 아래 코드로 교체한다. 양옆의 기존 코드는 유지한다.

```c
/* T and V retain decimal fields. W carries packed PI options in bytes 5..27.
 * The 38-byte length, mutable target pair and CRC position stay fixed. */
enum { TRK_PREFIX = 28, TRK_BODY = 34, TRK_LEN = 38, TRK_MAX = 900,
       TRK_AUTO = 1023 };
_Static_assert(MOTOR_OUTPUT_MAX_DUTY_PERMILLE == TRK_MAX, "TRK183 cap");
typedef struct {
    char text[TRK_LEN + 1];
    char mode;
    int sign[2];
    unsigned launch[2], boost_ms, cap[2], kp, ki, seconds, goal[2];
    unsigned ff_pm[2], axis_kp[2], axis_ki[2], i_minus_pm, i_plus_pm;
} track183_plan_t;
```

<a id="stm"></a>

## STM32 유지 출력 계산

### 04 · trk_regulate

<details>
<summary>기존 코드 · 57~76행</summary>

```c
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

</details>

- **역할**　기동 뒤 유효한 속도 표본마다 해당 궤도의 유지 듀티 크기를 계산한다.
- **연결**　trk_update가 명령 방향 속도와 실제 표본 간격을 넘긴다. 반환된 퍼밀에 방향 부호를 붙이고 기존 출력 검사로 넘긴다.
- **변경**　13번은 같은 500 CPS에서도 첫 오차가 좌 −170과 우 −20으로 달랐다. 축별 FF와 이득으로 이를 따로 조절한다. 합산은 64비트로 하고 적분은 설정한 한계 안에 둔다. 출력이 포화되는 방향의 적분 보류, 낮은 출력 종료, 유지 상한과 구형 계산은 그대로 둔다.
- **교체 범위**　[stm32_uart_mvp/Core/Src/track183.inc 원본 57~76행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/track183.inc#L57-L76) 전체를 아래 코드로 교체한다. 양옆의 기존 코드는 유지한다.

```c
static int trk_regulate(unsigned i, int cps, unsigned dt)
{
    const track183_plan_t *p=&trk.plan;
    const bool custom=p->text[0]=='W';
    const int64_t err=(int64_t)p->goal[i]-cps;
    const int ff=custom && p->ff_pm[i]!=TRK_AUTO
        ? (int)p->ff_pm[i]*1000 : trk_base_milli(p->goal[i]);
    const unsigned kp=custom ? p->axis_kp[i] : p->kp;
    const unsigned ki=custom ? p->axis_ki[i] : p->ki;
    const int64_t cap=(int64_t)p->cap[i]*1000000;
    const int64_t base=(ff+kp*err)*1000;
    if (p->mode=='I') {
        int64_t sum=trk.integral[i]+ki*err*dt;
        const bool limits=custom && p->i_minus_pm!=TRK_AUTO;
        const int high=limits ? (int)p->i_plus_pm*1000000 :
            (p->goal[i]==400 ? 12000000 : 10000000);
        const int low=limits ? -(int)p->i_minus_pm*1000000 : -10000000;
        if (sum>high) sum=high;
        if (sum<low) sum=low;
        if (!((err>0 && base+sum>=cap) || (err<0 && base+sum<500000)))
            trk.integral[i]=(int)sum;
    }
    const int64_t command=base+trk.integral[i];
    if (command<500000) return 0;
    if (command>=cap) return (int)p->cap[i];
    return (int)((command+500000)/1000000);
}
```

<a id="new"></a>

## ESP32 설정창 추가

### 05 · PI 설정창 · piOpen · piPreview · piDraft · piBody

**기존 코드**　새 파일이다. [기존 화면의 입력 목록 바로 다음](https://github.com/pr0ved99/TIL/blob/bbd2afe4f0ecfcdb557bf84f7695e56895be4f1b/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L119-L122)에 10번에서 포함한다.

- **역할**　설정창을 만들고 궤도별 초안, 첫 보정값, 저장할 값, 23자리 전송 필드를 관리한다.
- **연결**　track183.inc의 PAGE 안에서 불린다. piOpen은 본 화면에서 초안을 읽고 piPreview는 첫 계산만 보여준다. 적용하면 piDraft가 확정한 값만 본 화면으로 돌아간다. piBody가 설정을 묶어 encode에 돌려준다.
- **변경**　기존에는 공통 Kp·Ki만 조절할 수 있고 자동 FF와 적분 한계가 보이지 않았다. 예시 속도는 계산 전용이다. 취소와 Esc는 초안을 버린다. 기존 제어값으로 복원하면 FF와 적분은 자동, Kp 0.1, Ki 0.2다. 목표·기동·유지 상한은 보존한다.
- **교체 범위**　[기존 화면 파일과 같은 폴더](https://github.com/pr0ved99/TIL/blob/bbd2afe4f0ecfcdb557bf84f7695e56895be4f1b/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L119-L122)에 `pi183.inc`를 만든다. 새 파일 1행부터 아래 전체를 넣고 기존 화면 파일은 이 단계에서 유지한다.

```c
    "// All dialog inputs are a draft. Only Apply changes the next plan.\n"
    "let tuning=null;\n"
    "const piBox=document.createElement('dialog');\n"
    "piBox.id='piBox';\n"
    "piBox.setAttribute('aria-labelledby','piTitle');\n"
    "piBox.innerHTML=`\n"
    "<style>\n"
    "#piBox{width:min(960px,96vw);max-width:none;max-height:94dvh;padding:0;border:0;border-radius:16px;color:#192f46;box-shadow:0 20px 70px #102b4250}\n"
    "#piBox::backdrop{background:#0d243eb0}\n"
    "#piBox h2{font-size:22px;letter-spacing:-.7px}\n"
    "#piBox h3{margin:0;font-size:15px}\n"
    "#piBox input,#piBox select{padding:6px 8px;font-size:14px;width:100%;margin:0}\n"
    "#piBox label{font-weight:600}\n"
    "#piBox .picore{display:grid;grid-template-columns:1.28fr 1fr;align-items:start;gap:22px;padding:18px 22px}\n"
    "#piBox .pitable{display:grid;grid-template-columns:1.22fr 1fr 1fr;gap:10px;align-items:center}\n"
    "#piBox .pirule{grid-column:1/-1;height:1px;background:#dfe8ee}\n"
    "#piBox .piedge{padding:15px 22px}\n"
    "#piBox .pihead{border-bottom:1px solid #e3eaf0;outline:none}\n"
    "#piBox #piBoost{display:inline-block;width:76px;margin-left:7px}\n"
    "#piBox .pifoot{border-top:1px solid #e3eaf0;background:#f7f9fc;position:sticky;bottom:0;z-index:1}\n"
    "#piApply,#piOpen{background:#006d62;border-color:#006d62;color:white;padding:8px 15px}\n"
    "#piApply:disabled{opacity:.45}\n"
    "#piBox .picol{border-radius:7px;padding:7px 10px;background:#e1f5f0;color:#006a5d}\n"
    "#piBox .picol.r{background:#eaf0ff;color:#3558ab}\n"
    "#piBox .piforecast{padding:17px;border-radius:12px;background:#132b40;color:white}\n"
    "#piBox .piforecast small,#piBox .piforecast label{color:#c7d8e6}\n"
    "#piBox .piforecast .row{gap:7px}\n"
    "#piBox .piread{padding:12px 0 9px;border-bottom:1px solid #ffffff30;margin-bottom:10px}\n"
    "#piBox .piread b{font-size:22px;color:#69e6ce}\n"
    "#piBox #piOutR b{color:#b3c9ff}\n"
    "#piBox .pieq{font-size:15px;margin:5px 0;font-weight:600}\n"
    "#piBox .piforecast input{margin:5px 0;color:white;background:#203e58;border-color:#547089}\n"
    "#piBox .piforecast button{background:transparent;color:#dcf4ff;padding:5px 9px;border-color:#59758a;font-size:12px}\n"
    "#piBox .piexplain{font-size:13px;color:#425c73;line-height:1.65;margin:12px 0 0}\n"
    "#piBox .pilimits{margin:12px 0 4px;padding-top:12px;border-top:1px solid #dfe8ee}\n"
    "#piBox .pilimits select{width:auto;font-size:13px}\n"
    "#piBox .piwarn{flex:1;min-width:110px;color:#95501b;font-size:13px}\n"
    "#piBox .pisub{display:block;font-size:12px;font-weight:400;color:#567083}\n"
    "#piBox .pisubrow{margin-top:10px}\n"
    "#piBox [disabled]{opacity:.64}\n"
    "#piSummary{flex:1;min-width:160px;white-space:pre-line}\n"
    "@media(max-width:760px){\n"
    " #piBox .picore{grid-template-columns:minmax(0,1fr);gap:16px;padding:14px}\n"
    " #piBox .pitable{gap:7px;grid-template-columns:1.15fr 1fr 1fr}\n"
    " #piBox .piedge{padding:12px 14px} #piBox .picol{padding:7px 3px;font-size:12px}\n"
    " #piBox .pifoot{position:static}\n"
    " #piBox .piwarn{flex-basis:100%}\n"
    " #piBox input,#piBox select{padding:6px 3px}\n"
    "}\n"
    "</style>\n"
    "<div class=\"row piedge pihead\" tabindex=\"-1\" autofocus>\n"
    "  <div><strong>TRK183　/　속도 제어</strong><h2 id=\"piTitle\">PI 설정</h2></div>\n"
    "  <div class=\"row\"><label>공통 기동 시간 (ms)<input id=\"piBoost\" type=\"number\" required min=\"100\" max=\"500\" step=\"1\" title=\"100 ~ 500 ms\"></label>\n"
    "    <button id=\"piReset\">PI 기본값 복원</button></div>\n"
    "</div>\n"
    "<div class=\"picore\">\n"
    "  <div>\n"
    "    <div class=\"pitable\" id=\"piTable\"></div>\n"
    "    <div class=\"row pilimits\"><h3>적분 보정 한계 · 양쪽 공통</h3>\n"
    "      <select aria-label=\"적분 보정 한계\" id=\"piLimit\"><option value=\"auto\">기존 한계</option><option value=\"manual\">직접 지정</option></select></div>\n"
    "    <small id=\"piAuto\">−1 ~ +1%p · 목표가 400 CPS인 축만 +1.2%p까지</small>\n"
    "    <div class=\"axes\" id=\"piBounds\">\n"
    "      <label>최대 감소폭 (%p)<input id=\"piMinus\" type=\"number\" step=\".1\" min=\"0\" max=\"90\" required></label>\n"
    "      <label>최대 증가폭 (%p)<input id=\"piPlus\" type=\"number\" step=\".1\" min=\"0\" max=\"90\" required></label>\n"
    "    </div>\n"
    "    <small class=\"piexplain\">FF는 오차를 보정하기 전의 기본 듀티야. 자동은 기존 표를 따르고 500 CPS 이상은 9%야. 직접 지정하면 목표 속도를 바꿔도 FF는 고정돼.</small>\n"
    "  </div>\n"
    "  <div>\n"
    "    <div class=\"piforecast\">\n"
    "      <div class=\"row\"><h3>첫 보정 미리보기</h3><button id=\"piMatch\">목표와 같게</button></div>\n"
    "      <small>계산 전용 · 표본 간격 100 ms · 이전 적분 0</small>\n"
    "      <div class=\"axes pisubrow\" id=\"piSample\"></div>\n"
    "      <small style=\"margin-top:7px\">후진도 양수로 입력해. 0은 피드백 없음으로 계산해.</small>\n"
    "      <div class=\"piread\" id=\"piOutL\"></div><div class=\"piread\" id=\"piOutR\"></div>\n"
    "      <small id=\"piNote\">FF + 비례 보정 + 적분 보정 → 방향을 적용한 PWM</small>\n"
    "    </div>\n"
    "    <p class=\"piexplain\"><b>Kp</b>는 지금의 속도 오차에, <b>Ki</b>는 누적 오차에 반응해. 100 CPS 느릴 때 Kp 0.1은 +1%p, Ki 0.2는 100 ms당 +0.2%p를 더해. 출력이 상한에 닿는 방향의 적분은 보류해.</p>\n"
    "  </div>\n"
    "</div>\n"
    "<div class=\"row piedge pifoot\"><div id=\"piWarn\" role=\"status\" class=\"piwarn\"></div>\n"
    "<button id=\"piCancel\">취소</button><button id=\"piApply\">시험 설정에 적용</button></div>`;\n"
    "document.body.append(piBox);\n"
    "const piFields=[\n"
    "  ['Target','목표 속도','CPS',100,8000,10],\n"
    "  ['Launch','기동 듀티','%',.1,90,.1],\n"
    "  ['Cap','유지 상한','%',.1,90,.1],\n"
    "  ['Base','기본 출력 FF','기준 선택'],\n"
    "  ['Fixed','고정 FF','%',0,90,.1],\n"
    "  ['P','비례 이득 Kp','‰ / CPS',0,.3,.001],\n"
    "  ['I','적분 이득 Ki','‰ / (CPS·s)',0,.5,.001]\n"
    "];\n"
    "function piNumber(id,label,min,max,step){\n"
    "  return '<input required type=\"number\" title=\"'+min+' ~ '+max+' · 간격 '+step+'\" id=\"pi'+id+'\" aria-label=\"'+label+'\" min=\"'+min+'\" max=\"'+max+'\" step=\"'+step+'\">';\n"
    "}\n"
    "el('piTable').innerHTML='<h3>궤도별 설정</h3><b id=\"piHeadL\" class=\"picol\"></b><b id=\"piHeadR\" class=\"picol r\"></b>'+\n"
    "  piFields.map(([id,label,unit,min,max,step])=>\n"
    "    (id==='Base'?'<div class=\"pirule\"></div>':'')+'<label for=\"pi'+id+'L\">'+label+'<span class=\"pisub\">'+unit+'</span></label>'+\n"
    "    axes((s,i)=>id==='Base'?'<select aria-label=\"'+names[i]+' FF 선택\" id=\"piBase'+s+'\"><option value=\"auto\">자동</option><option value=\"fixed\">직접 지정</option></select>':\n"
    "      piNumber(id+s,names[i]+' '+label,min,max,step)).join('')).join('');\n"
    "el('piSample').innerHTML=axes((s,i)=>'<label>'+names[i]+' 예시 CPS'+piNumber('Cps'+s,names[i]+' 예시 CPS',0,999,1)+'</label>').join('');\n"
    "function piValid(t){\n"
    "  const fit=(x,max)=>Number.isInteger(x)&&x>=0&&x<=max;\n"
    "  return t===null||!!(t&&Array.isArray(t.kp)&&t.kp.length===2&&t.kp.every(x=>fit(x,300))&&\n"
    "    Array.isArray(t.ki)&&t.ki.length===2&&t.ki.every(x=>fit(x,500))&&\n"
    "    Array.isArray(t.ff)&&t.ff.length===2&&t.ff.every(x=>x===null||fit(x,900))&&\n"
    "    ((t.minus===null&&t.plus===null)||(fit(t.minus,900)&&fit(t.plus,900))));\n"
    "}\n"
    "function piLabel(){\n"
    "  const show=mode()==='I';\n"
    "  el('piBar').hidden=!show;\n"
    "  for(const id of ['kp','ki'])el(id).parentNode.hidden=show&&!!tuning;\n"
    "  if(!show)return;\n"
    "  const t=tuning;\n"
    "  el('piSummary').textContent=t?axes((s,i)=>names[i]+' · '+(dir(s)==='X'?'정지':\n"
    "    'FF '+(t.ff[i]===null?'자동':percent(t.ff[i]))+'　Kp '+t.kp[i]/1000+'　Ki '+t.ki[i]/1000)).join('\\n')+\n"
    "    (t.minus===null?'':'\\n적분 −'+t.minus/10+' ~ +'+t.plus/10+'%p'):'기존 FF 표 · 공통 이득 · 기존 적분 한계';\n"
    "}\n"
    "function piOpen(){\n"
    "  if(mode()!=='I'||el('setup').disabled||piBox.open)return;\n"
    "  check.checked=false;\n"
    "  el('piBoost').value=el('boost').value;\n"
    "  axes((s,i)=>{\n"
    "    const off=dir(s)==='X';\n"
    "    el('piHead'+s).textContent=names[i]+' · '+el('dir'+s).selectedOptions[0].textContent;\n"
    "    for(const [id] of piFields)el('pi'+id+s).disabled=off;\n"
    "    el('piCps'+s).disabled=off;\n"
    "    for(const [dest,from] of [['Target','speed'],['Cps','speed'],['Launch','launch'],['Cap','cap']])\n"
    "      el('pi'+dest+s).value=el(from+s).value;\n"
    "    if(+el('piCps'+s).value>999)el('piCps'+s).value='';\n"
    "    el('piP'+s).valueAsNumber=tuning?tuning.kp[i]/1000:el('kp').valueAsNumber;\n"
    "    el('piI'+s).valueAsNumber=tuning?tuning.ki[i]/1000:el('ki').valueAsNumber;\n"
    "    const ff=tuning?.ff[i];\n"
    "    el('piBase'+s).value=ff==null?'auto':'fixed';\n"
    "    el('piFixed'+s).value=ff==null?'':ff/10;\n"
    "  });\n"
    "  el('piLimit').value=tuning?.minus==null?'auto':'manual';\n"
    "  el('piMinus').value=(tuning?.minus??10)/10;\n"
    "  el('piPlus').value=(tuning?.plus??10)/10;\n"
    "  piBox.showModal();piBox.scrollTop=0;piPreview();draw();\n"
    "}\n"
    "function piTableFF(n){\n"
    "  if(n>=500)return 90000;\n"
    "  const [x,y,a,b]=n<300?[0,300,0,68349]:n<400?[300,400,68349,79098]:[400,500,79098,90000];\n"
    "  return a+Math.floor(((b-a)*(n-x)+(y-x)/2)/(y-x));\n"
    "}\n"
    "function piDraft(){\n"
    "  const val=(key,k=1)=>{\n"
    "    const a=el('pi'+key);\n"
    "    if(!a.value||!a.validity.valid){\n"
    "      const name=a.getAttribute('aria-label')||a.parentNode.firstChild.textContent;\n"
    "      throw Error(name+' · '+a.min+' ~ '+a.max+' 범위, '+(a.step||1)+' 단위');\n"
    "    }\n"
    "    return Math.round(a.valueAsNumber*k);\n"
    "  };\n"
    "  if(axes(dir).join('')==='XX')throw Error('시험 설정에서 먼저 궤도 방향을 선택해 줘.');\n"
    "  const auto=el('piLimit').value==='auto';\n"
    "  const t={kp:[],ki:[],ff:[],minus:auto?null:val('Minus',10),plus:auto?null:val('Plus',10)};\n"
    "  const data=axes((s,i)=>{\n"
    "    const off=dir(s)==='X';\n"
    "    t.kp.push(off?100:val('P'+s,1000));t.ki.push(off?200:val('I'+s,1000));\n"
    "    t.ff.push(off||el('piBase'+s).value==='auto'?null:val('Fixed'+s,10));\n"
    "    if(off)return null;\n"
    "    const goal=val('Target'+s),launch=val('Launch'+s,10),cap=val('Cap'+s,10);\n"
    "    if(t.ff[i]!==null&&t.ff[i]>cap)throw Error(names[i]+' 고정 FF가 유지 상한을 넘어.');\n"
    "    return {goal,launch,cap};\n"
    "  });\n"
    "  if(!piValid(t))throw Error('PI 설정 오류');\n"
    "  return {t,data,ms:val('Boost')};\n"
    "}\n"
    "function piPreview(){\n"
    "  const auto=el('piLimit').value==='auto';\n"
    "  el('piNote').textContent='FF (%) + 비례 (%p) + 적분 (%p) → 방향 적용';\n"
    "  el('piBounds').hidden=auto;el('piAuto').hidden=!auto;\n"
    "  axes(s=>{\n"
    "    const fixed=el('piFixed'+s);\n"
    "    fixed.disabled=dir(s)==='X'||el('piBase'+s).value==='auto';\n"
    "    const target=el('piTarget'+s);\n"
    "    fixed.placeholder=dir(s)==='X'?'—':!fixed.disabled?'0 ~ 상한':target.validity.valid?(piTableFF(+target.value)/10000).toFixed(2)+'%':'자동';\n"
    "    if(fixed.disabled)fixed.value='';\n"
    "    el('piOut'+s).textContent='—';\n"
    "  });\n"
    "  const warn=el('piWarn');\n"
    "  el('piApply').disabled=true;\n"
    "  let d;\n"
    "  try{d=piDraft()}catch(e){warn.textContent=e.message;return}\n"
    "  const {t,data}=d;\n"
    "  el('piMatch').disabled=data.some(x=>x&&x.goal>=1000);\n"
    "  warn.textContent=data.some(x=>x&&x.goal>=1000)?'실측 1,000 CPS 도달 시 양쪽 종료':'적용은 다음 시험 설정만 바꿔.';\n"
    "  el('piApply').disabled=false;\n"
    "  const sign=v=>v<0?'−':'+';\n"
    "  const term=v=>sign(v)+' '+Number((Math.abs(v)/1e7).toFixed(4));\n"
    "  let trip=false;\n"
    "  if(axes(s=>dir(s)!=='X'&&!el('piCps'+s).validity.valid).some(Boolean)){\n"
    "    el('piNote').textContent='예시 속도에 0~999 사이 정수를 입력해 줘.';\n"
    "    return;\n"
    "  }\n"
    "  const results=axes((s,i)=>{\n"
    "    const a=data[i], out=el('piOut'+s), label=el('piHead'+s).textContent;\n"
    "    if(!a){out.textContent=label;return}\n"
    "    const v=el('piCps'+s);\n"
    "    const e=a.goal-v.valueAsNumber;\n"
    "    const ff=t.ff[i]===null?piTableFF(a.goal)*1000:t.ff[i]*1e6;\n"
    "    const p=t.kp[i]*e*1000,cap=a.cap*1e6;\n"
    "    const hi=(t.plus ?? (a.goal===400?12:10))*1e6,lo=-(t.minus??10)*1e6;\n"
    "    let j=Math.max(lo,Math.min(hi,t.ki[i]*e*100));\n"
    "    const freeze=(e>0&&ff+p+j>=cap)||(e<0&&ff+p+j<500000);\n"
    "    if(freeze)j=0;\n"
    "    const raw=ff+p+j, pm=Math.min(a.cap,Math.floor((raw+5e5)/1e6));\n"
    "    const stop=!v.valueAsNumber?'피드백 없음':raw<5e5?'출력 하한 미달':'';\n"
    "    trip=trip||!!stop;\n"
    "    const info=stop||('오차 '+e+' CPS'+(freeze?' · 적분 보류':j!==t.ki[i]*e*100?' · 적분 제한':'')+(raw>=cap?' · 상한 적용':''));\n"
    "    return {out,label,info,pm,eq:!v.valueAsNumber?'계산 전 종료':ff/1e7+' '+term(p)+' '+term(j)};\n"
    "  });\n"
    "  results.forEach((r,i)=>{\n"
    "    if(!r)return;\n"
    "    const value=trip?'정지':(dir(sides[i])==='R'?'−':'+')+percent(r.pm);\n"
    "    r.out.innerHTML='<div class=\"row\"><span>'+r.label+'</span><b>'+value+'</b></div><div class=\"pieq\">'+r.eq+'</div><small>'+r.info+'</small>';\n"
    "  });\n"
    "  el('piNote').textContent=trip?'한쪽이라도 종료 조건이면 양쪽 모두 정지해.':'FF (%) + 비례 (%p) + 적분 (%p) → 방향 적용';\n"
    "}\n"
    "piBox.oninput=piPreview;\n"
    "el('piOpen').onclick=piOpen;\n"
    "el('piMatch').onclick=()=>{axes(s=>el('piCps'+s).value=el('piTarget'+s).value);piPreview()};\n"
    "el('piReset').onclick=()=>{\n"
    "  axes(s=>{el('piP'+s).value=.1;el('piI'+s).value=.2;el('piBase'+s).value='auto'});\n"
    "  el('piLimit').value='auto';piPreview();\n"
    "};\n"
    "el('piCancel').onclick=()=>piBox.close();\n"
    "el('piApply').onclick=()=>{\n"
    "  if(!piBox.open||mode()!=='I'||el('setup').disabled)return;\n"
    "  const {t,data,ms}=piDraft();\n"
    "  el('boost').value=ms;\n"
    "  axes((s,i)=>{\n"
    "    if(!data[i])return;\n"
    "    el('speed'+s).value=data[i].goal;\n"
    "    el('launch'+s).value=data[i].launch/10;\n"
    "    el('cap'+s).value=data[i].cap/10;\n"
    "  });\n"
    "  tuning=t;\n"
    "  if(t.minus===null&&t.ff.every(x=>x===null)&&t.kp[0]===t.kp[1]&&t.ki[0]===t.ki[1]){\n"
    "    el('kp').value=t.kp[0]/1000;el('ki').value=t.ki[0]/1000;tuning=null;\n"
    "  }\n"
    "  piBox.close();sync();\n"
    "};\n"
    "function piBody(a){\n"
    "  const alphabet='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_';\n"
    "  const pack=(v,n)=>{\n"
    "    let text='';\n"
    "    while(n--){text=alphabet[v%64]+text;v=Math.floor(v/64)}\n"
    "    return text;\n"
    "  };\n"
    "  const t=a.pi;\n"
    "  return 'W'+a.surface+'I'+a.dirs+axes((s,i)=>a.dirs[i]==='X'?'00000000':\n"
    "    pack((a.launch[i]*1024+a.cap[i])*1024+(t.ff[i]??1023),5)+pack(t.kp[i]*512+t.ki[i],3)).join('')+\n"
    "    pack(t.minus??1023,2)+pack(t.plus??1023,2)+pack(a.ms*64+a.seconds,3);\n"
    "}\n"
```

<a id="esp"></a>

## ESP32 기존 페이지 연결

### 06 · draw

<details>
<summary>기존 코드 · 240행</summary>

```c
    "  arm.disabled=!(idle&&ready()&&valid&&check.checked&&!pressed);\n"
```

</details>

- **역할**　통신과 계획, 확인란 상태에 따라 준비 버튼을 제어한다.
- **연결**　입력 변경과 상태 수신 때마다 준비 가능 여부를 다시 계산한다.
- **변경**　설정창에서 계산 중에는 준비를 잠근다. 적용하면 기존 sync가 확인란을 초기화한다.
- **교체 범위**　[esp32_wifi_link/main/ui/track183.inc 원본 240행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L240-L240) 전체를 아래 코드로 교체한다. 다음 줄의 `"  stopBtn.disabled=done||ending||idle;\n"`부터는 유지한다.

```c
    "  arm.disabled=!(idle&&!piBox.open&&ready()&&valid&&check.checked&&!pressed);\n"
```

### 07 · load.onclick

<details>
<summary>기존 코드 · 195~196행</summary>

```c
    "    for(const a of inputs)if(typeof data[a.id]==='string')a.value=data[a.id];\n"
    "    sync();readPlan();el('preset').textContent='설정 불러오기 완료 · 환경과 방향을 다시 확인해 줘.';\n"
```

</details>

- **역할**　브라우저의 저장된 설정 한 세트를 다시 읽는다.
- **연결**　기존 저장 버튼이 남긴 TRK183 키에서 읽어 sync와 readPlan으로 연결한다.
- **변경**　이전 양식에는 tuning이 없다. 이 경우 기존 이득과 자동 FF로 되돌린다. 손상된 확장 설정은 불러오기 전에 거절한다.
- **교체 범위**　[esp32_wifi_link/main/ui/track183.inc 원본 195~196행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L195-L196) 전체를 아래 코드로 교체한다. 다음 줄의 `"  }catch(e){el('preset').textContent=e.message}\n"`부터는 유지한다.

```c
    "    const next=data.tuning===undefined?null:data.tuning;\n"
    "    if(!piValid(next))throw Error('저장된 PI 설정을 확인해 줘.');\n"
    "    tuning=next;\n"
    "    for(const a of inputs)if(typeof data[a.id]==='string')a.value=data[a.id];\n"
    "    sync();readPlan();el('preset').textContent='설정 불러오기 완료 · 환경과 방향을 다시 확인해 줘.';\n"
```

### 08 · readPlan

<details>
<summary>기존 코드 · 176~178행</summary>

```c
    "  return {surface:el('surface').value,mode:mode(),dirs,goal,cap,ms,seconds:val('seconds'),\n"
    "    launch:axes(s=>ms&&dir(s)!=='X'?val('launch'+s,10):0),\n"
    "    kp:pwm()?0:val('kp',1000),ki:mode()==='I'?val('ki',1000):0};\n"
```

</details>

- **역할**　화면의 모든 실제 요청값을 검증해 계획을 만든다.
- **연결**　draw가 준비 가능 여부를 확인하고 arm.onclick이 준비 직전 다시 읽는다.
- **변경**　기본 PI는 그대로 V를 사용한다. 별도 이득이나 FF·적분을 지정하면 pi를 포함한다. 설정창을 닫은 뒤 메인 화면에서 유지 상한을 낮췄을 때도 FF 초과를 막는다.
- **교체 범위**　[esp32_wifi_link/main/ui/track183.inc 원본 176~178행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L176-L178) 전체를 아래 코드로 교체한다. 다음 줄의 `"}\n"`부터는 유지한다.

```c
    "  const base={surface:el('surface').value,mode:mode(),dirs,goal,cap,ms,seconds:val('seconds'),\n"
    "    launch:axes(s=>ms&&dir(s)!=='X'?val('launch'+s,10):0)};\n"
    "  if(mode()==='I'&&tuning){\n"
    "    if(!piValid(tuning)||tuning.ff.some((v,i)=>dirs[i]!=='X'&&v!==null&&v>cap[i]))\n"
    "      throw Error('PI 설정과 축별 유지 상한을 확인해 줘.');\n"
    "    return {...base,pi:tuning};\n"
    "  }\n"
    "  return {...base,kp:pwm()?0:val('kp',1000),ki:mode()==='I'?val('ki',1000):0};\n"
```

### 09 · encode

<details>
<summary>기존 코드 · 154~156행</summary>

```c
    "  const body=(speed?'V':'T')+a.surface+a.mode+a.dirs+\n"
    "    [...a.launch,a.ms,...a.cap,a.kp,a.ki].map(field).join('')+\n"
    "    String(a.seconds).padStart(2,'0')+targets;\n"
```

</details>

- **역할**　계획을 통신 문자열로 만들고 기존 CRC를 덧붙인다.
- **연결**　시작·유지 요청과 화면의 설정 회신 비교에서 모두 사용한다.
- **변경**　확장 PI일 때만 W의 28자리 접두부를 만든다. 목표 6자리와 CRC 4자리는 기존 위치이므로 운전 중 목표만 변경할 수 있다.
- **교체 범위**　[esp32_wifi_link/main/ui/track183.inc 원본 154~156행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L154-L156) 전체를 아래 코드로 교체한다. 다음 줄의 `"  return body+crc(body);\n"`부터는 유지한다.

```c
    "  const body=a.pi?piBody(a)+targets:\n"
    "    (speed?'V':'T')+a.surface+a.mode+a.dirs+\n"
    "    [...a.launch,a.ms,...a.cap,a.kp,a.ki].map(field).join('')+\n"
    "    String(a.seconds).padStart(2,'0')+targets;\n"
```

### 10 · PAGE · settings · sync

<details>
<summary>기존 코드 · 121~122행</summary>

```c
    "const settings=()=>Object.fromEntries(inputs.map(a=>[a.id,a.value]));\n"
    "function sync(){\n"
```

</details>

- **역할**　설정창을 연결하고 화면과 저장 데이터를 동기화한다.
- **연결**　inputs 배열을 만든 직후 포함한다. settings는 설정 저장과 시험 JSON에서 사용하고 sync는 입력 변경마다 호출한다.
- **변경**　기존 폼 입력과 별도인 tuning을 같이 기록한다. 예시 속도는 저장하지 않는다. 확장 PI를 쓰면 혼동을 막기 위해 공통 이득 두 칸을 감춘다.
- **교체 범위**　[esp32_wifi_link/main/ui/track183.inc 원본 121~122행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L121-L122) 전체를 아래 코드로 교체한다. 다음 줄의 `"  const u=pwm(), kick=+el('boost').value>0;\n"`부터는 유지한다.

```c
#include "pi183.inc"
    "const settings=()=>({...Object.fromEntries(inputs.map(a=>[a.id,a.value])),tuning});\n"
    "function sync(){\n"
    "  piLabel();\n"
```

### 11 · PAGE · 시험 설정

<details>
<summary>기존 코드 · 77행</summary>

```c
    "<small id=\"info\"></small>\n"
```

</details>

- **역할**　PI 제어 전용 버튼과 현재 설정 요약을 배치한다.
- **연결**　setup 안에 있어 준비 중에는 다른 설정과 함께 잠긴다. sync가 표시를 갱신한다.
- **변경**　기존 안내 문구 위에 버튼을 둔다. PI를 선택했을 때만 보이게 하고 오른쪽의 종료 버튼은 옮기지 않는다.
- **교체 범위**　[esp32_wifi_link/main/ui/track183.inc 원본 77행](https://github.com/pr0ved99/TIL/blob/979366f3fe4e14a916ec14c3589a3eea3478ddef/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L77-L77) 전체를 아래 코드로 교체한다. 양옆의 기존 코드는 유지한다.

```c
    "<div class=\"row\" id=\"piBar\" hidden><button type=\"button\" id=\"piOpen\" aria-haspopup=\"dialog\">PI 설정 · 미리보기</button><small id=\"piSummary\"></small></div>\n"
    "<small id=\"info\"></small>\n"
```

## 확인 기준

PC 판독기와 검사는 이미 반영했다. 사용자가 입력할 파일은 위 네 개로 끝난다. [브라우저와 두 보드 모의 검사](test_pi_panel.py)에서 고정 FF 0과 자동을 구분하고, 상한 초과·잘못된 형식·구동 중 이득 변경은 거부해야 한다. [PC 판독기](../../../04_PC_Serial_Control/tools/wifi183.py)는 좌우 이득을 `axis_kp`와 `axis_ki`에 화면 값의 1,000배로 기록한다. `ff_pm`과 `i_bounds_pm`은 0.1%p 단위이며 자동은 `null`이다.

원본 복사본에 교체 코드 11개를 넣고 검사용 파일 4개와 바이트 단위로 대조했다. PC 검사 189건이 통과했다. 13번의 첫 출력과 그다음 두 출력, 화면 입력, 취소·복원·저장, 기존 T·V와 확장 W 명령, 정지 회신을 확인했다. 이후 사용자가 입력한 네 파일에서도 189건이 통과했다. 사용자 빌드·설치 후 수신 화면과 정지 상태를 대조했다. [고정 FF 15% 카펫 실측](../../../assets/logs/sensor_design/2026-12-29_sensor_link_183/pi_fixed15_right/README.md)에서 처음 기동값과 다른 PWM 표본은 좌 +17.3%·우 −17.8%였다. 당시 속도는 좌 310·우 270 CPS로 위 미리보기 예시와 달랐다.
