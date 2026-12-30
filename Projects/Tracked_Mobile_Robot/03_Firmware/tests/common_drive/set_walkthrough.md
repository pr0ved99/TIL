# DV1 SET 코드 한 줄씩 읽기

[⑨ ESP32 송신 준비](#esp32-송신-준비) · [⑦ STM32 수신 시각 판정](#stm32-수신-시각-판정) · [⑤·⑥·⑧ 회신 해설](feedback_walkthrough.md)

실행 순서대로 ⑨에서 만든 한 줄을 ⑦에서 검사한다. 행 번호는 [⑨ 송신 준비](../../shared/drive_next_set.h)와 [⑦ 수신 시각 판정](../../shared/drive_set_timing.h)의 저장본 기준이다. 빈 줄만 생략했다.

## 두 시계에서 같은 SET 읽기

[도착 기록의 두 번째 속도](../../../assets/logs/sensor_design/2026-12-30_common_drive/targets.csv#L3)는 좌 492·우 500 CPS다. 아래는 [PC에서 사용한 예시](next_set_host.c)다. ESP32의 `now_ms`와 STM32의 `stm_upper_ms`는 우연히 같은 숫자 82지만 의미가 다르다.

| 이 값이 필요한 곳 | 예시 값 | 어떤 시간인가 |
|---|---|---|
| ⑨ 26행 | `82 − 21 = 61 ms` | ESP32가 직접 회신을 받은 후부터 새 SET을 계산할 때까지 걸린 시간. 여기서는 오차를 0으로 가정했다. |
| ⑨ 36행 | `200 − 33 = 167 ms` | 새 목표가 생긴 뒤 지나간 33 ms를 빼고 ESP32에서 남은 시간 |
| ⑦ 42행 | `82 − 61 = 21 ms` | STM32에서 잰 전체 경과 상한에서 ESP32가 확실히 기다린 구간을 뺀 값 |
| ⑦ 43~44행 | `167 − 21 = 146 ms` | STM32가 새 목표를 받아들일 때 남는 시간 |

아래 한 줄에서 `167`은 남은 시간, `061`은 경과 하한이다. 두 값의 쓰임이 다르므로 `167`에서 `061`을 직접 빼지 않는다.

```text
SET,DV1,R,0000000B,00000016,00000001,00000066,00000002,167,+0492,+0500,00000002,061,E249
```

## ESP32 송신 준비

### 헤더를 읽는 조건

[drive_next_set.h 1~6행](../../shared/drive_next_set.h#L1-L6)

- **1행**　`#ifndef TMR_DRIVE_NEXT_SET_H`\
  이 파일을 이미 읽었으면 41행 뒤로 건너뛴다. 헤더가 여러 경로로 포함될 때 같은 함수가 두 번 정의되는 일을 막는다.

- **2행**　`#define TMR_DRIVE_NEXT_SET_H`\
  1행에서 검사한 매크로를 정의한다.

- **4행**　`#include "drive_feedback_history.h"`\
  [⑧ 회신 기록](feedback_walkthrough.md#회신-기록)의 구조체와 그 안에서 포함한 헤더들을 사용할 수 있게 한다.

- **6행**　`#if TMR_TRACK183_ENABLED`\
  TRK183 기능이 켜진 빌드에서만 다음 SET 생성 함수를 포함한다.

### drive_format_next_set · 입력과 실패 결과

[drive_next_set.h 8~17행](../../shared/drive_next_set.h#L8-L17)

- **8행**　`/* For a live session only. Capture now_ms and the target's wait bound together. */`\
  외부에서 현재 주행 권한과 세션 기한을 먼저 확인해야 한다는 주석이다. `now_ms`와 `wait_upper_ms`는 같은 순간을 기준으로 준비한다.

- **9행**　`static inline int drive_format_next_set(`\
  `drive_format_next_set`은 `int`로 결과를 준다. 성공하면 전송할 바이트 수를, 실패하면 0을 반환한다.

- **10행**　`char *out, size_t size, const drive_begin_t *begin,`\
  `out`은 완성할 문자열을 쓸 주소, `size`는 그 버퍼의 전체 크기, `begin`은 세션 시작 정보의 주소다. SET 89바이트와 끝 문자 한 칸을 합쳐 최소 90칸이 필요하다.

- **11행**　`const drive_feedback_history_t *history, const drive_timed_target_t *target,`\
  `history`는 ⑧이 관리하는 회신 기록이고 `target`은 좌우 속도·목표 순번·시간이 담긴 후보의 주소다. 둘 다 `const`이므로 계산 결과를 원본에 쓰지 않는다.

- **12행**　`uint64_t wait_upper_ms, uint32_t now_ms, uint32_t clock_error_ms)`\
  `wait_upper_ms`는 목표에서 아직 차감하지 않은 시간의 상한, `now_ms`는 ESP32의 현재 시각, `clock_error_ms`는 기다린 시간을 실제보다 길게 측정했을 수 있는 오차의 상한이다. 예시에서는 각각 33, 82, 0이다.

- **13행**　`{`\
  전송 문자열을 만드는 본문을 시작한다.

- **14행**　`if (!out || !size) return 0;`\
  버퍼 주소가 없거나 크기가 0이면 첫 글자조차 쓸 수 없으므로 즉시 0을 반환한다.

- **15행**　`out[0] = '\0';`\
  버퍼 첫 칸에 끝 문자 `'\0'`을 쓴다. 아래에서 검사를 실패해도 이전 명령이 유효한 문자열로 남지 않는다. 버퍼 전체를 지우는 작업은 하지 않는다.

- **16행**　`if (!begin || !history || !target || history->pending.tx || !history->ack_seq)`\
  주소 세 개를 확인한다. `history->pending.tx`가 0이 아니면 아직 답을 기다리고 있고 `!history->ack_seq`가 참이면 사용할 A가 없다. 어느 쪽이든 이번에는 SET을 만들지 않는다.

- **17행**　`return 0;`\
  생성에 실패했다는 뜻으로 0을 반환한다. `0 CPS`를 명령한 경우와 구별해야 한다. 정지 목표를 정상 인코딩하면 길이 89가 반환된다.

### 이전 회신의 세션과 전송 번호

[drive_next_set.h 19~24행](../../shared/drive_next_set.h#L19-L24)

- **19행**　`const drive_feedback_frame_t *last = &history->last;`\
  기록 안의 마지막 채택 회신 주소에 `last`라는 짧은 이름을 붙인다. 마지막 알림이 E 3번이라면 `last`는 E 3번을 가리키고 ⑧의 `ack_seq`는 2로 남는다.

- **20행**　`if (!drive_session_matches(&begin->session, &last->report.session) ||`\
  이번 세션과 마지막 회신의 세션을 대조한다. 주체나 기동 번호가 바뀌었다면 이전 기록을 새 SET에 쓰지 않는다.

- **21행**　`last->report.end_reason != DRIVE_END_NONE ||`\
  마지막 보고에 종료 사유가 있으면 거부한다. `STOPPED,CANCEL`은 여기서 걸리지만 같은 상태라도 사유가 `NONE`인 일시 정지는 이 조건을 통과한다.

- **22행**　`last->request_tx < begin->base ||`\
  직전 요청 번호가 시작 번호보다 작으면 거부한다. 이 검사를 먼저 하므로 다음 행에서 작은 수에서 큰 수를 빼지 않는다.

- **23행**　`last->request_tx - begin->base >= LINK44_COUNT - 1U)`\
  직전 요청 번호에서 시작 번호를 빼면 몇 칸을 사용했는지 알 수 있다. 남은 SET 번호가 없으면 다음 칸으로 올라가지 않는다. 마지막 DISARM용 번호를 보존한다.

- **24행**　`return 0;`\
  20~23행 중 하나라도 참이면 0을 반환한다. 이 함수는 새 세션을 열지 않는다.

### 시계 오차를 뺀 경과 하한

[drive_next_set.h 26~28행](../../shared/drive_next_set.h#L26-L28)

- **26행**　`const uint32_t elapsed = now_ms - history->ack_received_ms;`\
  현재 82 ms에서 A 2번을 받은 시각 21 ms를 빼서 `elapsed = 61`을 얻는다. 둘 다 같은 ESP32의 32비트 시각이다. 같은 기동 안에서 한 바퀴 미만의 간격이면 카운터가 0을 지나도 차이를 구할 수 있다.

- **27행**　`const uint32_t lower = elapsed > clock_error_ms ? elapsed - clock_error_ms : 0U;`\
  `elapsed`가 오차 상한보다 클 때만 오차를 뺀다. 61 ms에 오차가 1 ms라면 보장할 수 있는 값은 60이다. 오차가 61 이상이거나 모르면 하한을 0으로 둔다.

- **28행**　`if (lower >= DRIVE_TARGET_VALID_MS) return 0;`\
  경과 하한은 SET에 0~199 ms로만 넣을 수 있다. 200 ms 이상이면 더 작은 정수형으로 옮기기 전에 생성을 거부한다.

### 한 쌍의 목표와 남은 시간으로 한 줄 만들기

[drive_next_set.h 30~41행](../../shared/drive_next_set.h#L30-L41)

- **30행**　`drive_set_t set = {`\
  이번에 포맷할 지역 변수 `set`을 `drive_set_t` 타입으로 만들고 각 멤버를 이름으로 지정해 초기화한다.

- **31행**　`.command = *target,`\
  `*target`은 주소가 가리키는 목표 구조체의 값이다. `set.command`에 복사하므로 아래 36행에서 남은 시간을 바꿔도 원본 목표는 그대로다.

- **32행**　`.index = last->request_tx - begin->base + 1U,`\
  `last->request_tx`는 101이다. 시작 번호 100을 빼고 1을 더해 `index = 2`를 얻는다. 기존 포맷 함수가 시작 번호와 합쳐 전송 번호 102를 만든다.

- **33행**　`.ack_seq = history->ack_seq,`\
  기준 회신에는 `history->ack_seq`인 2를 넣는다. 마지막 알림의 번호 3을 넣으면 STM32의 ⑦ 14행 검사에서 거부된다.

- **34행**　`.hold_ms = (uint16_t)lower`\
  하한 61을 16비트로 변환해 `hold_ms`에 담는다. 28행에서 범위를 확인했으므로 변환으로 값이 잘리지 않는다.

- **35행**　`};`\
  지역 변수 `set`의 멤버 초기화를 마친다. 아직 문자열을 생성하거나 전송하지 않았다.

- **36행**　`set.command.remaining_ms = drive_remaining_ms(target->remaining_ms, wait_upper_ms);`\
  [남은 시간 함수](../../shared/drive_target_time.h#L25-L29)로 목표의 남은 시간 200에서 추가 경과 상한 33을 빼 167 ms를 얻는다. 이미 167로 계산된 목표라면 같은 시간을 두 번 빼지 않도록 추가 경과만 준다. 상한을 모르거나 예산을 다 쓰면 0이 된다.

- **37행**　`return drive_format_set(out, size, begin, last->report.accepted_seq, &set);`\
  [기존 포맷 함수](../../shared/drive_set.h#L21-L53)에 버퍼, 시작 정보, 마지막 접수 순번과 `&set`을 준다. 새 순번·유효시간·CPS 등을 검사하고 CRC와 LF까지 붙인 뒤 길이를 돌려준다. 남은 시간이 0이면 이 함수도 0을 반환한다.

- **38행**　`}`\
  함수 본문이 끝난다. 문자열 생성만으로 `pending`이 바뀌지는 않는다. 실제 전송이 확정되면 호출자가 전송 번호와 요청 CRC를 기록한다.

- **40행**　`#endif`\
  6행의 기능 선택 조건을 닫는다.

- **41행**　`#endif`\
  1행의 중복 포함 방지 조건을 닫는다.

## STM32 수신 시각 판정

### 헤더를 읽는 조건

[drive_set_timing.h 1~6행](../../shared/drive_set_timing.h#L1-L6)

- **1행**　`#ifndef TMR_DRIVE_SET_TIMING_H`\
  이 헤더를 이미 읽은 적이 있는지 확인한다. 같은 이름이 정의돼 있으면 48행 뒤로 넘어간다.

- **2행**　`#define TMR_DRIVE_SET_TIMING_H`\
  이 헤더를 읽었다는 표시를 정의한다. 1행과 철자가 같아야 한다.

- **4행**　`#include "drive_set_rx.h"`\
  수신한 SET 한 줄을 담는 `drive_rx_set_t`와 관련 형식·시간 함수를 가져온다.

- **6행**　`#if TMR_TRACK183_ENABLED`\
  TRK183 설정이 켜진 빌드에 두 함수를 포함한다. 꺼져 있으면 47행까지 제외한다.

### drive_set_reference_matches · 기준 회신 확인

[drive_set_timing.h 8~17행](../../shared/drive_set_timing.h#L8-L17)

- **8행**　`/* Use the last A sent by this STM32, even if an E followed it. */`\
  STM32가 마지막으로 보낸 직접 회신 A를 따로 보관하라는 주석이다. 이후에 E를 보내도 A의 번호를 덮어쓰면 안 된다.

- **9행**　`static inline bool drive_set_reference_matches(`\
  `drive_set_reference_matches`는 새 SET이 올바른 직접 회신을 기준으로 삼았는지 `bool`로 대답한다. 이 함수는 시간을 계산하지 않는다.

- **10행**　`const drive_begin_t *begin, const drive_feedback_frame_t *ack,`\
  `begin`은 시작 정보의 주소이고 `ack`는 STM32가 마지막으로 보낸 A의 주소다. 예시에서는 시작 전송 번호가 100이고 A는 요청 101의 회신 2번이다.

- **11행**　`const drive_rx_set_t *set)`\
  `set`은 이번에 받은 요청 102를 [② 수신 함수](../../shared/drive_set_rx.h#L45-L75)가 풀어 놓은 구조체의 주소다. 세 포인터 모두 이 함수에서 읽기만 한다.

- **12행**　`{`\
  기준 회신을 검사하는 본문을 시작한다.

- **13행**　`if (!begin || !ack || !set || !drive_base_valid(begin->base) ||`\
  주소 셋 중 하나가 없거나 시작 전송 번호 범위가 잘못됐으면 실패 조건이 참이다. `||`는 첫 참에서 멈추므로 비어 있는 포인터로 멤버를 읽지 않는다.

- **14행**　`ack->kind != 'A' || !ack->reply_seq || ack->reply_seq != set->ack_seq ||`\
  `ack`의 종류가 A이고 회신 번호가 0이 아니며, 이번 SET 안의 `ack_seq`와 같아야 한다. 예시에서는 2와 2를 비교한다. E 3번을 기준으로 보냈다면 실패한다.

- **15행**　`!drive_session_matches(&begin->session, &ack->report.session) ||`\
  현재 시작 정보와 STM32가 기억한 A의 보고에서 소유자·두 기동 번호·세션 번호가 모두 같은지 검사한다. 이번 SET 자체의 세션은 아래 43행의 호출에서 따로 확인한다.

- **16행**　`ack->report.end_reason != DRIVE_END_NONE || !drive_feedback_state_name(&ack->report))`\
  마지막 A에 종료 사유가 없어야 한다. `drive_feedback_state_name`이 `NULL`이면 그 상태와 접수·적용 순번이 서로 맞지 않으므로 거부한다.

- **17행**　`return false;`\
  13~16행 중 하나라도 문제면 `false`다. 이 경우 35행에서 `!false`가 참이 된다.

### 예약된 전송 번호 범위와 BEGIN 예외

[drive_set_timing.h 19~27행](../../shared/drive_set_timing.h#L19-L27)

- **19행**　`if (ack->request_tx < begin->base ||`\
  A가 참조한 요청 번호가 시작 번호보다 작은지 먼저 검사한다. 작으면 다음 줄의 부호 없는 뺄셈을 생략한다.

- **20행**　`ack->request_tx - begin->base >= LINK44_COUNT - 1U ||`\
  마지막 요청이 허용 범위 끝에 도달했는지 본다. 다음 SET을 더 보낼 자리가 없으면 차단 명령에 남겨 둔 번호를 사용하지 않는다.

- **21행**　`set->tx != ack->request_tx + 1U)`\
  이번 요청의 전송 번호가 직전 요청보다 정확히 1 커야 한다. 예시에서는 `102 == 101 + 1`이다. 속도 목표의 순번은 이 비교 대상이 아니다.

- **22행**　`return false;`\
  19~21행의 번호 조건을 어겼으므로 `false`를 반환한다.

- **24행**　`if (ack->request_tx == begin->base)`\
  이전 요청 번호가 시작 번호와 같다면 직전에 보낸 A는 BEGIN의 답이다. 참일 때만 바로 아래 25행을 실행한다.

- **25행**　`return ack->reply_seq == 1U && ack->report.state == DRIVE_REPLY_NONE;`\
  첫 SET의 기준은 회신 1번이고 보고 상태는 `NONE`이어야 한다. 두 조건을 모두 만족하면 `true`를 반환하고 함수를 끝낸다.

- **26행**　`return ack->reply_seq > 1U && ack->report.accepted_seq != 0U;`\
  이전 요청이 BEGIN이 아니면 회신 번호가 1보다 크고 이미 접수한 목표가 있어야 한다. 예시에서는 회신 2번, 접수 1번이므로 참이다.

- **27행**　`}`\
  기준 회신 검사 함수가 끝난다. 35행의 호출 위치에서 반환값을 사용한다.

### drive_check_received_set · 기존 기한 먼저 검사

[drive_set_timing.h 29~36행](../../shared/drive_set_timing.h#L29-L36)

- **29행**　`/* No candidate can renew an expired session. UINT64_MAX means unknown. */`\
  기존 세션이 끝났다면 새 목표로 기한을 되살리지 않으며, `UINT64_MAX`는 시간 상한을 모른다는 뜻이라는 주석이다.

- **30행**　`static inline drive_set_check_t drive_check_received_set(`\
  `drive_check_received_set`은 결과를 `drive_set_check_t` 구조체로 돌려준다. `action`에는 만료·무시·수락 중 하나가, `remaining_ms`에는 새로 허용한 시간이 담긴다.

- **31행**　`const drive_begin_t *begin, const drive_feedback_frame_t *ack,`\
  기준을 확인할 때 쓸 세션 시작 정보와 마지막 직접 회신의 주소를 받는다.

- **32행**　`uint32_t active_left_ms, const drive_rx_set_t *set, uint64_t stm_upper_ms)`\
  `active_left_ms`는 기존 세션이 앞으로 유지될 시간, `set`은 새 요청, `stm_upper_ms`는 STM32에서 A를 보낼 때부터 이번 판정까지 걸린 시간의 상한이다. 예시 값은 각각 118 ms, 요청 102, 82 ms다.

- **33행**　`{`\
  새 SET을 검사하는 함수 본문을 시작한다.

- **34행**　`const drive_set_check_t idle = drive_check_set(NULL, 0U, active_left_ms, NULL, 0U);`\
  [기존 시간 함수](../../shared/drive_target_time.h#L31-L43)에 새 후보가 없다고 가정하고 먼저 묻는다. 기존 시간이 0이거나 200 ms를 넘으면 `EXPIRED`, 정상 범위면 `IGNORE`다. 이 기본 결과를 `idle`에 보관한다.

- **35행**　`if (idle.action == DRIVE_SET_EXPIRED || !drive_set_reference_matches(begin, ack, set))`\
  이미 만료됐다면 오른쪽 함수도 호출하지 않는다. 살아 있다면 9행의 기준 회신 검사를 실행한다. `!`가 있으므로 검사 실패가 참이 된다.

- **36행**　`return idle;`\
  앞줄이 참이면 `idle`을 반환한다. 기존 시간이 0이면 만료이고, 118 ms가 남았는데 기준 번호만 틀렸다면 무시다. 무시 결과의 `remaining_ms = 0`은 새로 부여할 시간이 없다는 뜻이다.

### 전달 시간 차감과 최종 판정

[drive_set_timing.h 38~48행](../../shared/drive_set_timing.h#L38-L48)

- **38행**　`if (stm_upper_ms == UINT64_MAX || set->hold_ms >= DRIVE_TARGET_VALID_MS ||`\
  STM32가 경과 시간의 상한을 모르거나 ESP32가 보낸 경과 하한이 200 ms 이상이면 이 목표로 기한을 갱신할 수 없다.

- **39행**　`stm_upper_ms < set->hold_ms)`\
  전체 구간의 상한이 그 안에서 기다린 시간의 하한보다 작은지도 본다. 예를 들어 60에서 61을 빼면 음수가 돼야 하므로 부호 없는 정수로 계산하기 전에 중단한다.

- **40행**　`return idle;`\
  38~39행에서 시간 관계가 잘못된 경우다. 위에서 만료를 이미 처리했으므로 이곳의 `idle.action`은 `IGNORE`다.

- **42행**　`const uint64_t transit_ms = stm_upper_ms - set->hold_ms;`\
  `transit_ms`에 전체 상한 82에서 ESP32가 기다린 하한 61을 뺀 21을 넣는다. 이 값은 A가 돌아가는 시간과 SET이 오는 시간을 포함한 보수적인 추정치다.

- **43행**　`return drive_check_set(&begin->session, ack->report.accepted_seq, active_left_ms,`\
  현재 세션의 주소, 직전에 접수한 목표 순번 1과 기존 남은 시간 118 ms를 [기존 판정 함수](../../shared/drive_target_time.h#L31-L43)에 넘긴다.

- **44행**　`&set->command, transit_ms);`\
  같은 호출의 나머지 두 인자는 새 목표와 그 목표에서 차감할 21 ms다. 세션이 일치하고 목표 2가 더 최신이므로 167에서 21을 빼 `ACCEPT`와 146 ms가 반환된다. 새 목표의 남은 시간이 소진됐다면 `IGNORE`다.

- **45행**　`}`\
  검사 함수의 끝이다. 실제 목표를 교체하거나 모터 출력을 바꾸는 처리는 호출부에 남겨 둔다.

- **47행**　`#endif`\
  6행의 기능 선택 조건을 닫는다.

- **48행**　`#endif`\
  1행의 중복 포함 방지 조건을 닫는다.

## 같은 SET을 늦게 받으면

기존 기한이 0 ms 남았다면 ⑦ 35~36행에서 `EXPIRED`로 끝난다. 아직 118 ms가 남았지만 기준 회신 번호가 틀렸다면 `IGNORE`다. 번호와 시간이 모두 맞아 새 목표에 146 ms가 남았다면 `ACCEPT`다. 이때 118과 146을 더하지 않는다. 새 목표의 기한이 이전 목표의 기한을 대체한다.

[PC 통합 검사](stage2_check.md)에서 대기 요청, 종료 보고, 시계 순환과 지연 경계를 확인한다. 실제 STM32와 ESP32에서 측정한 시계 오차는 아직 없다.
