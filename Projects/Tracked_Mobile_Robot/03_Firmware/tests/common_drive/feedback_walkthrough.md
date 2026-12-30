# DV1 회신 코드 한 줄씩 읽기

**[⑤ 회신 복원](#회신-복원) · [⑥ 요청 대조](#요청-대조) · [⑧ 회신 기록](#회신-기록)**

한 줄의 C 코드 아래에 그 줄의 문법과 실행 결과를 적었다. 빈 줄만 생략했다. ⑤·⑥·⑧ 모두 저장한 헤더의 행 번호를 쓴다. 읽기용이므로 아래 해설은 입력할 필요가 없다.

**실행 순서로 읽을 때**는 ⑧ 23행에서 시작한다. ⑤ 39행으로 들어가 `f`를 채우고, ⑧ 28행에서 ⑥ 20행으로 들어가 판정한다. 마지막에 ⑧ 31~37행으로 돌아와 기록을 남긴다. [⑦·⑨의 시간 계산도 한 줄씩 보기](set_walkthrough.md).

**똑같은 정지 보고가 두 번 오면 어떻게 될까?** 두 줄 모두 문법이 맞으므로 ⑤는 두 번 다 읽는다. ⑥은 이전에 받은 회신 번호를 보고 두 번째 줄을 무시한다. ⑧은 첫 번째 줄을 받았을 때만 기록을 바꾼다. 이 차이를 알면 각 함수의 반환형을 이해하기 쉽다.

| 순서 | 묻는 내용 | 반환값 | 바뀌는 변수 |
|---|---|---|---|
| ⑤ `drive_decode_feedback()` | 한 줄에서 유효한 값을 읽을 수 있나? | `bool` | 성공하면 호출자가 준 `*out`에 이번 회신을 넣는다. |
| ⑥ `drive_match_feedback()` | 지금 기다리던 답인가, 이전 요청의 상태 변화인가? | `drive_feedback_match_t` | 입력을 읽고 판정만 돌려준다. |
| ⑧ `drive_receive_feedback()` | 그 판정으로 무엇을 기억해야 하나? | ⑥과 같은 타입 | `history`를 갱신한다. 읽기 실패도 `IGNORE`로 처리한다. |

## 1. 취소 한 번에 왜 두 줄이 올까?

ROS 2가 사용 중인 세션에서 ESP32가 STM32에 취소를 요청한다. 아래는 [PC 예시](check_feedback_history.py)의 요청과 회신이다. 각 줄은 LF로 끝난다.

```text
END,DV1,R,0000000B,00000016,00000001,00000067,CANCEL,10E7
FEEDBACK,DV1,R,0000000B,00000016,00000001,00000067,A,10E7,00000005,00000002,00000001,OUTPUT_OFF,CANCEL,B62D
FEEDBACK,DV1,R,0000000B,00000016,00000001,00000067,E,10E7,00000006,00000002,00000001,STOPPED,CANCEL,9121
```

- `A` 5번은 취소 요청에 대한 직접 회신이다. STM32가 출력을 껐다고 보고한다. 궤도는 관성으로 움직일 수 있다.
- `E` 6번은 같은 요청에 관한 후속 알림이다. STM32가 정지 판정을 마쳤다고 보고한다. ESP32가 두 번째 취소 요청을 보낸 적은 없다.
- 두 줄 모두 가운데 `10E7`은 원래 **요청**의 CRC다. 맨 끝 `B62D`와 `9121`은 각 **회신**의 CRC이므로 서로 다르다. ⑤에서 회신 자체를 검사하고, ⑥에서 요청 번호와 요청 CRC를 대조한다.

## 회신 복원

### 헤더를 읽는 조건

[drive_feedback_rx.h 1~6행](../../shared/drive_feedback_rx.h#L1-L6)

- **1행**　`#ifndef TMR_DRIVE_FEEDBACK_RX_H`\
  이 파일을 처음 읽는지 확인한다. `TMR_DRIVE_FEEDBACK_RX_H`가 이미 정의돼 있으면 80행까지 건너뛴다.

- **2행**　`#define TMR_DRIVE_FEEDBACK_RX_H`\
  방금 검사한 이름을 정의한다. 다른 헤더가 이 파일을 다시 포함해도 함수가 중복 정의되지 않는다.

- **4행**　`#include "drive_set_rx.h"`\
  SET 수신 헤더를 포함한다. 44행의 공통 형식 검사와 52행에서 쓰는 8자리 숫자 읽기 함수를 가져온다.

- **6행**　`#if TMR_TRACK183_ENABLED`\
  전처리할 때 `TMR_TRACK183_ENABLED`가 0이면 79행까지 제외한다. 컴파일 전에 결정되므로 실행 중에는 이 조건을 검사하지 않는다.

### drive_rx_label · 후보 한 단어와 비교

[drive_feedback_rx.h 8~12행](../../shared/drive_feedback_rx.h#L8-L12)

- **8행**　`/* Only name is NULL-terminated. The UART input has an explicit length. */`\
  원문 조각 `p`는 길이 `n`으로 읽으며 후보 이름 `name`에만 끝 문자 `'\0'`이 있다는 주석이다. 이 문맥에서 끝 문자의 이름은 `NUL`이고, `NULL`은 주소가 없다는 뜻이다.

- **9행**　`static inline bool drive_rx_label(const char *p, size_t n, const char *name)`\
  `drive_rx_label`은 두 이름이 같은지 `bool`로 돌려준다. `p`는 원문 시작 주소, `size_t n`은 비교할 바이트 수, `name`은 후보 문자열이다. `const char *`로 받은 문자는 이 포인터를 통해 바꾸지 않는다. `static`은 이 C 파일 안에서 쓰는 함수를 뜻하고 `inline`은 컴파일러가 호출 자리에 코드를 펼칠 수 있게 한다.

- **10행**　`{`\
  함수 본문을 연다. 예를 들어 `p`가 `CANCEL,9121`의 C를 가리키고 `n`이 6일 때를 보자.

- **11행**　`return name && strlen(name) == n && memcmp(p, name, n) == 0;`\
  `&&`는 왼쪽부터 평가하다 거짓이면 멈춘다. `name`이 유효해야 `strlen(name)`을 호출하고 길이가 6이어야 `memcmp`로 6바이트만 비교한다. `memcmp`가 0을 돌려주면 같으므로 전체 결과는 `true`다. 뒤의 쉼표와 CRC는 비교하지 않는다.

- **12행**　`}`\
  `drive_rx_label`의 끝이다. 결과는 24행 또는 30행의 조건식으로 돌아간다.

### drive_rx_feedback_labels · 쉼표로 나누기

[drive_feedback_rx.h 14~20행](../../shared/drive_feedback_rx.h#L14-L20)

- **14행**　`/* The state depends on both target numbers and the end reason. */`\
  상태 단어가 허용되는지 판단할 때 접수 순번·적용 순번·종료 사유를 함께 본다는 주석이다.

- **15행**　`static inline bool drive_rx_feedback_labels(const char *p, size_t n, drive_feedback_t *r)`\
  `drive_rx_feedback_labels`는 `p`부터 `n`바이트 안의 상태와 사유를 읽는다. `r`은 결과를 써 넣을 보고 구조체의 주소다. 호출자가 먼저 넣어 둔 접수·적용 순번도 이 주소로 읽는다.

- **16행**　`{`\
  두 단어를 읽는 함수 본문을 시작한다. 예시에서는 `p`가 `OUTPUT_OFF,CANCEL`의 첫 O를 가리키고 `n`은 17이다.

- **17행**　`const char *comma = memchr(p, ',', n);`\
  `memchr`가 17바이트 안에서 첫 쉼표를 찾아 그 주소를 돌려준다. `comma`는 쉼표가 있는 위치를 기억한다.

- **18행**　`if (!comma) return false;`\
  `!comma`는 쉼표를 찾지 못했다는 뜻이다. 그러면 즉시 실패하므로 다음 줄에서 잘못된 주소끼리 빼지 않는다.

- **19행**　`const size_t state_len = (size_t)(comma - p);`\
  `comma - p`는 시작부터 쉼표 직전까지의 문자 수다. `char` 하나가 1바이트이므로 `OUTPUT_OFF`의 길이 10을 얻는다. `(size_t)`는 결과를 길이 타입으로 변환한다.

- **20행**　`const size_t reason_len = n - state_len - 1U;`\
  전체 17에서 앞 단어 10과 쉼표 1을 빼서 `CANCEL`의 길이 6을 얻는다. `1U`의 U는 부호 없는 정수라는 표시다.

### 종료 사유부터 찾기

[drive_feedback_rx.h 22~26행](../../shared/drive_feedback_rx.h#L22-L26)

- **22행**　`for (unsigned i = DRIVE_END_NONE; i <= DRIVE_END_FAULT; ++i) {`\
  `i`를 첫 종료 사유 `NONE`부터 마지막 `FAULT`까지 1씩 올린다. 현재 enum이 중간에 빈 번호 없이 선언돼 있으므로 차례로 후보를 만들 수 있다.

- **23행**　`const drive_end_reason_t reason = (drive_end_reason_t)i;`\
  정수 `i`를 `drive_end_reason_t`로 변환해 이번 반복의 `reason`에 담는다. 예를 들어 `i == 2`일 때 후보는 `DRIVE_END_CANCEL`이다.

- **24행**　`if (!drive_rx_label(comma + 1, reason_len, drive_feedback_reason_name(reason)))`\
  `comma + 1`은 C의 주소다. 후보 enum을 문자열로 바꾼 뒤 뒤쪽 6바이트와 비교한다. 앞의 `!` 때문에 이름이 다를 때 다음 줄로 간다.

- **25행**　`continue;`\
  `continue`는 이번 후보의 나머지 처리를 건너뛰고 22행에서 `i`를 늘린다. `NONE`과 `RELEASE`는 여기서 지나간다.

- **26행**　`r->end_reason = reason;`\
  `CANCEL`이 맞았으므로 `r`이 가리키는 보고의 `end_reason`에 그 enum 값을 쓴다. 이 값은 30행에서 상태를 검사할 때 필요하다.

### 상태와 순번이 함께 맞는지 확인

[drive_feedback_rx.h 27~36행](../../shared/drive_feedback_rx.h#L27-L36)

- **27행**　`for (unsigned j = DRIVE_REPLY_NONE; j <= DRIVE_REPLY_STOPPED; ++j)`\
  이제 안쪽 반복문이다. `j`로 `NONE`부터 `STOPPED`까지 각각의 상태를 시도한다. 바깥쪽 `i`는 여전히 `CANCEL`을 가리키는 값 2다.

- **28행**　`{`\
  `j`가 바뀔 때마다 29~31행을 실행한다.

- **29행**　`r->state = (drive_reply_state_t)j;`\
  `j`를 상태 enum으로 변환해서 `r->state`에 잠시 넣는다. 아직 정답이 확정된 시점은 아니다.

- **30행**　`if (drive_rx_label(p, state_len, drive_feedback_state_name(r)))`\
  `drive_feedback_state_name(r)`이 현재 순번과 사유에서 허용되는 상태 이름을 돌려준다. 허용되지 않으면 `NULL`을 주므로 11행에서 비교를 멈춘다. 허용되면 앞의 10바이트와 대조한다.

- **31행**　`return true;`\
  `j == 3`에서 `OUTPUT_OFF`가 일치하면 성공이다. `return`은 안쪽과 바깥쪽 반복을 모두 끝내고 71행의 호출 위치로 돌아간다.

- **32행**　`}`\
  이름이 달랐다면 안쪽 반복 본문이 끝난다. 27행으로 가서 다음 상태를 시도한다.

- **33행**　`return false;`\
  종료 사유는 찾았지만 상태 후보가 모두 틀렸다. 예를 들어 접수 2·적용 1에서 `APPLIED,CANCEL`을 받으면 이 경로로 실패한다.

- **34행**　`}`\
  바깥쪽 종료 사유 반복의 닫는 괄호다. 일치하지 않은 사유는 25행에서 다음 후보로 넘어간다.

- **35행**　`return false;`\
  모든 사유를 시도해도 일치하지 않으면 실패한다. 예를 들어 `CANXEL`은 여기까지 온다.

- **36행**　`}`\
  두 단어를 읽는 함수가 끝난다. 실패 과정에서 임시 보고가 바뀌었더라도 75행의 복사가 실행되지 않으면 호출자 결과에는 남지 않는다.

### drive_decode_feedback · 한 줄 검사

[drive_feedback_rx.h 38~46행](../../shared/drive_feedback_rx.h#L38-L46)

- **38행**　`/* Decode only. The caller matches the outstanding request and reply order. */`\
  이 함수가 한 줄을 해석하고, 요청과의 대조는 호출자가 따로 수행한다는 주석이다.

- **39행**　`static inline bool drive_decode_feedback(const char *wire, size_t len,`\
  `drive_decode_feedback`의 반환형은 `bool`이다. `wire`는 받은 한 줄의 첫 바이트 주소이고 `len`은 마지막 줄바꿈 LF까지 포함한 실제 바이트 수다.

- **40행**　`drive_feedback_frame_t *out)`\
  세 번째 인자인 `out`은 성공한 회신을 써 줄 주소다. ⑧에서 `&f`를 주므로 여기서 `*out`은 ⑧의 변수 `f`다.

- **41행**　`{`\
  회신 한 줄을 읽는 함수 본문을 연다. ⑧의 23행에서 이곳으로 들어온다.

- **42행**　`enum { STATE_AT = 85 };`\
  이름 없는 enum으로 함수 안에서 쓸 상수 `STATE_AT`을 85로 정한다. 첫 문자가 0번이므로 85번은 86번째 바이트, 예시의 `OUTPUT_OFF` 첫 O다.

- **43행**　`if (!out) return false;`\
  결과를 쓸 주소가 없으면 읽기를 시작하지 않고 `false`를 반환한다.

- **44행**　`const drive_rx_frame_t frame = drive_check_frame(wire, len);`\
  `drive_check_frame`에 원문과 길이를 준다. 길이·LF·구분자 수·주체 문자·회신 CRC 등을 검사한 뒤 종류와 본문 길이를 `frame`에 담는다. `body_len`은 끝의 쉼표·CRC·LF를 뺀 길이다.

- **45행**　`if (frame.kind != DRIVE_RX_FEEDBACK || frame.body_len <= STATE_AT)`\
  `||`는 하나라도 참이면 전체가 참이다. 회신 종류가 아니거나, 본문이 85바이트 이하여서 상태의 첫 바이트가 없으면 46행으로 간다.

- **46행**　`return false;`\
  공통 검사 실패를 호출자에게 알린다. 아직 `*out`에는 아무것도 쓰지 않았다.

### 임시 구조체와 포인터

[drive_feedback_rx.h 48~51행](../../shared/drive_feedback_rx.h#L48-L51)

- **48행**　`drive_feedback_frame_t next = {0};`\
  이번 한 줄을 조립할 임시 구조체 `next`를 만든다. `{0}`은 첫 멤버부터 나머지 멤버까지 0으로 초기화한다.

- **49행**　`drive_feedback_t *r = &next.report;`\
  `&next.report`는 `next` 안에 들어 있는 보고의 주소다. `drive_feedback_t *r`은 그 주소를 보관하는 포인터다. 뒤에서 `r->state`를 쓰면 `next.report.state`가 바뀐다.

- **50행**　`drive_session_id_t *id = &r->session;`\
  `r->session`의 주소를 `id`에 담는다. `id->owner`, `r->session.owner`, `next.report.session.owner`는 모두 같은 멤버다.

- **51행**　`id->owner = wire[13] == 'B' ? DRIVE_OWNER_BROWSER : DRIVE_OWNER_ROS2;`\
  `조건 ? 값1 : 값2`에서 13번 바이트가 `'B'`면 브라우저를, 그 외에는 ROS 2를 선택한다. 44행에서 `B`와 `R`만 허용했으므로 예시의 `R`은 `DRIVE_OWNER_ROS2`가 된다.

### 세션과 요청 번호

[drive_feedback_rx.h 52~56행](../../shared/drive_feedback_rx.h#L52-L56)

- **52행**　`if (!drive_rx_number(wire + 15, &id->esp_boot) ||`\
  `wire + 15`에서 16진수 여덟 자리 `0000000B`를 읽어 `&id->esp_boot`가 가리키는 곳에 11을 쓴다. 숫자 0이나 잘못된 쉼표도 실패다. `!`가 실패를 참으로 바꾼다.

- **53행**　`!drive_rx_number(wire + 24, &id->stm_boot) ||`\
  앞줄이 성공했을 때만 24번부터 `00000016`을 읽어 STM32 기동 번호 22를 쓴다. 16진수 16은 10진수 22다.

- **54행**　`!drive_rx_number(wire + 33, &id->session_id) ||`\
  33번부터 `00000001`을 읽어 이번 세션 번호 1을 넣는다. 같은 보드가 다시 시작한 주행을 구분할 때 쓴다.

- **55행**　`!drive_rx_number(wire + 42, &next.request_tx))`\
  42번부터 `00000067`을 읽어 요청 전송 번호 103을 `next.request_tx`에 넣는다. `next`는 구조체 변수이므로 점을 쓴다.

- **56행**　`return false;`\
  52~55행 중 처음 실패한 곳에서 나머지 검사를 건너뛰고 이 줄로 온다. 지금까지 읽은 일부 숫자도 밖으로 복사하지 않는다.

### A와 E 구분 및 요청 CRC

[drive_feedback_rx.h 58~66행](../../shared/drive_feedback_rx.h#L58-L66)

- **58행**　`next.kind = wire[51];`\
  51번의 문자 한 개를 `kind`에 넣는다. 첫 회신에서는 `'A'`, 후속 알림에서는 `'E'`다.

- **59행**　`if ((next.kind != 'A' && next.kind != 'E') || wire[52] != ',' || wire[57] != ',')`\
  괄호 안은 문자가 A도 E도 아닐 때 참이다. 52번과 57번에 요청 CRC 앞뒤의 쉼표가 있는지도 확인한다.

- **60행**　`return false;`\
  종류나 구분자가 틀리면 실패한다. 다음 줄에서 요청 CRC를 복사하지 않는다.

- **62행**　`char padded[8] = {'0', '0', '0', '0'};`\
  여덟 칸짜리 문자 배열을 만든다. 앞 네 칸은 숫자 문자 `'0'`으로 채우고 나머지 네 칸은 초기화 규칙에 따라 값 0으로 채운다. 다음 행에서 뒤 네 칸을 덮어쓴다.

- **63행**　`memcpy(padded + 4, wire + 53, 4);`\
  53번부터 네 글자 `10E7`을 `padded[4]`부터 붙여 `000010E7`을 만든다. 여덟 자리를 읽는 기존 함수를 쓰기 위해서다. 별도 끝 문자는 붙이지 않는다.

- **64행**　`uint32_t crc;`\
  여덟 자리 숫자 읽기 함수가 값을 써 줄 32비트 부호 없는 정수 `crc`를 선언한다.

- **65행**　`if (!link44_hex(padded, &crc)) return false;`\
  `link44_hex`가 여덟 문자를 숫자로 바꿔 `crc`에 쓴다. 잘못된 문자가 있으면 이 줄에서 실패한다.

- **66행**　`next.request_crc = (uint16_t)crc;`\
  앞을 0으로 채운 덕분에 16비트 안에 들어간다. `0x10E7`을 요청 CRC로 저장한다. 44행에서 검사한 이 회신 자체의 CRC는 `B62D`다.

### 회신 번호와 접수·적용 순번

[drive_feedback_rx.h 68~73행](../../shared/drive_feedback_rx.h#L68-L73)

- **68행**　`if (!drive_rx_number(wire + 58, &next.reply_seq) ||`\
  58번부터 회신 번호 5를 읽는다. 요청 번호 103에 대해 돌아온 답이 이 세션의 다섯 번째 회신이라는 뜻이다.

- **69행**　`!link44_hex(wire + 67, &r->accepted_seq) || wire[75] != ',' ||`\
  67번부터 접수 순번 2를 읽고 75번의 쉼표를 확인한다. 목표를 받은 적이 없으면 0도 가능해서 0을 거부하는 `drive_rx_number` 대신 `link44_hex`를 쓴다.

- **70행**　`!link44_hex(wire + 76, &r->applied_seq) || wire[84] != ',' ||`\
  76번부터 적용 순번 1을 읽고 84번의 쉼표를 확인한다. 목표 2를 받았지만 실제 계산에 쓴 마지막 목표는 1이다.

- **71행**　`!drive_rx_feedback_labels(wire + STATE_AT, frame.body_len - STATE_AT, r) ||`\
  85번부터 본문 끝까지의 17바이트와 `r`을 15행 함수에 넘긴다. 성공하면 `next.report`에 `OUTPUT_OFF`와 `CANCEL`이 들어 있다.

- **72행**　`(r->state == DRIVE_REPLY_NONE && next.kind != 'A'))`\
  상태가 `NONE`이면 종류가 직접 회신 `A`여야 한다. 후속 알림 `E`가 `NONE`이라고 오면 거부한다.

- **73행**　`return false;`\
  68~72행에서 하나라도 실패한 경우다. 이 경로에서도 `*out`은 그대로다.

### 완성한 결과 복사

[drive_feedback_rx.h 75~80행](../../shared/drive_feedback_rx.h#L75-L80)

- **75행**　`*out = next;`\
  모든 검사를 통과했다. `*out = next`는 임시 구조체의 멤버 값을 ⑧의 `f`에 복사한다. 지역 변수 `next`의 주소가 밖으로 넘어가지 않는다.

- **76행**　`return true;`\
  `true`를 반환한다. ⑧의 `!drive_decode_feedback(...)`는 거짓이 되므로 실패 처리 24행을 지나 26행으로 진행한다.

- **77행**　`}`\
  함수가 끝난다. `next`와 포인터 변수 `r`, `id`의 수명은 끝나지만 복사한 `f`는 호출자에게 남는다.

- **79행**　`#endif`\
  6행의 기능 선택 조건을 닫는다.

- **80행**　`#endif`\
  1행의 중복 포함 방지 조건을 닫는다.

## 요청 대조

### 헤더를 읽는 조건

[drive_feedback_match.h 1~6행](../../shared/drive_feedback_match.h#L1-L6)

- **1행**　`#ifndef TMR_DRIVE_FEEDBACK_MATCH_H`\
  `TMR_DRIVE_FEEDBACK_MATCH_H`가 아직 정의되지 않았을 때만 아래 내용을 읽는다.

- **2행**　`#define TMR_DRIVE_FEEDBACK_MATCH_H`\
  1행과 같은 이름을 정의해서 이 헤더가 다시 포함돼도 구조체와 함수가 중복 정의되지 않게 한다.

- **4행**　`#include "drive_feedback_wire.h"`\
  회신 전체 타입 `drive_feedback_frame_t`와 그 안에 든 보고·세션 타입을 가져온다.

- **6행**　`#if TMR_TRACK183_ENABLED`\
  TRK183 기능을 켠 빌드에서만 이 대조 코드를 컴파일한다.

### drive_request_ref_t · 요청을 구별할 두 값

[drive_feedback_match.h 8~11행](../../shared/drive_feedback_match.h#L8-L11)

- **8행**　`typedef struct {`\
  함께 기억할 값 두 개를 한 구조체로 정의하기 시작한다. 여기서는 어떤 값들을 담을지 정하고, 실제 변수는 ⑧에서 만든다.

- **9행**　`uint32_t tx;`\
  `tx`는 ESP32가 보낸 요청의 전송 번호다. 예시에서 취소 요청 103을 보냈으므로 `tx = 103`이다.

- **10행**　`uint16_t crc;`\
  `crc`는 보낸 요청 한 줄에서 가져온 16비트 값이다. 예시에서는 `0x10E7`이다. 번호가 같아도 이 값이 다르면 답으로 인정하지 않는다.

- **11행**　`} drive_request_ref_t;`\
  구조체 정의를 닫고 `drive_request_ref_t`라는 타입 이름을 붙인다. 이 타입의 변수 하나가 `tx`와 `crc`를 둘 다 보관한다.

### drive_feedback_match_t · 판정 세 가지

[drive_feedback_match.h 13~17행](../../shared/drive_feedback_match.h#L13-L17)

- **13행**　`typedef enum {`\
  대조 결과로 받을 수 있는 값에 이름을 붙인다. 하나의 판정 결과에는 아래 세 값 중 하나가 들어간다.

- **14행**　`DRIVE_MATCH_IGNORE,`\
  첫 열거 상수에는 자동으로 0이 배정된다. `IGNORE`는 이번 회신으로 기록을 갱신하지 말라는 판정이다.

- **15행**　`DRIVE_MATCH_ACK,`\
  다음 값은 1이다. `ACK`는 대기하던 요청과 직접 회신이 일치했다는 뜻이다. 이때 구동이나 정지까지 확정되지는 않는다.

- **16행**　`DRIVE_MATCH_EVENT`\
  다음 값은 2다. `EVENT`는 기존 요청에 관해 새 상태가 왔다는 판정이다. 다른 대기 요청은 그대로 둔다.

- **17행**　`} drive_feedback_match_t;`\
  13행의 enum을 `drive_feedback_match_t`라는 이름으로 부른다. 20행의 함수와 ⑧의 `result` 변수가 이 타입을 쓴다.

### drive_match_feedback · 네 입력과 공통 조건

[drive_feedback_match.h 19~27행](../../shared/drive_feedback_match.h#L19-L27)

- **19행**　`/* Compare decoded replies only. The caller owns the history and the clock. */`\
  ⑤에서 복원한 회신을 여기서 대조하고 기록과 시각은 호출자가 관리한다는 주석이다.

- **20행**　`static inline drive_feedback_match_t drive_match_feedback(`\
  `drive_match_feedback`의 반환형이 방금 정의한 enum이다. 성공을 다시 직접 회신과 후속 알림으로 구분할 수 있다.

- **21행**　`const drive_begin_t *begin, const drive_request_ref_t *pending,`\
  `begin`은 현재 세션을 시작할 때 쓴 정보의 주소다. `pending`은 답을 기다리는 요청 번호와 CRC의 주소다. 대기 요청이 없으면 `NULL`이다.

- **22행**　`const drive_feedback_frame_t *last, const drive_feedback_frame_t *f)`\
  `last`는 직전에 채택한 회신, `f`는 방금 ⑤가 읽은 회신의 주소다. 둘의 타입은 같다. 네 인자 모두 `const`이므로 이 포인터들을 통해 원본을 고칠 수 없다.

- **23행**　`{`\
  대조를 시작한다. 같은 함수에 A 5번, E 6번, 다시 E 6번을 순서대로 넣어 보자.

- **24행**　`if (!begin || !f || !drive_base_valid(begin->base) ||`\
  시작 정보나 이번 회신의 주소가 없거나 시작 전송 번호가 유효하지 않으면 27행으로 간다. `!begin`이 참이면 뒤의 `begin->base`는 읽지 않는다.

- **25행**　`!drive_session_matches(&begin->session, &f->report.session) ||`\
  소유자, ESP32 기동 번호, STM32 기동 번호, 세션 번호를 현재 세션과 비교한다. 재기동 전의 늦은 회신이면 이곳에서 걸러진다.

- **26행**　`f->request_tx < begin->base || f->request_tx - begin->base >= LINK44_COUNT)`\
  요청 번호가 `base`보다 작거나 예약한 범위를 벗어나는지 검사한다. 작을 때는 `||` 뒤의 뺄셈을 하지 않아 부호 없는 정수의 뺄셈 결과가 큰 양수로 바뀌지 않는다.

- **27행**　`return DRIVE_MATCH_IGNORE;`\
  24~26행 중 하나라도 문제가 있으면 `IGNORE`를 돌려주고 끝낸다.

### 첫 회신과 이후 회신 구분

[drive_feedback_match.h 29~39행](../../shared/drive_feedback_match.h#L29-L39)

- **29행**　`const drive_feedback_t *r = &f->report;`\
  이번 회신 안의 `report` 주소를 `r`에 담는다. `r->state`를 읽으면 `f->report.state`를 읽는 것과 같다.

- **30행**　`if (!last) {`\
  `last`가 `NULL`이면 이전에 채택한 회신이 없다. 첫 회신 규칙을 적용한다. 예시의 A 5번은 앞에 4번이 있으므로 34행 쪽으로 간다.

- **31행**　`if (f->kind != 'A' || f->reply_seq != 1U ||`\
  첫 회신은 종류가 `'A'`이고 회신 번호가 1이어야 한다. 둘 중 하나라도 다르면 33행으로 간다.

- **32행**　`f->request_tx != begin->base || r->accepted_seq)`\
  첫 답의 요청 번호는 BEGIN의 `base`여야 하고, 접수한 목표가 없어야 한다. 마지막 `r->accepted_seq`는 0이 아니면 참으로 평가된다.

- **33행**　`return DRIVE_MATCH_IGNORE;`\
  첫 회신 규칙을 어긴 줄을 무시한다. 규칙을 통과한 첫 회신도 마지막 58~59행에서 대기 요청과 대조한다.

- **34행**　`} else {`\
  첫 회신 처리 블록을 닫고, `last`가 존재할 때 실행할 블록을 연다.

- **35행**　`const drive_feedback_t *prev = &last->report;`\
  이전 회신의 `report` 주소를 `prev`에 담는다. `r`은 이번 보고, `prev`는 이전 보고다. `prev`는 포인터이므로 멤버를 읽을 때 `prev->state`처럼 쓴다.

- **36행**　`if (!drive_session_matches(&begin->session, &prev->session) ||`\
  이전에 저장한 보고의 세션도 현재 세션과 같아야 한다. 새 세션을 열 때 지우지 못한 옛 기록을 걸러낸다.

- **37행**　`f->reply_seq <= last->reply_seq || r->state == DRIVE_REPLY_NONE ||`\
  이번 회신 번호가 이전 번호보다 작거나 같으면 오래된 줄 또는 중복이다. 첫 회신 뒤 상태가 다시 `NONE`으로 돌아가도 거부한다. 두 번째 E 6번은 여기서 `6 <= 6`이 참이다.

- **38행**　`r->accepted_seq < prev->accepted_seq || r->applied_seq < prev->applied_seq)`\
  접수 순번과 적용 순번을 각각 이전 보고와 비교한다. 둘 중 하나라도 줄었다면 이전 상태로 되돌아가므로 거부한다.

- **39행**　`return DRIVE_MATCH_IGNORE;`\
  36~38행의 거부 조건에 하나라도 걸리면 `IGNORE`로 끝난다. 중복 E 6번은 아래의 알림 처리까지 가지 않는다.

### 종료 사유가 기록된 뒤의 검사

[drive_feedback_match.h 41~45행](../../shared/drive_feedback_match.h#L41-L45)

- **41행**　`if (prev->end_reason != DRIVE_END_NONE &&`\
  이전에 종료 사유가 기록돼 있을 때만 42~44행을 검사한다. 예시에서 A 5번을 채택한 뒤에는 `prev->end_reason`이 `CANCEL`이다.

- **42행**　`(f->kind != 'E' || r->end_reason != prev->end_reason ||`\
  종료 뒤의 이번 회신은 후속 알림 `E`여야 하며 종료 사유도 같아야 한다. `CANCEL`이 갑자기 `COMPLETE`로 바뀌면 거부한다.

- **43행**　`r->applied_seq != prev->applied_seq || prev->state != DRIVE_REPLY_OUTPUT_OFF ||`\
  종료 뒤 적용 순번이 새로 늘어나면 안 된다. 이전 상태는 반드시 `OUTPUT_OFF`여야 한다. 이미 `STOPPED`를 기록한 뒤라면 또 다른 보고로 바꿀 수 없다.

- **44행**　`r->state != DRIVE_REPLY_STOPPED))`\
  이번 상태가 `STOPPED`인지 검사한다. 41~44행을 묶으면 종료 후 허용한 변화는 출력 차단에서 정지 보고로 넘어가는 한 번이다.

- **45행**　`return DRIVE_MATCH_IGNORE;`\
  앞의 종료 이후 규칙을 위반하면 무시한다. 통과한 E 6번도 같은 요청의 알림인지 아래에서 한 번 더 검사한다.

### E를 이전 회신과 대조

[drive_feedback_match.h 47~54행](../../shared/drive_feedback_match.h#L47-L54)

- **47행**　`if (f->kind == 'E') {`\
  이번 줄의 종류가 `'E'`라면 후속 알림 전용 대조를 시작한다. `'A'`이면 55행으로 간다.

- **48행**　`if (f->request_tx != last->request_tx || f->request_crc != last->request_crc ||`\
  알림의 요청 번호와 요청 CRC가 직전 회신에 있던 것과 같아야 한다. 예시에서는 두 줄 모두 `103`과 `10E7`이다. 새 요청이 대기 중이어도 여기서는 `last`를 본다.

- **49행**　`r->accepted_seq != prev->accepted_seq ||`\
  후속 알림은 이미 접수한 요청의 변화를 알리므로 접수 순번은 그대로여야 한다. 예시에서는 계속 2다.

- **50행**　`(r->state == prev->state && r->end_reason == prev->end_reason &&`\
  이번 상태와 이전 상태가 같은지, 종료 사유도 같은지 본다. `&&`로 연결돼 있으므로 하나라도 다르면 51행의 마지막 비교를 건너뛴다.

- **51행**　`r->applied_seq == prev->applied_seq))`\
  적용 순번까지 같으면 50행부터 비교한 세 값이 모두 같다. 회신 번호만 커지고 새 정보가 없으므로 거부 조건을 만족한다.

- **52행**　`return DRIVE_MATCH_IGNORE;`\
  48~49행에서 요청이 맞지 않거나 50~51행에서 변화가 전혀 없으면 `IGNORE`를 반환한다.

- **53행**　`return DRIVE_MATCH_EVENT;`\
  E 6번은 `OUTPUT_OFF`에서 `STOPPED`로 바뀌었다. `EVENT`를 반환하며 함수가 끝난다. 아래의 대기 요청 검사는 실행하지 않는다.

- **54행**　`}`\
  후속 알림 전용 블록을 닫는다. 이 블록 안에 들어온 회신은 52행 또는 53행에서 이미 반환됐다.

### A를 대기 요청과 대조

[drive_feedback_match.h 55~65행](../../shared/drive_feedback_match.h#L55-L65)

- **55행**　`if (f->request_tx <= last->request_tx) return DRIVE_MATCH_IGNORE;`\
  새 직접 회신은 이전 요청보다 큰 전송 번호를 가져야 한다. 예시에서는 103이 102보다 크다. 이곳은 1씩 증가하는지까지 검사하지 않는다.

- **56행**　`}`\
  `last`가 있을 때만 실행하는 블록이 끝난다. 첫 직접 회신과 이후 직접 회신이 여기서 같은 검사로 합류한다.

- **58행**　`if (f->kind != 'A' || !pending || f->request_tx != pending->tx ||`\
  직접 회신 `'A'`가 아니거나, 대기 요청이 없거나, 이번 요청 번호와 대기 번호가 다르면 거부한다. `pending`이 `NULL`이면 뒤의 `pending->tx`는 읽지 않는다.

- **59행**　`f->request_crc != pending->crc)`\
  요청 번호까지 맞았다면 이번 줄에 실린 요청 CRC와 실제 전송할 때 기억해 둔 CRC를 비교한다.

- **60행**　`return DRIVE_MATCH_IGNORE;`\
  58~59행 중 하나라도 맞지 않으면 `IGNORE`를 반환한다. 대기 중이던 요청은 지우지 않는다.

- **61행**　`return DRIVE_MATCH_ACK;`\
  A 5번은 대기 요청 103과 CRC가 모두 맞는다. `ACK`를 반환한다. 이 값을 받은 ⑧이 대기 기록을 지운다.

- **62행**　`}`\
  함수 본문을 닫는다. 모든 경로에서 대조 결과만 반환하고 네 입력은 그대로 남긴다.

- **64행**　`#endif`\
  6행에서 연 기능 선택 조건을 닫는다.

- **65행**　`#endif`\
  1행에서 연 중복 포함 방지 조건을 닫는다.

## 회신 기록

### 헤더를 읽는 조건

[drive_feedback_history.h 1~7행](../../shared/drive_feedback_history.h#L1-L7)

- **1행**　`#ifndef TMR_DRIVE_FEEDBACK_HISTORY_H`\
  아직 이 헤더를 읽지 않았다면 아래를 포함한다. 2행과 이름이 한 글자라도 다르면 다시 포함할 때 구조체와 함수를 또 정의하게 된다.

- **2행**　`#define TMR_DRIVE_FEEDBACK_HISTORY_H`\
  1행과 동일한 `TMR_DRIVE_FEEDBACK_HISTORY_H`를 정의한다. 다음번에 같은 헤더를 만나면 1행의 조건이 거짓이다.

- **4행**　`#include "drive_feedback_rx.h"`\
  ⑤의 `drive_decode_feedback`을 가져온다. 23행에서 한 줄을 읽을 때 쓴다.

- **5행**　`#include "drive_feedback_match.h"`\
  ⑥에서 정의한 요청 식별 정보, 판정 enum, `drive_match_feedback`을 가져온다.

- **7행**　`#if TMR_TRACK183_ENABLED`\
  TRK183 설정이 켜져 있을 때만 이 구조체와 함수를 컴파일한다.

### drive_feedback_history_t · 다음 호출까지 남길 네 값

[drive_feedback_history.h 9~15행](../../shared/drive_feedback_history.h#L9-L15)

- **9행**　`/* Start with {0} for each new session. The sender fills pending. */`\
  새 세션마다 기록을 0으로 초기화하고, 송신 쪽에서 `pending`을 채우라는 주석이다. 회신마다 초기화하면 중복을 구분할 수 없다.

- **10행**　`typedef struct {`\
  한 세션이 여러 번의 함수 호출에 걸쳐 기억할 정보를 한 구조체에 묶는다.

- **11행**　`drive_request_ref_t pending;`\
  `pending`은 ⑥에서 선언한 두 필드짜리 구조체다. 취소를 보내고 답을 기다릴 때는 `pending.tx = 103`, `pending.crc = 0x10E7`이다.

- **12행**　`drive_feedback_frame_t last;`\
  `last`에는 마지막으로 채택한 회신 전체가 들어간다. `A`와 `E` 어느 쪽도 올 수 있다. 이번 입력이 무시되면 이 값은 유지된다.

- **13행**　`uint32_t ack_seq;`\
  `ack_seq`는 마지막으로 채택한 직접 회신의 번호다. E 6번을 받은 뒤에도 이 값은 5다.

- **14행**　`uint32_t ack_received_ms;`\
  `ack_received_ms`는 그 직접 회신을 ESP32에서 끝까지 받은 시각이다. 부팅 직후 0 ms도 유효하므로 기록 유무는 번호로 구분한다.

- **15행**　`} drive_feedback_history_t;`\
  위 네 멤버를 묶은 타입 이름이 `drive_feedback_history_t`다. 호출부에서 `drive_feedback_history_t h = {0};`처럼 실제 변수 하나를 만들고 같은 세션 내내 보관한다.

### drive_receive_feedback · 원문과 수신 시각 전달

[drive_feedback_history.h 17~21행](../../shared/drive_feedback_history.h#L17-L21)

- **17행**　`/* received_ms is the local time when the complete line arrived. */`\
  `received_ms`가 줄의 마지막 LF까지 들어온 시각임을 알려 주는 주석이다.

- **18행**　`static inline drive_feedback_match_t drive_receive_feedback(`\
  `drive_receive_feedback`을 선언한다. ⑥과 같은 판정 enum을 반환하므로 호출자는 직접 회신, 후속 알림, 무시를 구분할 수 있다.

- **19행**　`const drive_begin_t *begin, drive_feedback_history_t *history,`\
  `begin`은 읽기 전용 시작 정보다. `history`는 `const`가 없는 포인터라서 그 주소에 있는 호출자의 기록을 직접 바꿀 수 있다. 타입 이름은 15행과 같아야 한다.

- **20행**　`const char *wire, size_t len, uint32_t received_ms)`\
  `wire`는 받은 원문, `len`은 LF 포함 바이트 수, `received_ms`는 이번 줄의 수신 완료 시각이다. 14행의 시각은 이전에 채택한 A의 시각이라는 차이가 있다.

- **21행**　`{`\
  한 줄의 처리를 시작한다. 호출자가 `&h`를 넘겼다면 `history->last`는 호출자 쪽에서 `h.last`로 읽을 수 있다.

### ⑤에서 회신 복원

[drive_feedback_history.h 22~24행](../../shared/drive_feedback_history.h#L22-L24)

- **22행**　`drive_feedback_frame_t f;`\
  이번 회신 한 건을 담을 지역 변수 `f`를 만든다. 이 시점에는 아직 값이 채워지지 않았다.

- **23행**　`if (!begin || !history || !drive_decode_feedback(wire, len, &f))`\
  시작 정보와 기록 주소가 유효할 때만 ⑤를 호출한다. `&f`로 결과를 받을 주소를 준다. 성공하면 `f`에 값이 채워지고 `!true`가 거짓이어서 26행으로 이어진다.

- **24행**　`return DRIVE_MATCH_IGNORE;`\
  주소가 없거나 ⑤에서 읽기를 실패하면 즉시 `IGNORE`를 반환한다. `f`를 읽지 않으므로 미완성 데이터를 다음 검사에 넘기지 않는다.

### ⑥에 넘길 주소와 판정 결과

[drive_feedback_history.h 26~29행](../../shared/drive_feedback_history.h#L26-L29)

- **26행**　`const drive_request_ref_t *pending = history->pending.tx ? &history->pending : NULL;`\
  `조건 ? 참일 때 : 거짓일 때` 형태다. `history->pending.tx`가 103이면 대기 구조체의 주소를, 0이면 `NULL`을 `pending`에 담는다. 구조체를 통째로 복사하지 않는다.

- **27행**　`const drive_feedback_frame_t *last = history->last.reply_seq ? &history->last : NULL;`\
  `history->last.reply_seq`가 0이면 첫 회신을 기다리는 상태이므로 `last`에 `NULL`을 넣는다. 번호가 있으면 이전 회신의 주소를 넣는다. `history`는 포인터라서 화살표를, 그 안의 `last`는 구조체라서 점을 쓴다.

- **28행**　`const drive_feedback_match_t result = drive_match_feedback(begin, pending, last, &f);`\
  시작 정보, 대기 요청, 이전 회신, 이번 회신의 주소를 ⑥에 넘긴다. 반환값은 `drive_feedback_match_t` 타입의 `result`에 담는다. 순서대로 A 5번은 `ACK`, E 6번은 `EVENT`, 같은 E 6번은 `IGNORE`다.

- **29행**　`if (result == DRIVE_MATCH_IGNORE) return result;`\
  중복처럼 무시할 줄이면 받은 판정을 즉시 반환한다. 아래의 31~35행을 전부 건너뛰므로 기록과 시각이 바뀌지 않는다.

### 대조가 끝난 뒤에만 기록 갱신

[drive_feedback_history.h 31~41행](../../shared/drive_feedback_history.h#L31-L41)

- **31행**　`history->last = f;`\
  채택한 `f` 전체를 기록의 `last`에 복사한다. A 5번과 E 6번은 둘 다 이 줄을 실행한다. ⑥에서 이전 회신과 대조를 끝낸 다음에만 덮어쓰는 것이 중요하다.

- **32행**　`if (result == DRIVE_MATCH_ACK) {`\
  직접 회신 `ACK`일 때만 아래 세 줄을 실행한다. `EVENT`이면 37행으로 바로 간다.

- **33행**　`history->pending = (drive_request_ref_t){0};`\
  `(drive_request_ref_t){0}`은 `tx`와 `crc`가 모두 0인 임시 구조체다. 이를 통째로 대입해 이미 답을 받은 대기 요청을 지운다.

- **34행**　`history->ack_seq = f.reply_seq;`\
  채택한 A의 회신 번호를 기억한다. 취소 예시에서 `f.reply_seq`는 5이고 `f.request_tx`는 103이다. 여기 넣는 번호는 5다.

- **35행**　`history->ack_received_ms = received_ms;`\
  이번 줄을 받은 시각을 직접 회신의 기준 시각으로 저장한다. A 5번이 1,000 ms에 왔으므로 1,000이 들어간다. E 6번이 1,260 ms에 와도 32행 때문에 이 줄은 실행되지 않는다.

- **36행**　`}`\
  직접 회신에서만 실행하는 블록을 닫는다.

- **37행**　`return result;`\
  처리한 `ACK` 또는 `EVENT`를 호출자에게 돌려준다. 읽기 실패와 무시는 24행 또는 29행에서 이미 반환됐다.

- **38행**　`}`\
  지역 변수 `f`와 `result`의 수명은 끝난다. 호출자가 소유한 `history`에는 복사해 둔 기록이 남아 다음 호출에서 읽을 수 있다.

- **40행**　`#endif`\
  7행의 기능 선택 조건을 닫는다.

- **41행**　`#endif`\
  1행의 중복 포함 방지 조건을 닫는다.

## 2. 구조체 안에서 각 번호 찾기

`struct`는 여러 값을 한데 담는다. `typedef`는 그 묶음에 이름을 붙인다. `drive_feedback_frame_t f`에서 앞은 타입 이름이고 `f`가 실제로 값을 담는 변수다. 아래는 ⑤가 첫 번째 회신을 읽은 직후의 `f`다. 번호는 10진수로 풀어 썼다.

```text
f                                      drive_feedback_frame_t
├─ kind            'A'                 직접 회신이라는 문자
├─ request_tx      103                 어느 요청에 대한 답인가
├─ request_crc     0x10E7              그 요청의 CRC
├─ reply_seq       5                   몇 번째 회신인가
└─ report                              drive_feedback_t
   ├─ session                          drive_session_id_t
   │  ├─ owner      DRIVE_OWNER_ROS2   누가 시작했나
   │  ├─ esp_boot   11                 ESP32 기동 번호
   │  ├─ stm_boot   22                 STM32 기동 번호
   │  └─ session_id 1                  두 보드의 이번 주행 세션
   ├─ accepted_seq  2                  마지막으로 접수한 목표
   ├─ applied_seq   1                  마지막으로 적용한 목표
   ├─ state         DRIVE_REPLY_OUTPUT_OFF
   └─ end_reason    DRIVE_END_CANCEL
```

[회신 전체](../../shared/drive_feedback_wire.h#L9-L15) 안에 [주행 보고](../../shared/drive_feedback.h#L34-L40)가 있고, 보고 안에 [세션 정보](../../shared/drive_session.h#L8-L19)가 있다. `f.report.session.owner`처럼 안쪽으로 들어간다. 그림은 의미별 묶음이며 UART의 바이트 순서나 메모리 배치와는 차이가 있다.

`103`은 전송한 요청 번호, `5`는 돌아온 회신 번호, `2`와 `1`은 속도 목표 순번이다. 목표 2를 접수한 뒤 적용하기 전에 취소가 들어왔으므로 적용 순번은 1이다. 취소 자체는 새 속도 목표를 만들지 않는다.

## 3. enum은 어떤 값 중 하나를 고르는가?

`enum`은 서로 구분하는 정수 값에 이름을 붙인다. 같은 회신에서 아래 세 가지 질문에 각각 답한다.

| 질문 | 타입 | 이 예에서의 답 |
|---|---|---|
| STM32가 보고한 상태는? | [drive_reply_state_t](../../shared/drive_feedback.h#L26-L32) | `DRIVE_REPLY_OUTPUT_OFF` → `DRIVE_REPLY_STOPPED` |
| 세션이 끝나는 이유는? | [drive_end_reason_t](../../shared/drive_feedback.h#L8-L19) | 두 번 모두 `DRIVE_END_CANCEL` |
| ESP32가 이 회신을 어떻게 처리할까? | [drive_feedback_match_t](feedback_match.md#L51-L55) | `DRIVE_MATCH_ACK` → `DRIVE_MATCH_EVENT` → 중복이면 `DRIVE_MATCH_IGNORE` |

`f.kind`는 UART에서 읽은 문자 `'A'` 또는 `'E'`다. `'A'`여도 대기 중인 요청과 다르면 `IGNORE`다. 문자 하나만으로는 판정할 수 없다.

⑤의 `enum { STATE_AT = 85 };`는 조금 다르다. 함수 안에서 85에 이름만 붙였다. 0부터 센 바이트 위치여서 `wire + STATE_AT`은 위 첫 회신의 `OUTPUT_OFF` 첫 글자 `O`를 가리킨다.

## 4. ⑤의 함수 세 개와 포인터

[drive_decode_feedback()](../../shared/drive_feedback_rx.h#L39-L77)에서 큰 흐름을 먼저 읽고, 맨 끝의 두 단어를 어떻게 처리하는지 살펴보면 된다. 헤더에 쓴 `static inline`은 이 함수를 포함한 각 C 파일에서 지역적으로 쓸 수 있게 한다. 실제 호출을 펼칠지는 컴파일러가 결정한다.

```text
drive_feedback_frame_t next = {0};
drive_feedback_t *r = &next.report;
drive_session_id_t *id = &r->session;
```

`next`는 한 줄을 읽을 임시 변수다. `&`로 안쪽 멤버의 주소를 얻고 선언의 `*`로 포인터를 만든다. `r`과 `id`는 `next` 안의 두 위치를 가리킨다. 같은 데이터를 세 벌 만들지 않는다.

| 표기 | 같은 위치를 가리키는 긴 표기 | 읽는 법 |
|---|---|---|
| `id->owner` | `next.report.session.owner` | `id`가 가리키는 세션의 소유자 |
| `r->state` | `next.report.state` | `r`이 가리키는 보고의 상태 |
| `prev->state` | `(*prev).state` 또는 `last->report.state` | ⑥이 참고하는 이전 회신의 상태 |

**점은 구조체 변수에, 화살표는 구조체 포인터에 쓴다.** ⑥에서 `prev`는 `const drive_feedback_t *`이므로 `prev->state`와 `prev->applied_seq`로 읽는다. `const`는 이 포인터를 통해 이전 보고를 고칠 수 없다는 뜻이다.

1. [drive_decode_feedback()](../../shared/drive_feedback_rx.h#L39-L77)이 길이·LF·CRC·종류를 확인하고 숫자와 구분자를 읽는다. `&next.request_tx`처럼 주소를 넘기면 숫자를 읽는 함수가 그 자리에 결과를 쓴다.
2. [drive_rx_feedback_labels()](../../shared/drive_feedback_rx.h#L15-L36)가 `OUTPUT_OFF,CANCEL` 17바이트를 쉼표로 나눈다. 앞은 10바이트, 뒤는 6바이트다. 뒤의 `CANCEL`을 먼저 확정해야 [상태 이름을 고르는 함수](../../shared/drive_feedback_wire.h#L33-L53)가 접수·적용 순번과 종료 사유를 함께 검사할 수 있다. 예를 들어 접수 2·적용 1일 때 `OUTPUT_OFF,CANCEL`은 가능하고 `OUTPUT_OFF,NONE`은 거부된다.
3. [drive_rx_label()](../../shared/drive_feedback_rx.h#L9-L12)은 후보 이름 `name`이 존재하고 길이가 일치할 때만 `memcmp`로 그 길이만큼 비교한다. `strlen`은 끝 문자 `NUL`이 있는 후보에만 쓴다. UART 조각은 뒤에 쉼표가 이어질 수 있다. `NULL`은 유효한 주소가 없음을 뜻한다.
4. 모두 성공하면 `*out = next;`로 완성된 구조체를 한 번 복사한다. 호출자가 `&f`를 넘겼다면 `f`가 채워진다. 중간에 실패하면 `false`를 반환하고 `f`는 건드리지 않는다. 내부 도우미가 임시 변수에 일부 값을 써도 밖에는 남지 않는다.

## 5. ⑥이 네 개의 입력을 받는 이유

[drive_match_feedback() 전체](feedback_match.md#L58-L100)에서 이번 회신 `f`와 비교할 자료를 구분한다. 아래는 취소 회신 5번이 도착하기 직전이다.

| 인자 | 타입 | 확인할 내용 |
|---|---|---|
| `begin` | `const drive_begin_t *` | 우리가 시작한 세션인지, 시작 전송 번호 100에서 허용한 범위인지 |
| `pending` | `const drive_request_ref_t *` | 아직 답을 기다리는 요청의 `tx=103`과 `crc=0x10E7` |
| `last` | `const drive_feedback_frame_t *` | 마지막으로 채택한 회신 4번. 첫 회신이 오기 전에는 `NULL` |
| `f` | `const drive_feedback_frame_t *` | ⑤가 방금 복원한 회신 5번 |

[drive_request_ref_t](feedback_match.md#L46-L49)는 전송 번호와 CRC 두 개만 묶는다. 지금 기다리는 요청을 식별하는 데 필요한 두 값이다.

- **첫 회신**은 BEGIN에 대한 `A` 1번이고 접수 순번이 0이어야 한다. 이후에는 세션이 같고 회신 번호가 증가해야 한다. 접수·적용 순번이 뒤로 가도 무시한다.
- **직접 회신 `A`**는 `pending`과 대조한다. 103과 `10E7`이 모두 일치하므로 `ACK`다.
- **후속 알림 `E`**는 `last`와 대조한다. 취소로 출력을 끈 뒤에는 같은 요청·같은 사유·같은 목표 순번으로 `STOPPED`가 와야 한다. 6번은 `EVENT`, 이미 6번을 기록한 뒤 같은 6번은 `IGNORE`다.
- `STOPPED,NONE`이면 세션을 유지한 일시 정지다. `STOPPED,CANCEL`이면 취소로 끝난 세션이다. 정지했다는 말만 보고 재개 가능 여부를 결정할 수 없다.

## 6. ⑧이 실제로 남기는 값

[drive_receive_feedback()](feedback_history.md#새-헤더-전체)은 ⑤를 통과한 회신만 ⑥으로 넘기고 아래처럼 기록한다. 수신 시각은 ESP32에서 LF를 받은 시점으로 가정했다.

| 이번 입력 | ⑤ | ⑥ | ⑧ 대기 요청 | 마지막 회신 | 마지막 직접 회신과 시각 |
|---|---|---|---|---|---|
| 취소 전송 직후 | — | — | 103 | 4 | 4 · 900 ms |
| 출력 차단 A 5번 | 성공 | ACK | 없음 | 5 | 5 · 1,000 ms |
| 잘리거나 CRC가 틀린 E | 실패 | 호출 생략 | 없음 | 5 | 5 · 1,000 ms |
| 정지 E 6번 | 성공 | EVENT | 없음 | 6 | 5 · 1,000 ms |
| 같은 E 6번 | 성공 | IGNORE | 없음 | 6 | 5 · 1,000 ms |

**왜 마지막 회신과 마지막 A를 따로 보관할까?** 주행 중 SET 102의 답을 기다리는데 이전 SET 101의 적용 알림이 먼저 도착할 수 있다. 이때 `last`는 최신 상태로 바꾸되 `pending.tx`는 102로 남겨야 곧 도착할 답을 대조할 수 있다. 마지막 A 번호와 시각도 유지해야 [⑦에서 쓰는 시간 기준](set_timing.md)을 맞출 수 있다.

[PC 검사](check_feedback_history.py)는 위 예와 요청이 엇갈리는 경우를 재생한다. 무시된 줄에서 기록 전체가 그대로이고, `EVENT`에서 최신 회신만 갱신되고, `ACK`에서만 대기 요청이 지워지며 시간 기준이 바뀌면 통과다. 이 검사는 모의 회신으로 수신 기록을 확인한다. 실제 보드의 UART 시간과 기계적 정지는 별도 관측이 필요하다.
