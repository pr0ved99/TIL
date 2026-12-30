# 3-1 · drive_owner.h 한 줄씩 읽기

[저장본](../../esp32_wifi_link/main/drive_owner.h) · [동작 예시](owner.md) · [예약](#예약) · [목표 허용](#목표-허용) · [권한 회수](#권한-회수) · [회신 반영](#회신-반영)

행 번호는 저장한 `drive_owner.h`의 첫 `#ifndef`를 1행으로 센다. 코드의 빈 줄만 생략했다. 아래 함수 이름을 보면 어떤 상태를 읽고 쓰는지 먼저 살펴보자.

| 이름 | 예시 값 | 쓰는 곳 |
|---|---|---|
| `s->slot.ws_session_id` | 7 | ESP32가 실제 연결을 구분한다. 46행에서 지운다. |
| `s->slot.control_id` | 1 | 이번 연결에 발급한 권한 번호다. 46행에서 지운다. |
| `s->session.session_id` | 1 | 같은 번호를 통신에도 사용한다. 61행까지 남아 종료 보고를 대조한다. |
| `s->slot.next_control_id` | 2 | 다음 예약에 발급할 번호다. 46행과 61행을 지나도 남는다. |

## 자료형

[1~20행 원문](../../esp32_wifi_link/main/drive_owner.h#L1-L20)

- **1행**　`#ifndef TMR_ESP_DRIVE_OWNER_H`\
  이 파일을 앞에서 이미 읽었는지 전처리기가 확인한다. 이 매크로가 아직 없을 때만 아래 정의를 읽는다.
- **2행**　`#define TMR_ESP_DRIVE_OWNER_H`\
  첫 번째 포함에서 표시를 남긴다. 같은 C 파일이 다른 헤더를 거쳐 다시 포함해도 enum과 구조체가 두 번 정의되지 않는다.
- **4행**　`#include "wifi_control_owner.h"`\
  ESP32에 이미 있는 번호 발급기 `wifi_control_owner_t`와 예약·대조·회수 함수를 가져온다. 함수 본문은 `wifi_control_owner.c`에 있다.
- **5행**　`#include "../../shared/drive_feedback_history.h"`\
  `main`에서 두 단계 올라가 `03_Firmware/shared`의 ⑧ 회신 기록을 가져온다. 이 헤더를 통해 세션 대조와 종료 보고 판정도 사용한다.
- **7행**　`#if TMR_TRACK183_ENABLED`\
  통합 주행 기능을 켠 구성에서만 아래 DV1 제어권 자료형과 함수를 컴파일한다.
- **9행**　`typedef enum {`\
  서로 구별할 네 가지 상태에 이름을 붙인다. `enum` 값 중 한 시점에 하나만 사용한다.
- **10행**　`DRIVE_IDLE = 0,`\
  아무도 예약하지 않은 상태를 0으로 둔다. 구조체를 `{0}`으로 만들면 이 상태에서 시작한다.
- **11행**　`DRIVE_OPENING,`\
  한 주체가 시작 자리를 잡았다. STM32에서 BEGIN을 받았다는 정상 회신을 기다리므로 아직 속도 명령을 허용하지 않는다.
- **12행**　`DRIVE_ACTIVE,`\
  첫 정상 회신을 받아 해당 주체가 SET을 요청할 자격이 생겼다. 궤도가 실제로 움직이는지는 별도의 센서 기록에서 확인한다.
- **13행**　`DRIVE_CLOSING`\
  기존 주체의 권한은 사라졌지만, 종료 및 정지 확인이 남아 다음 주체도 시작할 수 없다.
- **14행**　`} drive_owner_phase_t;`\
  네 상태를 표현하는 자료형의 이름을 `drive_owner_phase_t`로 정한다. 주체의 종류를 나타내는 `drive_owner_t`와 역할이 다르다.
- **16행**　`typedef struct {`\
  연결 정보와 DV1 세션, 그 세션의 현재 단계를 하나의 구조체에 모은다.
- **17행**　`wifi_control_owner_t slot;`\
  `slot`은 ESP32 기동 번호, 다음 발급 번호, 현재 연결 번호와 제어 번호를 보관한다. 연결을 회수해도 다음 발급 번호는 보존된다.
- **18행**　`drive_session_id_t session;`\
  `session`에는 브라우저 또는 ROS 2라는 주체와 두 보드의 기동 번호, DV1 세션 번호가 있다. 종료 회신을 대조할 때까지 남긴다.
- **19행**　`drive_owner_phase_t phase;`\
  `phase`는 위 네 상태 중 현재 단계를 담는다. 이 값으로 같은 연결의 요청이라도 지금 받아도 되는지 구분한다.
- **20행**　`} drive_owner_state_t;`\
  구조체의 이름을 `drive_owner_state_t`로 정한다. 브라우저와 ROS 2 양쪽이 같은 인스턴스를 사용해야 중복 예약을 막을 수 있다.

## 예약

[22~34행 원문](../../esp32_wifi_link/main/drive_owner.h#L22-L34)

- **22행**　`/* One instance under s_stm_lock. Initialize slot once per ESP boot. */`\
  ESP32를 켤 때 `slot`을 한 번 초기화하고 접근할 때 `s_stm_lock`을 잡으라는 호출 규칙이다. 주석만으로 잠금이 걸리지는 않는다.
- **23행**　`static inline bool drive_owner_reserve(drive_owner_state_t *s, drive_owner_t owner,`\
  `drive_owner_reserve()`가 공유 상태의 주소 `s`와 시작을 요청한 주체 `owner`를 받는다. `bool`은 예약 성공 여부다. `static inline`이므로 헤더를 포함한 각 C 파일에서 이 함수를 쓸 수 있다.
- **24행**　`uint32_t client, uint32_t stm_boot, bool ready)`\
  `client`는 ESP32가 확인한 연결 번호, `stm_boot`는 상대 보드의 기동 번호다. `ready`는 호출부가 기존 준비 조건과 다른 실행 경로의 사용 여부를 확인한 결과다.
- **25행**　`{`\
  예약 함수 본문을 시작한다. 이제 요청이 유효한지 검사하고 성공한 경우에만 상태를 바꾼다.
- **26행**　`if (!s || !ready || s->phase != DRIVE_IDLE || !s->slot.boot_id || !stm_boot ||`\
  `||` 앞뒤 중 하나라도 참이면 거부한다. 상태 주소가 없으면 뒤의 `s->` 접근을 건너뛴다. 준비가 안 됐거나 이미 사용 중이거나 두 기동 번호 중 하나라도 0이어도 거부한다.
- **27행**　`(owner != DRIVE_OWNER_BROWSER && owner != DRIVE_OWNER_ROS2)) return false;`\
  `owner`가 브라우저와도 다르고 ROS 2와도 다르면 앞 행의 거부 조건이 성립한다. `NONE`이나 정의하지 않은 값으로는 예약할 수 없다.
- **29행**　`uint32_t id;`\
  기존 번호 발급 함수가 성공했을 때 돌려줄 32비트 세션 번호를 보관할 지역 변수다.
- **30행**　`if (wifi_control_owner_reserve(&s->slot, client, &id) != WIFI_OWNER_OK) return false;`\
  `&s->slot`과 `&id`로 실제 저장 위치를 넘긴다. 빈 연결 번호, 사용 중인 자리, 번호 소진 등의 이유로 발급이 실패하면 `id`를 읽지 않고 끝낸다.
- **31행**　`s->session = (drive_session_id_t){owner, s->slot.boot_id, stm_boot, id};`\
  `(drive_session_id_t){...}`로 구조체 한 개를 만든다. 선언 순서대로 주체, ESP32 기동, STM32 기동, 새 제어 번호다. 예시에서 브라우저 연결 7은 DV1 세션 1을 받는다.
- **32행**　`s->phase = DRIVE_OPENING;`\
  예약 직후의 단계를 `OPENING`으로 바꾼다. 이 시점부터 다른 주체가 26행을 통과할 수 없다.
- **33행**　`return true;`\
  호출부에 예약 성공을 알린다. BEGIN 전송과 그에 대한 응답은 다음 처리에서 맡는다.
- **34행**　`}`\
  예약 함수를 닫는다. 실패로 끝난 호출은 다음 주체를 위한 대기 요청을 남기지 않는다.

## 목표 허용

[36~41행 원문](../../esp32_wifi_link/main/drive_owner.h#L36-L41)

- **36행**　`static inline bool drive_owner_can_set(const drive_owner_state_t *s, uint32_t client,`\
  `drive_owner_can_set()`은 상태와 연결 번호로 SET 자격을 검사한다. `const`가 붙어 이 포인터를 통해 상태를 변경할 수 없다.
- **37행**　`const drive_session_id_t *id)`\
  `id`는 이번 요청이 참조하는 DV1 세션 식별자 주소다. 29행의 정수 `id`와는 다른 함수에 속하며 자료형도 다르다.
- **38행**　`{`\
  SET 자격을 묻는 함수의 본문이다. 다음 두 행의 모든 조건이 참이어야 성공한다.
- **39행**　`return s && s->phase == DRIVE_ACTIVE && drive_session_matches(&s->session, id) &&`\
  상태가 존재하고 `ACTIVE`이며 주체·양쪽 기동 번호·세션 번호가 일치해야 한다. `id`가 비어 있으면 `drive_session_matches()`가 거짓을 반환해 40행을 건너뛴다.
- **40행**　`wifi_control_owner_matches(&s->slot, id->esp_boot, client, id->session_id);`\
  같은 브라우저라도 실제 연결 번호가 달라지면 거부한다. 예를 들어 창 8이 창 7의 DV1 세션 1을 그대로 보냈을 때 이 대조에서 걸린다.
- **41행**　`}`\
  자격 검사를 마친다. 실제 명령의 시간·순번·범위는 이어서 2단계 함수에서 확인한다.

## 권한 회수

[43~48행 원문](../../esp32_wifi_link/main/drive_owner.h#L43-L48)

- **43행**　`static inline void drive_owner_close(drive_owner_state_t *s)`\
  `drive_owner_close()`는 현재 세션의 새 목표를 차단하는 함수다. `void`라서 호출부에 결과값을 돌려주지 않는다.
- **44행**　`{`\
  회수 처리의 시작이다. 사용자 해제, 입력 만료 또는 채택된 종료 보고를 처리할 때 이 함수를 호출한다.
- **45행**　`if (!s || s->phase == DRIVE_IDLE) return;`\
  상태가 없거나 이미 비어 있으면 바로 돌아간다. 정상적으로 빈 자리를 정지 확인 대기로 바꾸지 않는다.
- **46행**　`wifi_control_owner_revoke(&s->slot);`\
  기존 회수 함수는 `slot` 안의 현재 연결 번호와 제어 번호만 0으로 지운다. 다음 발급 번호와 별도 보관한 `session`은 계속 유효하다.
- **47행**　`s->phase = DRIVE_CLOSING;`\
  `CLOSING`으로 바꿔 양쪽 모두의 SET과 다음 시작을 막는다. 같은 함수를 한 번 더 불러도 새 권한은 생기지 않는다.
- **48행**　`}`\
  회수를 마친다. 이 함수에는 UART 전송이나 PWM 제어 코드가 없으므로 호출부가 별도로 정지 처리를 실행해야 한다.

## 회신 반영

[50~71행 원문](../../esp32_wifi_link/main/drive_owner.h#L50-L71)

- **50행**　`/* Use accepted history only. Pass NULL until post-end stillness is verified. */`\
  ⑧에서 대조를 마친 회신만 사용한다. 종료 이후의 정지 표본이 확인되기 전에는 세 번째 인자에 `NULL`을 전달한다.
- **51행**　`static inline void drive_owner_sync(drive_owner_state_t *s, const drive_feedback_history_t *h,`\
  `drive_owner_sync()`가 수정할 제어권 상태와 읽기 전용 회신 기록을 받는다. `h`는 현재 세션에서 채택한 회신들을 관리한다.
- **52행**　`const drive_session_id_t *still)`\
  `still`은 ESP32가 종료 후 정지 표본까지 확인한 세션의 식별자다. 호출부가 표본을 검사해 얻은 별도 사본을 가리켜야 한다.
- **53행**　`{`\
  회신에 따라 예약을 확정하거나, 종료 중인 세션을 정리하는 본문이 시작된다.
- **54행**　`if (!s || !h || !h->last.reply_seq || s->phase == DRIVE_IDLE) return;`\
  상태 또는 기록이 없거나 아직 채택된 회신 번호가 없거나 이미 `IDLE`이면 무시한다. 뒤늦은 회신이 새 예약을 만들 수 없다.
- **55행**　`const drive_feedback_t *r = &h->last.report;`\
  `&h->last.report`로 가장 최근에 채택한 보고의 주소를 가져온다. `r`을 통해 접수·적용 순번과 상태·사유를 읽는다.
- **56행**　`if (!drive_session_matches(&s->session, &r->session)) return;`\
  현재 보관 중인 세션과 회신이 가리키는 세션의 네 필드를 대조한다. 브라우저 세션 1의 늦은 종료가 ROS 2 세션 2를 닫지 못하게 한다.
- **58행**　`if (r->end_reason != DRIVE_END_NONE) {`\
  종료 사유가 `NONE`이 아니면 종료 처리를 먼저 한다. STM32가 먼저 기한 만료나 오류를 보고한 경우에도 이 분기로 들어온다.
- **59행**　`drive_owner_close(s);`\
  기존 주체의 권한을 즉시 회수한다. 아직 `OUTPUT_OFF`만 왔어도 새 목표를 허용하지 않는다.
- **60행**　`if (drive_end_stop_reported(&s->session, r) && drive_session_matches(&s->session, still)) {`\
  왼쪽 함수는 같은 세션의 `STOPPED`와 종료 사유, 접수·적용 순번 관계를 검사한다. 오른쪽 함수는 ESP32의 독립적인 정지 확인도 같은 세션에 속하는지 검사한다. 둘 다 참이어야 한다.
- **61행**　`s->session = (drive_session_id_t){0};`\
  종료 확인이 끝난 세션의 식별자를 0으로 비운다. 발급기 `slot`을 초기화하지 않으므로 다음 세션 번호는 계속 증가한다.
- **62행**　`s->phase = DRIVE_IDLE;`\
  다음 시작 요청을 심사할 수 있도록 `IDLE`로 돌린다. 실제 예약은 새 요청이 26~30행을 통과할 때 일어난다.
- **63행**　`}`\
  두 종류의 정지 근거를 모두 확인한 경우의 처리를 마친다. 하나라도 빠지면 59행에서 바꾼 `CLOSING`이 유지된다.
- **64행**　`} else if (s->phase == DRIVE_OPENING && h->last.kind == 'A' &&`\
  종료 사유가 없을 때, 현재가 `OPENING`이고 최신 회신이 직접 응답 `A`인지 검사한다. `CLOSING`이면 늦은 응답을 받아도 이 분기를 건너뛴다.
- **65행**　`h->ack_seq == 1U && h->last.reply_seq == 1U && r->state == DRIVE_REPLY_NONE) {`\
  ⑧에 저장된 직접 회신 번호와 최신 회신 번호가 모두 1이고 보고 상태가 `NONE`인지 확인한다. 첫 BEGIN 요청 번호와 CRC 대조는 앞서 ⑥과 ⑧에서 끝났다.
- **66행**　`s->phase = DRIVE_ACTIVE;`\
  정상 시작이 확인된 세션만 `ACTIVE`로 바꾼다. 이때부터 39~40행의 SET 자격 검사를 통과할 수 있다.
- **67행**　`}`\
  시작 회신 분기를 닫는다. 이미 활성인 세션이 일시 정지 `STOPPED,NONE`을 보고하면 어느 분기도 상태를 바꾸지 않는다.
- **68행**　`}`\
  회신 반영을 마친다. 다음 회신이나 정지 표본이 들어올 때 같은 함수를 다시 부를 수 있다.
- **70행**　`#endif`\
  7행에서 연 TRK183 조건부 컴파일 구간을 닫는다.
- **71행**　`#endif`\
  1행에서 연 헤더 중복 포함 방지 구간을 닫는다.
