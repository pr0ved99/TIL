# 범용 주행 3단계 · 바뀐 펌웨어 한 줄씩 읽기

**현행 소스**　[주행 코드 대조표](../../TRK183_Drive_Names_ko.md) · [현재 PI 계산을 한 줄씩 읽기](drive_pi_walkthrough.md)　아래 예제의 행 번호와 코드 링크는 3단계 당시의 파일을 따른다.

[동작 흐름](drive_runtime.md) · [기존 코드와 새 코드](drive_runtime_changes.md)

**읽기 기준**　이 문서의 코드는 3단계 설치판 `249fbff8` 기준이다. 이후 변경한 목표 갱신과 종료 처리는 [4단계 수정 전후 비교](target_expiry.md)에서 확인한다.

코드 옆 번호는 저장본의 행이다. 새 파일의 비어 있지 않은 모든 행과 기존 파일에서 추가·교체한 행을 읽는다. 삭제한 부분과 문맥은 변경 전후 문서에 있다. 브라우저 코드는 ESP32에 내장된 C 문자열 형태다.

## [bench_ws_parser.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc)

WebSocket 본문을 요청 하나로 해석한다. pv_receive가 받은 문자열을 pv_admit_locked가 쓸 후보로 바꾼다.

### [bench_ws_parser.inc 7~17행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L7-L17)

- **10행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **11행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **12행**　`bool dv1, has_age;`\
  DV1 명령 여부와 원본 나이 필드 존재를 구분한다.
- **13행**　`int16_t cps[2];`\
  부호가 있는 좌우 목표 두 개를 담는다.
- **14행**　`uint32_t age_ms;`\
  ROS 입력 경과시간을 ms로 저장한다.

### [bench_ws_parser.inc 84~93행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L84-L93)

- **87행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **88행**　`else if (take_literal(&cursor, "BV,DV1_RUN")) { msg.dv1=true; msg.op=PV_LINK; }`\
  시작 문자열을 새 PI 경로로 분류한다.
- **89행**　`else if (take_literal(&cursor, "BV,DV1_SET")) { msg.dv1=true; msg.op=PV_HOLD; }`\
  실시간 목표 문자열을 SET 후보로 분류한다.
- **90행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [bench_ws_parser.inc 132~150행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_ws_parser.inc#L132-L150)

- **135행**　`if (msg.dv1 && msg.op == PV_HOLD) {`\
  DV1 실시간 목표 전용 문법을 적용한다.
- **136행**　`for (unsigned i=0; i<2; ++i) {`\
  왼쪽 다음 오른쪽 순으로 읽는다.
- **137행**　`if (!take_literal(&cursor, i ? ",r=" : ",l=")) return false;`\
  필드 이름과 구분자를 확인한다.
- **138행**　`bool negative = take_literal(&cursor, "-");`\
  음수 표시를 분리한다.
- **139행**　`uint32_t magnitude;`\
  수치 크기는 부호 없이 먼저 읽는다.
- **140행**　`if (!take_u32_field(&cursor, "", &magnitude) || magnitude > 8000U ||`\
  유효한 10진 정수와 최대 8000을 요구한다.
- **141행**　`(negative && !magnitude)) return false;`\
  음수 0을 거절한다.
- **142행**　`msg.cps[i] = negative ? -(int)magnitude : (int)magnitude;`\
  검사 후 부호를 적용한다.
- **143행**　`}`\
  이 처리 범위를 닫는다.
- **144행**　`msg.has_age = *cursor != 0;`\
  나이 필드 생략과 0 ms를 구분한다.
- **145행**　`if (msg.has_age && (!take_u32_field(&cursor,",age=",&msg.age_ms) || msg.age_ms >= 200U))`\
  필드가 있으면 0~199 ms만 허용한다.
- **146행**　`return false;`\
  형식이나 시간이 틀리면 거절한다.
- **147행**　`} else if (msg.op == PV_HOLD) {`\
  일반 HOLD는 기존 시험 형식으로 계속 읽는다.

## [bench_owner.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc)

동시에 하나의 제어권만 관리한다. 소켓의 요청과 표 발행 시각을 보드 상태에 대조한 후 시작 또는 갱신 함수에 맡긴다.

### [bench_owner.inc 24~59행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L24-L59)

- **27행**　`#include "../drive_owner.h"`\
  제어권 전이 함수를 먼저 보이게 한다.
- **28행**　`#include "../../../shared/drive_next_set.h"`\
  다음 SET을 마지막 A로 묶어 조립하는 함수를 가져온다.
- **30행**　`static struct {`\
  소유권과 입출력 이력을 한 구조체에 모은다.
- **31행**　`drive_owner_state_t owner;`\
  예약·활성·닫기 상태와 제어권을 저장한다.
- **32행**　`drive_begin_t begin;`\
  확정된 시작 설정이다.
- **33행**　`drive_feedback_history_t history;`\
  요청과 A·E 대응 관계를 기억한다.
- **34행**　`uint32_t peer_boot;  /* Only a verified DV1 peer may set this. TRK183 MATCH is insufficient. */`\
  새 형식을 지원하는 STM 기동 번호다.
- **35행**　`struct {`\
  아직 확정하지 않은 시작 요청을 따로 둔다.
- **36행**　`drive_begin_t begin;`\
  접수한 계획의 복사본이다.
- **37행**　`drive_owner_t owner;`\
  소켓이 지정한 요청 출처다.
- **38행**　`uint32_t client;  /* zero means no request */`\
  0이면 대기 중인 시작이 없다.
- **39행**　`uint64_t queued_at;`\
  대기 시간의 시작점이다.
- **40행**　`} request;`\
  대기 요청 전체를 request로 묶는다.
- **41행**　`uint64_t sent_at;`\
  가장 최근 UART 송신 시각이다.
- **42행**　`struct {`\
  이번 세션의 속도 갱신과 정지 증거를 묶는다.
- **43행**　`uint32_t client, selection, seq, tick, first;`\
  연결 번호, 선택 번호, 목표 순번, 관측 시각 두 개를 둔다.
- **44행**　`uint64_t issued, received, end_at;`\
  표 발행, 수신, 종료 관측 시각이다.
- **45행**　`int64_t left, right;`\
  정지 판정용 좌우 누적값이다.
- **46행**　`track183_plan_t plan;`\
  시작한 축과 계획을 기억한다.
- **47행**　`drive_timed_target_t target;`\
  대기할 좌우 목표와 기한이다.
- **48행**　`unsigned quiet;`\
  정지로 인정한 TEL 개수다.
- **49행**　`bool queued, release, complete, armed;`\
  목표 대기, 반납 요청, 종료 확인, ARM 관측을 구분한다.
- **50행**　`} stream;`\
  갱신 자료 전체를 stream으로 묶는다.
- **51행**　`const char *failure;`\
  실패가 발생한 이유를 보관한다.
- **52행**　`} s_dv1;`\
  위 상태의 파일 내부 이름이다.
- **54행**　`static inline bool drive_queue_begin_locked(drive_owner_t owner, uint32_t client,`\
  시작 요청 함수의 인자로 소유자와 연결을 정한다.
- **55행**　`bool ready, char surface,`\
  준비 판정과 환경을 받는다.
- **56행**　`const drive_start_config_t *config);`\
  불변 PI 설정을 받는다.

### [bench_owner.inc 61~67행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L61-L67)

- **64행**　`if (id) drive_abort_locked(id == s_dv1.stream.client ? 0 : id, "owner_closed");`\
  닫힌 창이 현재 제어권자이면 출처에 관계없이 취소한다.

### [bench_owner.inc 108~118행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L108-L118)

- **111행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **112행**　`if (s_dv1.owner.phase == DRIVE_ACTIVE || s_dv1.owner.phase == DRIVE_OPENING)`\
  시작 또는 활성 단계의 DV1에 한해 ARM 표식을 본다.
- **113행**　`return !strcmp(t->state,"ARMED") && t->encoder_arm_valid &&`\
  ARMED와 유효한 엔코더 표식을 요구한다.
- **114행**　`t->encoder_arm_seq == s_dv1.begin.base + 1U;`\
  이번 BEGIN의 다음 번호가 맞아야 한다.
- **115행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [bench_owner.inc 284~292행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L284-L292)

- **287행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **288행**　`session->issued = ticket.issued_ms;`\
  발급 시각을 보관해 표가 이동한 시간도 기한에서 뺀다.
- **289행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [bench_owner.inc 294~313행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L294-L313)

- **297행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **298행**　`#include "drive_input.inc"`\
  입력 어댑터를 제어권 검사 뒤에 배치한다.
- **299행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **306행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **307행**　`if (msg->dv1 || (msg->op == PV_RELEASE && s_dv1.stream.client == session->id))`\
  DV1 명령과 현재 소유자의 해제를 분리한다.
- **308행**　`return drive_input_locked(session, msg);`\
  공통 속도 입력으로 보낸다.
- **309행**　`if (session->ros) return false;`\
  ROS 소켓에서 기존 수동 시험을 선택하지 못하게 한다.
- **310행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

## [drive_input.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_input.inc)

PI 설정을 한 번 확정하고 후속 입력의 허용 범위를 검사한다. pv_admit_locked에서 검사를 통과한 연결이 BEGIN 대기열이나 최신 목표 한 칸을 채운다.

### [drive_input.inc 1~70행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_input.inc#L1-L70)

- **1행**　`/* A disabled browser axis has no settings in TX1. Give it minimum nonzero`\
  화면에서 끈 축에는 기존 TX1 설정값이 없다.
- **2행**　`* wire limits and forbid every nonzero target for that axis at admission. */`\
  전송용 최소값만 채우고 그 축의 비영 목표는 거절한다.
- **3행**　`static drive_pi_axis_t drive_axis(const track183_plan_t *p, unsigned i)`\
  화면 한 축의 PI 설정을 공통 형식으로 변환한다.
- **4행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **5행**　`if (!p->sign[i]) return (drive_pi_axis_t){.launch_pm=1,.cap_pm=1,.ff_auto=true};`\
  정지 축은 전송 형식이 요구하는 최소 기동값과 상한만 둔다.
- **6행**　`bool custom = p->text[0] == 'W';`\
  W 형식은 좌우 게인을 따로 가진다.
- **7행**　`bool automatic = !custom || p->ff_pm[i] == TRK_AUTO;`\
  사용자 지정 FF가 없으면 자동을 쓴다.
- **8행**　`return (drive_pi_axis_t){`\
  한 축의 설정을 값으로 반환한다.
- **9행**　`.launch_pm=p->launch[i], .cap_pm=p->cap[i],`\
  기동과 상한을 같은 천분율로 옮긴다.
- **10행**　`.kp_milli=custom ? p->axis_kp[i] : p->kp,`\
  개별 또는 공통 비례 게인을 선택한다.
- **11행**　`.ki_milli=custom ? p->axis_ki[i] : p->ki,`\
  개별 또는 공통 적분 게인을 선택한다.
- **12행**　`.ff_auto=automatic, .ff_pm=automatic ? 0U : p->ff_pm[i]`\
  자동 FF일 때는 직접 입력값을 0으로 비운다.
- **13행**　`};`\
  구조체 초기화를 마친다.
- **14행**　`}`\
  이 처리 범위를 닫는다.
- **16행**　`static bool drive_input_locked(wifi_ws_session_t *s, const pv_message_t *m)`\
  한 연결에서 들어온 시작·갱신·종료 요청을 분기한다.
- **17행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **18행**　`if (!preview_session_locked(s,m->boot,m->session,m->request)) return false;`\
  살아 있는 연결과 올바른 기동 번호·요청 순서를 확인한다.
- **19행**　`const drive_owner_t source = s->ros ? DRIVE_OWNER_ROS2 : DRIVE_OWNER_BROWSER;`\
  연결한 주소를 기준으로 출처를 지정한다.
- **20행**　`const uint64_t now = wifi_control_now();`\
  판정 기준은 ESP32의 현재 시간이다.
- **21행**　`if (m->op == PV_RELEASE) {`\
  종료 요청을 먼저 처리한다.
- **22행**　`if (m->selection != s_dv1.stream.selection) return false;`\
  다른 선택 번호로 보낸 종료는 거절한다.
- **23행**　`s_dv1.stream.queued = false;`\
  아직 보내지 않은 목표를 버린다.
- **24행**　`s_dv1.stream.release = true;`\
  다음 UART 처리 때 END를 보내도록 표시한다.
- **25행**　`if (s_dv1.request.client || s_dv1.owner.phase == DRIVE_OPENING)`\
  시작 예약 또는 첫 A 대기인지 본다.
- **26행**　`drive_abort_locked(0,"early_release");`\
  시작 중 취소에는 별도 차단 경로를 사용한다.
- **27행**　`else if (s_dv1.owner.phase == DRIVE_ACTIVE)`\
  이미 활성 세션이면 종료 절차로 보낸다.
- **28행**　`drive_owner_close(&s_dv1.owner);`\
  더 이상 SET을 받을 수 없게 한다.
- **29행**　`} else if (m->op == PV_LINK) {`\
  시작을 요청한 경우다.
- **30행**　`const track183_plan_t *p = &m->plan.track;`\
  W 등에서 풀어낸 계획을 가리킨다.
- **31행**　`if (p->mode != 'I' || m->request != 1U || !pv_take_ticket_locked(s,m)) return false;`\
  PI, 첫 요청 번호, 발급된 일회용 표가 필요하다.
- **32행**　`if (s->ros && (strncmp(p->text,"WGI",3) || !p->sign[0] || !p->sign[1])) return false;`\
  ROS 2는 지면용 W 설정과 양쪽 축을 모두 요구한다.
- **33행**　`const bool automatic = p->text[0] != 'W' || p->i_minus_pm == TRK_AUTO;`\
  적분 제한의 자동 선택을 구분한다.
- **34행**　`drive_start_config_t cfg = {`\
  이번 세션에서만 사용할 설정을 만든다.
- **35행**　`.mode=DRIVE_MODE_PI, .left=drive_axis(p,0), .right=drive_axis(p,1),`\
  제어 모드를 고정하고 양쪽 축 설정을 조립한다.
- **36행**　`.boost_ms=p->boost_ms, .time_limit_s=p->seconds, .auto_i_limits=automatic,`\
  기동 시간, 총 시간과 자동 제한 여부를 옮긴다.
- **37행**　`.i_minus_pm=automatic ? 0 : p->i_minus_pm, .i_plus_pm=automatic ? 0 : p->i_plus_pm`\
  직접 지정한 경우에만 양·음 적분 제한을 전달한다.
- **38행**　`};`\
  구조체 초기화를 마친다.
- **39행**　`if (!drive_queue_begin_locked(source,s->id,true,p->text[1],&cfg)) return false;`\
  검증된 설정을 기존 BEGIN 대기열에 넣는다.
- **40행**　`memset(&s_dv1.stream,0,sizeof s_dv1.stream);`\
  새 세션에서 앞선 목표와 정지 증거를 지운다.
- **41행**　`s_dv1.stream.client = s->id;`\
  연결 번호를 기록한다.
- **42행**　`s_dv1.stream.selection = m->request;`\
  시작 요청 번호를 선택 번호로 쓴다.
- **43행**　`s_dv1.stream.plan = *p;`\
  이후 입력을 제한할 초기 계획을 고정한다.
- **44행**　`s_dv1.stream.received = now;`\
  입력 기한을 시작한다.
- **45행**　`s_dv1.failure = NULL;`\
  이전 실패 메시지를 지운다.
- **46행**　`} else {`\
  여기부터는 실시간 속도 갱신이다.
- **47행**　`if (s->ros != m->has_age) return false;`\
  ROS 2만 원본 메시지의 나이를 붙여야 한다.
- **48행**　`if (s_dv1.stream.client != s->id || m->selection != s_dv1.stream.selection ||`\
  현재 연결과 선택 번호가 같은지 확인한다.
- **49행**　`s_dv1.begin.session.owner != source ||`\
  시작 때 정한 출처가 그대로인지 본다.
- **50행**　`!drive_owner_can_set(&s_dv1.owner,s->id,&s_dv1.begin.session) ||`\
  제어권이 활성이고 요청자의 세션과 일치해야 한다.
- **51행**　`now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS ||`\
  늦은 메시지로 끊긴 세션을 연장하지 않는다.
- **52행**　`!dry44_inputs_locked(now) || !pv_take_ticket_locked(s,m)) return false;`\
  보드 상태와 일회용 표를 함께 검사한다.
- **53행**　`for (unsigned i=0; i<2; ++i) {`\
  각 축의 목표를 따로 확인한다.
- **54행**　`if (s->ros && (m->cps[i] < -500 || m->cps[i] > 500)) return false;`\
  ROS 2 모형의 ±500 CPS 범위를 ESP에서도 검사한다.
- **55행**　`int sign = s_dv1.stream.plan.sign[i];`\
  시작한 방향과 정지 축을 읽는다.
- **56행**　`if (m->cps[i] && (!sign || (!s->ros && sign*m->cps[i] < 0))) return false;`\
  정지 축을 켜거나 브라우저에서 방향을 뒤집는 입력을 거절한다.
- **57행**　`}`\
  이 처리 범위를 닫는다.
- **58행**　`s_dv1.stream.target = (drive_timed_target_t){`\
  기한이 포함된 하나의 좌우 목표를 만든다.
- **59행**　`.update={.session=s_dv1.begin.session,.target_seq=++s_dv1.stream.seq,`\
  세션을 연결하고 목표 순번을 한 번 증가시킨다.
- **60행**　`.target={m->cps[0],m->cps[1]}},`\
  좌우 정수 CPS를 함께 복사한다.
- **61행**　`.remaining_ms=DRIVE_TARGET_VALID_MS - m->age_ms`\
  원본 메시지가 이미 사용한 시간을 뺀다.
- **62행**　`};`\
  구조체 초기화를 마친다.
- **63행**　`s_dv1.stream.issued = s->issued;`\
  일회용 표 발행부터의 지연을 추후 계산한다.
- **64행**　`s_dv1.stream.received = now;`\
  가장 최근 입력을 수락한 시각이다.
- **65행**　`s_dv1.stream.queued = true;`\
  전송할 최신 목표 한 개만 유지한다.
- **66행**　`}`\
  이 처리 범위를 닫는다.
- **67행**　`s->last_request_id = m->request;`\
  다음 순번 검사의 기준을 바꾼다.
- **68행**　`s->last_accepted_ms = now;`\
  연결의 마지막 수락 시각도 갱신한다.
- **69행**　`return true;`\
  ESP32가 요청을 맡았음을 반환한다.
- **70행**　`}`\
  이 처리 범위를 닫는다.

## [drive_begin_tx.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc)

BEGIN을 한 번 보내고 이력을 기록한다. 기존 UART 태스크가 history183_line_locked에 전량 전달된 줄을 넘긴다.

### [drive_begin_tx.inc 1~11행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L1-L11)

- **1행**　`/* Keep the original CRC and the reserved base together in read-only history. */`\
  무선 이력에도 원본 CRC와 기준 번호를 함께 둔다.
- **2행**　`static void drive_record_locked(const char *line, size_t len)`\
  유효한 한 줄을 읽기 전용 기록에 추가한다.
- **3행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **4행**　`char record[LINK44_SIZE + 16];`\
  접두어까지 넣을 버퍼를 준비한다.
- **5행**　`int n = snprintf(record,sizeof record,"DV,%" PRIu32 ",%.*s",s_dv1.begin.base,(int)len,line);`\
  DV와 기준 번호 다음에 원본 한 줄을 붙인다.
- **6행**　`if (n > 0 && (size_t)n < sizeof record) history183_line_locked(record);`\
  잘리지 않은 경우에만 기록한다.
- **7행**　`}`\
  이 처리 범위를 닫는다.

### [drive_begin_tx.inc 106~112행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L106-L112)

- **109행**　`if (written == n) drive_record_locked(line,(size_t)n-1U);`\
  전량 전달된 BEGIN부터 이력에 남긴다.

## [drive_exchange.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc)

회신 대조와 목표 갱신, 제어권 반납을 처리한다. UART 수신과 주기 처리에서 동일한 회신 이력을 보고 다음 요청과 화면 상태를 결정한다.

### [drive_exchange.inc 1~127행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_exchange.inc#L1-L127)

- **1행**　`/* UART task only. RX has already consumed LF. The match includes both boot`\
  UART 태스크가 줄바꿈을 제거한 뒤 호출한다.
- **2행**　`* numbers, source, session, request number, request CRC and reply order. */`\
  기동·출처·세션·요청 번호와 CRC·회신 순서를 모두 대조한다.
- **3행**　`static void drive_feedback_line(const char *line)`\
  수신한 FEEDBACK의 유효성을 검사해 제어권을 갱신한다.
- **4행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **5행**　`char wire[LINK44_SIZE];`\
  공통 디코더에 전달할 임시 줄을 준비한다.
- **6행**　`size_t n = strlen(line);`\
  현재 문자 수를 구한다.
- **7행**　`if (n >= sizeof wire - 1U) return;`\
  끝에 LF를 추가할 공간을 남긴다.
- **8행**　`memcpy(wire,line,n);`\
  원문을 복사한다.
- **9행**　`wire[n++] = '\n';`\
  제거한 LF를 복원한다.
- **10행**　`xSemaphoreTake(s_stm_lock,portMAX_DELAY);`\
  다른 태스크의 상태 변경을 잠시 막는다.
- **11행**　`const uint64_t now = wifi_control_now();`\
  기한 비교 시각을 가져온다.
- **12행**　`drive_feedback_history_t *h = &s_dv1.history;`\
  이번 세션의 회신 이력을 가리킨다.
- **13행**　`if (s_dv1.owner.phase != DRIVE_IDLE &&`\
  닫힌 세션의 늦은 회신은 건너뛴다.
- **14행**　`(!h->pending.tx || now - s_dv1.sent_at < WIFI_CONTROL_ACK_MS) &&`\
  A 대기 중이면 전송 후 150 ms 미만이어야 한다.
- **15행**　`drive_receive_feedback(&s_dv1.begin,h,wire,n,(uint32_t)now) != DRIVE_MATCH_IGNORE) {`\
  공통 대조기가 인정한 회신만 사용한다.
- **16행**　`drive_record_locked(line,n-1U);`\
  유효한 원문을 무선 이력에 남긴다.
- **17행**　`drive_owner_sync(&s_dv1.owner,h,NULL);`\
  검증된 첫 A로 활성화하고 종료 사유가 오면 닫기 시작한다.
- **18행**　`if (h->last.report.end_reason && !s_dv1.stream.end_at) {`\
  종료 신호를 처음 본 때만 관측을 시작한다.
- **19행**　`s_dv1.stream.release = s_dv1.stream.queued = false;`\
  종료 이후 목표나 END를 또 보내지 않는다.
- **20행**　`s_dv1.stream.end_at = now;`\
  종료 확인 기한을 시작한다.
- **21행**　`s_dv1.stream.tick = s_stm_telemetry.t_ms;`\
  종료 이전 TEL을 새 표본으로 세지 않는다.
- **22행**　`}`\
  이 처리 범위를 닫는다.
- **23행**　`}`\
  이 처리 범위를 닫는다.
- **24행**　`xSemaphoreGive(s_stm_lock);`\
  공유 상태를 다른 태스크에 돌려준다.
- **25행**　`}`\
  이 처리 범위를 닫는다.
- **27행**　`/* The matching STOPPED event and two fresh, unchanged TELs are independent`\
  STM32 정지 보고와 별개의 TEL 두 건이 필요하다.
- **28행**　`* evidence. Neither silence nor elapsed time returns control to another user. */`\
  침묵만으로는 다음 제어권을 내주지 않는다.
- **29행**　`static void drive_still_locked(uint64_t now)`\
  세션의 정지 증거를 누적한다.
- **30행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **31행**　`const stm_telemetry_t *t = &s_stm_telemetry;`\
  마지막 STM32 상태 표본을 읽는다.
- **32행**　`drive_feedback_t *r = &s_dv1.history.last.report;`\
  대조한 최신 DV1 보고를 읽는다.
- **33행**　`bool estop = r->end_reason == DRIVE_END_ESTOP && !strcmp(t->state,"FAULT") &&`\
  종료 사유가 비상정지이고 MCU가 FAULT인지 확인한다.
- **34행**　`(!strcmp(t->reason,"ESTOP_ACTIVE") || !strcmp(t->reason,"ESTOP_LATCHED"));`\
  실제 비상정지 입력 또는 잠금이 유지 중일 때만 예외다.
- **35행**　`if (!t->valid || !t->encoder_valid || t->encoder_arm_valid ||`\
  TEL과 엔코더가 유효하고 ARM 표식이 내려갔는지 본다.
- **36행**　`t->t_ms - t->encoder_t_ms > 20U || now - t->rx_ms >= WIFI_CONTROL_TEL_MS ||`\
  표본 나이와 마지막 수신 이후 경과를 확인한다.
- **37행**　`t->last_seq != s_dv1.history.last.request_tx ||`\
  종료에 해당하는 UART 요청 번호까지 일치해야 한다.
- **38행**　`(!estop && strcmp(t->state,"DISARMED")) || !telemetry_is_stopped(t) ||`\
  비상정지 예외 외에는 DISARMED여야 하며 두 출력은 항상 0이어야 한다.
- **39행**　`t->left_cps || t->right_cps || pair41.restart || pair41.stm != r->session.stm_boot) {`\
  양쪽 CPS 0, 재시작 없음, 같은 STM 기동을 확인한다.
- **40행**　`s_dv1.stream.quiet = 0;`\
  한 조건이라도 틀리면 누적을 초기화한다.
- **41행**　`return;`\
  이번 표본으로 정지를 인정하지 않는다.
- **42행**　`}`\
  이 처리 범위를 닫는다.
- **43행**　`if (t->t_ms != s_dv1.stream.tick) {`\
  직전과 다른 시각인 경우만 센다.
- **44행**　`bool same = s_dv1.stream.quiet && t->t_ms - s_dv1.stream.tick == 100U &&`\
  이전 관측에서 정확히 100 ms 지났는지 본다.
- **45행**　`t->left_count == s_dv1.stream.left && t->right_count == s_dv1.stream.right;`\
  두 카운트도 직전과 같아야 한다.
- **46행**　`s_dv1.stream.quiet = same ? 2U : 1U;`\
  한 쌍이면 2, 새 출발이면 1로 둔다.
- **47행**　`s_dv1.stream.first = same ? s_dv1.stream.tick : t->t_ms;`\
  화면에서 검증할 첫 표본 시각을 고른다.
- **48행**　`s_dv1.stream.tick = t->t_ms;`\
  마지막 표본 시각을 기억한다.
- **49행**　`s_dv1.stream.left = t->left_count;`\
  왼쪽 카운트를 보관한다.
- **50행**　`s_dv1.stream.right = t->right_count;`\
  오른쪽 카운트를 보관한다.
- **51행**　`}`\
  이 처리 범위를 닫는다.
- **52행**　`if (s_dv1.stream.quiet == 2U && drive_end_stop_reported(&s_dv1.owner.session,r)) {`\
  두 TEL과 일치하는 세션의 종료 STOPPED를 함께 요구한다.
- **53행**　`drive_owner_sync(&s_dv1.owner,&s_dv1.history,&s_dv1.begin.session);`\
  정지 증거를 넘겨 기존 제어권을 회수한다.
- **54행**　`s_dv1.stream.complete = s_dv1.owner.phase == DRIVE_IDLE;`\
  실제로 IDLE이 되었는지 확인한다.
- **55행**　`memset(pv_offers,0,sizeof pv_offers);`\
  이전 세션에서 발행한 표를 모두 없앤다.
- **56행**　`}`\
  이 처리 범위를 닫는다.
- **57행**　`}`\
  이 처리 범위를 닫는다.
- **59행**　`static void drive_exchange_locked(void)`\
  UART 주기마다 종료 확인, 기한, END와 SET을 처리한다.
- **60행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **61행**　`const uint64_t now = wifi_control_now();`\
  이번 주기의 시각을 읽는다.
- **62행**　`drive_feedback_history_t *h = &s_dv1.history;`\
  대기 요청과 회신 이력을 참조한다.
- **63행**　`const drive_begin_t *b = &s_dv1.begin;`\
  시작 설정과 세션 기준을 참조한다.
- **64행**　`if (s_dv1.owner.phase == DRIVE_IDLE || s_dv1.owner.phase == DRIVE_OPENING ||`\
  아직 시작하지 않았거나 첫 회신 대기 중이면 BEGIN 처리에 맡긴다.
- **65행**　`s_dv1.failure) return;`\
  실패가 기록된 경로로 새 명령을 보내지 않는다.
- **66행**　`if (s_dv1.stream.end_at) {`\
  이미 종료 사유를 받았는지 확인한다.
- **67행**　`drive_still_locked(now);`\
  독립 정지 증거를 모은다.
- **68행**　`if (!s_dv1.stream.complete && now - s_dv1.stream.end_at >= 1200U)`\
  1.2초 안에 정지 확인이 끝나지 않았는지 본다.
- **69행**　`s_dv1.failure = "stop_timeout";`\
  타임아웃은 미확인으로 남긴다.
- **70행**　`return;`\
  종료 확인 중에는 다음 SET을 보내지 않는다.
- **71행**　`}`\
  이 처리 범위를 닫는다.
- **72행**　`if (h->pending.tx && now - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS) {`\
  150 ms를 채운 요청 대기를 검사한다.
- **73행**　`if (s_dv1.owner.phase == DRIVE_CLOSING) {`\
  이미 END를 기다리는 경우를 구분한다.
- **74행**　`s_dv1.failure = "end_timeout";`\
  종료 회신 누락을 기록한다.
- **75행**　`preview_owner.used = preview_owner.stop_requested = true;`\
  독립 차단 경로를 예약한다.
- **76행**　`} else drive_abort_locked(0,"ack_timeout");`\
  일반 요청 타임아웃도 취소 경로로 보낸다.
- **77행**　`return;`\
  이 주기 전송을 끝낸다.
- **78행**　`}`\
  이 처리 범위를 닫는다.
- **79행**　`char line[LINK44_SIZE];`\
  송신 한 줄의 저장소다.
- **80행**　`int n;`\
  조립된 바이트 수를 받는다.
- **81행**　`uint32_t previous = h->pending.tx ? h->pending.tx : h->last.request_tx;`\
  미확인 요청이 있으면 그 번호 뒤에 END를 둔다.
- **82행**　`uint32_t index = previous - b->base + 1U;`\
  세션 안에서 다음 전송 위치를 계산한다.
- **83행**　`if (s_dv1.owner.phase == DRIVE_ACTIVE) {`\
  활성 운전 중의 입력을 점검한다.
- **84행**　`if (!dry44_inputs_locked(now) || pair41.queued || pair41.stm != b->session.stm_boot ||`\
  기본 보호 조건, 새 대조 요청과 기동 변경을 검사한다.
- **85행**　`(s_dv1.stream.armed && strcmp(s_stm_telemetry.state,"ARMED"))) {`\
  한 번 ARMED가 된 후 예상 밖 해제도 검출한다.
- **86행**　`drive_abort_locked(0,"link_inputs");`\
  입력 신뢰를 잃으면 독립 차단을 요청한다.
- **87행**　`return;`\
  그 상태에서 SET을 만들지 않는다.
- **88행**　`}`\
  이 처리 범위를 닫는다.
- **89행**　`if (!strcmp(s_stm_telemetry.state,"ARMED")) s_dv1.stream.armed = true;`\
  ARMED를 실제로 관측했음을 기억한다.
- **90행**　`if (now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS ||`\
  출처 갱신이 200 ms 이상 멎었는지 본다.
- **91행**　`index >= LINK44_COUNT - 1U) {`\
  남은 마지막 전송 번호는 종료용으로 남긴다.
- **92행**　`drive_owner_close(&s_dv1.owner);`\
  제어권을 닫기 상태로 보낸다.
- **93행**　`s_dv1.stream.release = true;`\
  END 한 번을 예약한다.
- **94행**　`s_dv1.stream.queued = false;`\
  대기 목표를 없앤다.
- **95행**　`}`\
  이 처리 범위를 닫는다.
- **96행**　`}`\
  이 처리 범위를 닫는다.
- **97행**　`if (s_dv1.stream.release) {`\
  출력 갱신보다 종료 예약이 우선한다.
- **98행**　`drive_end_request_t end = {b->session,`\
  현재 세션의 END 본문을 만든다.
- **99행**　`now - s_dv1.stream.received >= WIFI_CONTROL_SOURCE_MS ?`\
  마지막 입력이 기한을 넘겼는지 구분한다.
- **100행**　`DRIVE_END_SOURCE_LOST : DRIVE_END_RELEASE};`\
  출처 소실 또는 명시적 반납으로 기록한다.
- **101행**　`n = drive_format_end(line,sizeof line,b,index,&end);`\
  종료 줄과 CRC를 조립한다.
- **102행**　`s_dv1.stream.release = false;`\
  한 번만 소비한다.
- **103행**　`} else {`\
  종료가 없으면 다음 목표를 검토한다.
- **104행**　`if (s_dv1.owner.phase != DRIVE_ACTIVE || h->pending.tx || !s_dv1.stream.queued) return;`\
  앞선 회신을 기다리는 동안에는 SET을 보내지 않는다.
- **105행**　`n = drive_format_next_set(line,sizeof line,b,h,&s_dv1.stream.target,`\
  마지막 A와 최신 목표로 SET을 만든다.
- **106행**　`now - s_dv1.stream.issued + 2U,(uint32_t)now,2U);`\
  발행 뒤 경과를 차감하고 2 ms 시계 여유를 적용한다.
- **107행**　`s_dv1.stream.queued = false;`\
  이 목표는 재전송하지 않는다.
- **108행**　`}`\
  이 처리 범위를 닫는다.
- **109행**　`drive_rx_frame_t frame = n ? drive_check_frame(line,(size_t)n) : (drive_rx_frame_t){0};`\
  송신 직전 바이트를 다시 읽어 형식과 CRC를 확인한다.
- **110행**　`if (frame.kind != DRIVE_RX_SET && frame.kind != DRIVE_RX_END) {`\
  SET과 END 외의 조립 결과를 거절한다.
- **111행**　`drive_abort_locked(0,"frame");`\
  오류 취소 처리를 요청한다.
- **112행**　`s_dv1.failure = "frame";`\
  프레임 오류 사유를 남긴다.
- **113행**　`preview_owner.used = preview_owner.stop_requested = true;`\
  닫는 중인 경우까지 별도 차단을 예약한다.
- **114행**　`return;`\
  잘못 만든 줄은 보내지 않는다.
- **115행**　`}`\
  이 처리 범위를 닫는다.
- **116행**　`h->pending = (drive_request_ref_t){previous + 1U,frame.crc};`\
  잠금을 풀기 전에 응답 대조용 번호·CRC를 등록한다.
- **117행**　`s_dv1.sent_at = now;`\
  A 대기 시간을 시작한다.
- **118행**　`xSemaphoreGive(s_stm_lock);`\
  UART 쓰기 동안에는 다른 태스크를 막지 않는다.
- **119행**　`int written = uart_write_bytes(STM_UART_PORT,line,(size_t)n);`\
  한 줄을 UART 드라이버에 넘긴다.
- **120행**　`xSemaphoreTake(s_stm_lock,portMAX_DELAY);`\
  쓰기 결과를 반영하기 전 다시 잠근다.
- **121행**　`if (written == n) drive_record_locked(line,(size_t)n-1U);`\
  전량 전송을 맡긴 경우에만 이력을 남긴다.
- **122행**　`if (written != n) {`\
  부분 쓰기 또는 실패를 감지한다.
- **123행**　`drive_abort_locked(0,"short_write");`\
  세션 진행을 중단한다.
- **124행**　`s_dv1.failure = "short_write";`\
  화면에 실패 원인을 알린다.
- **125행**　`preview_owner.used = preview_owner.stop_requested = true;`\
  같은 요청 재시도 없이 차단을 예약한다.
- **126행**　`}`\
  이 처리 범위를 닫는다.
- **127행**　`}`\
  이 처리 범위를 닫는다.

## [drive_view.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_view.inc)

공통 주행 중 읽을 상태 자료를 만든다. pv_snapshot이 각 연결용 JSON을 받아 화면 또는 ROS 2 어댑터에 제공한다.

### [drive_view.inc 1~43행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_view.inc#L1-L43)

- **1행**　`/* One WS status frame for both adapters. Ticket issuance is scoped to the`\
  두 입력 경로가 같은 상태 화면을 쓴다.
- **2행**　`* originating connection and begins only after the matched BEGIN ACK. */`\
  시작 확인 전에는 갱신 표를 발행하지 않는다.
- **3행**　`static int drive_view_locked(wifi_ws_session_t *s, char *dst, size_t size, uint64_t now)`\
  소켓별로 읽을 수 있는 JSON 한 건을 만든다.
- **4행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **5행**　`const stm_telemetry_t *t = &s_stm_telemetry;`\
  최신 TEL을 가져온다.
- **6행**　`const drive_feedback_t *r = &s_dv1.history.last.report;`\
  마지막 검증된 회신을 참조한다.
- **7행**　`const bool fresh = t->valid && now - t->rx_ms < WIFI_CONTROL_TEL_MS;`\
  현재 표본의 수신 기한을 확인한다.
- **8행**　`const bool complete = s_dv1.stream.complete;`\
  제어권 회수까지 완료되었는지 읽는다.
- **9행**　`bool closing = s_dv1.owner.phase == DRIVE_CLOSING;`\
  닫기 진행 상태를 구분한다.
- **10행**　`bool normal = r->end_reason == DRIVE_END_RELEASE || r->end_reason == DRIVE_END_TIME_LIMIT ||`\
  명시적 반납과 시간 제한을 정상 종료로 본다.
- **11행**　`r->end_reason == DRIVE_END_COMPLETE;`\
  계획 완료도 정상 사유다.
- **12행**　`const char *phase = s_dv1.request.client ? "OPENING" :`\
  대기열에 있으면 OPENING부터 보여 준다.
- **13행**　`complete ? (normal ? "LINK_OK" : "LINK_ABORTED") :`\
  정지가 확인됐어도 원인에 따라 정상과 중단을 구분한다.
- **14행**　`s_dv1.failure ? "LINK_UNCONFIRMED" :`\
  조회나 회신 실패는 미확인이다.
- **15행**　`closing ? "LINK_STOP" : "LINK";`\
  나머지는 종료 중 또는 주행 단계다.
- **16행**　`uint32_t ticket = 0;`\
  기본값 0은 입력 금지다.
- **17행**　`if (drive_owner_can_set(&s_dv1.owner,s->id,&s_dv1.begin.session) && fresh) {`\
  활성 소유자와 최신 표본이 함께 있어야 한다.
- **18행**　`for (size_t i=0; i<WS_MAX_CLIENTS; ++i)`\
  사용 중인 소켓 슬롯을 찾는다.
- **19행**　`if (s_sessions[i] == s && s->id != preview_owner.closed[i])`\
  현재 연결이며 닫히지 않은 경우만 쓴다.
- **20행**　`ticket = pv_issue_locked(i,s->id,s_dv1.stream.selection,now);`\
  해당 선택에 묶어 새 표를 발급한다.
- **21행**　`}`\
  이 처리 범위를 닫는다.
- **22행**　`const track183_plan_t *p = &s_dv1.stream.plan;`\
  시작한 축 조합을 읽는다.
- **23행**　`const bool edit = r->applied_seq && r->applied_seq == s_dv1.stream.seq;`\
  최신 목표가 실제 적용된 경우에 편집 가능 상태를 제공한다.
- **24행**　`const drive_speed_target_t goal = s_dv1.stream.target.update.target;`\
  표시할 좌우 목표를 읽는다.
- **25행**　`const char *reason = s_dv1.failure ? s_dv1.failure : drive_feedback_reason_name(r->end_reason);`\
  통신 실패가 있으면 우선 표시하고 그 외에는 MCU 사유를 쓴다.
- **26행**　`int n = snprintf(dst,size,`\
  목적지 크기 안에서 JSON을 조립한다.
- **27행**　`"{\"kind\":\"pv_state\",\"boot\":%" PRIu32 ",\"session\":%" PRIu32`\
  상태 종류, 기동 번호, 수신할 소켓을 적는다.
- **28행**　`",\"tx1\":true,\"dv1\":true,\"drive\":true,\"ticket\":0,\"k44\":%" PRIu32`\
  공통 경로임을 알리고 제어 입력용 표를 보낸다.
- **29행**　`",\"owner\":%" PRIu32 ",\"sel\":%" PRIu32 ",\"phase\":\"%s\",\"target\":%u,"`\
  소유자와 선택 번호, 진행 상태와 참여 축을 알린다.
- **30행**　`"\"fresh\":%s,\"left\":%" PRIi32 ",\"right\":%" PRIi32 ",\"lc\":%" PRIi32`\
  수신 유효성과 좌우 PWM 및 왼쪽 속도를 보낸다.
- **31행**　`",\"rc\":%" PRIi32 ",\"tick\":%" PRIu32 ",\"counts\":[\"%" PRId64 "\",\"%" PRId64`\
  오른쪽 속도, 관측 시각과 64비트 카운트를 담는다.
- **32행**　`"\"],\"stm\":%" PRIu32 ",\"control\":%" PRIu32 ",\"source\":\"%s\","`\
  STM 기동, 제어 세션과 출처를 기록한다.
- **33행**　`"\"accepted\":%" PRIu32 ",\"applied\":%" PRIu32 ",\"state\":\"%s\",\"reason\":\"%s\","`\
  접수·적용 번호, 제어 상태와 종료 사유를 분리한다.
- **34행**　`"\"edit\":%s,\"goal\":[%d,%d],\"still\":[%" PRIu32 ",%" PRIu32 "]}",`\
  편집 가능 여부와 목표 한 쌍, 정지 시각 둘을 보낸다.
- **35행**　`s_boot_id,s->id,ticket,s_dv1.stream.client,s_dv1.stream.selection,phase,`\
  연결과 제어권을 구별해 인자를 넣는다.
- **36행**　`!p->sign[0] ? 2U : !p->sign[1] ? 1U : 0U,`\
  오른쪽만 2, 왼쪽만 1, 양쪽은 0이다.
- **37행**　`fresh?"true":"false",t->left_pwm,t->right_pwm,t->left_cps,t->right_cps,`\
  실제 출력과 속도를 넣는다.
- **38행**　`t->t_ms,t->left_count,t->right_count,s_dv1.begin.session.stm_boot,`\
  카운트와 기동 번호를 넣는다.
- **39행**　`s_dv1.begin.session.session_id,s_dv1.request.owner==DRIVE_OWNER_ROS2?"ros2":"browser",`\
  제어 세션 번호와 출처 이름을 넣는다.
- **40행**　`r->accepted_seq,r->applied_seq,drive_feedback_state_name(r),reason,`\
  회신을 읽기 쉬운 문자열로 바꾼다.
- **41행**　`edit?"true":"false",goal.left_cps,goal.right_cps,s_dv1.stream.first,s_dv1.stream.tick);`\
  최신 목표 및 정지 증거 시각을 넣는다.
- **42행**　`return n > 0 && (size_t)n < size ? n : -1;`\
  버퍼가 잘린 경우 오류로 반환한다.
- **43행**　`}`\
  이 처리 범위를 닫는다.

## [bench_web.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc)

브라우저와 ROS 2 연결의 현재 상태를 만든다. 주기 송신기가 연결별로 호출해 최신 센서·세션 정보를 받는다.

### [bench_web.inc 162~171행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L162-L171)

- **165행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **166행**　`#include "drive_view.inc"`\
  공통 상태 응답을 만드는 함수를 연결한다.
- **167행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [bench_web.inc 173~186행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L173-L186)

- **176행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **177행**　`if (s_dv1.stream.client && (s->id == s_dv1.stream.client ||`\
  세션이 있고 본인이 조회하는 경우를 확인한다.
- **178행**　`s_dv1.request.client || s_dv1.owner.phase != DRIVE_IDLE)) {`\
  활성 중이면 다른 연결에도 읽기용 상태를 보여 준다.
- **179행**　`int n = drive_view_locked(s,dst,size,now);`\
  DV1 전용 화면 자료를 만든다.
- **180행**　`xSemaphoreGive(s_stm_lock);`\
  빠른 반환 전에 공유 잠금을 해제한다.
- **181행**　`return n;`\
  실제 응답 길이 또는 오류를 넘긴다.
- **182행**　`}`\
  이 처리 범위를 닫는다.
- **183행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [bench_web.inc 252~266행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_web.inc#L252-L266)

- **255행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **256행**　`if (!dry && (k44 || wait44) && len > 0 && (size_t)len < size) {`\
  일반 준비 화면에 DV1 지원 여부를 추가할 조건을 본다.
- **257행**　`size_t space = size - (size_t)len + 1;`\
  기존 닫는 괄호 위치에서 남은 크기를 계산한다.
- **258행**　`int n = snprintf(dst + len - 1, space, ",\"dv1\":%s,\"stm\":%" PRIu32 "}",`\
  두 필드를 붙이고 JSON을 닫는다.
- **259행**　`s_dv1.peer_boot && s_dv1.peer_boot == pair41.stm ? "true" : "false",pair41.stm);`\
  현재 STM의 지원 여부와 기동 번호를 제공한다.
- **260행**　`if (n <= 0 || (size_t)n >= space) len = -1;`\
  절단된 JSON은 보낼 수 없다.
- **261행**　`else len += n - 1;`\
  교체한 괄호 한 글자를 빼서 길이를 보정한다.
- **262행**　`}`\
  이 처리 범위를 닫는다.
- **263행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

## [wifi_link_main.c](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c)

소켓과 UART 태스크를 연결하고 상대 보드의 지원 여부를 판별한다. HTTP 경로에서 입력 출처를 정하고 UART에서 받은 기존 센서 정보와 새 회신을 담당 함수에 전달한다.

### [wifi_link_main.c 439~448행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L439-L448)

- **442행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **443행**　`bool ros;`\
  소켓이 ROS 전용 주소로 들어왔는지 보관한다.
- **444행**　`uint64_t issued;`\
  발급한 표의 시각을 64비트로 유지한다.
- **445행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [wifi_link_main.c 725~733행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L725-L733)

- **728행**　`static esp_err_t ws_receive_from(httpd_req_t *req, bool ros)`\
  두 주소가 같은 수신 코드를 쓰되 출처를 별도 인자로 받는다.
- **730행**　`(void)ros;`\
  기능을 끈 구성에서도 미사용 매개변수 경고를 피한다.

### [wifi_link_main.c 743~759행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L743-L759)

- **746행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **747행**　`session->ros = ros;`\
  본문을 해석하기 전에 연결 경로를 소켓에 기록한다.
- **748행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **754행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **755행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **756행**　`if (ros) return ESP_FAIL;`\
  전용 주소에서 이전 형식의 일반 명령으로 빠지는 것을 막는다.

### [wifi_link_main.c 803~813행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L803-L813)

- **807행**　`static esp_err_t ws_receive(httpd_req_t *req) { return ws_receive_from(req, false); }`\
  기존 주소는 브라우저 입력으로 보낸다.
- **808행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **809행**　`static esp_err_t ws_ros_receive(httpd_req_t *req) { return ws_receive_from(req, true); }`\
  추가 주소는 ROS 입력으로 보낸다.
- **810행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [wifi_link_main.c 963~972행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L963-L972)

- **966행**　`const httpd_uri_t ros_uri = {`\
  ROS 전용 주소를 위한 등록 구조체다.
- **967행**　`.uri = "/ws/ros2", .method = HTTP_GET, .handler = ws_ros_receive, .is_websocket = true`\
  경로와 HTTP GET, 업그레이드 처리기를 지정한다.
- **968행**　`};`\
  주소 설정을 마친다.
- **969행**　`ESP_ERROR_CHECK(httpd_register_uri_handler(s_server, &ros_uri));`\
  주소를 실제 서버에 등록하고 오류를 확인한다.

### [wifi_link_main.c 2434~2440행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2434-L2440)

- **2437행**　`#include "bench/drive_exchange.inc"`\
  UART 송수신과 정지 확인 구현을 포함한다.

### [wifi_link_main.c 2526~2532행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2526-L2532)

- **2529행**　`drive_exchange_locked();`\
  기존 UART 주기에서 SET과 END를 처리한다.

### [wifi_link_main.c 2558~2569행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2558-L2569)

- **2561행**　`size_t length = strlen(line);`\
  수신한 S41 전체 길이를 구한다.
- **2562행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **2563행**　`const bool capable = length == SENSOR41_LEN + 4U && !strcmp(line + SENSOR41_LEN, ",DV1");`\
  정확한 길이와 끝의 DV1 표기를 함께 검사한다.
- **2564행**　`if (capable) length = SENSOR41_LEN;`\
  지원 표기를 제외한 본문만 이전 검사기에 넣는다.
- **2565행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **2566행**　`bool ok = sensor41_read(line, length, 'S', &in);`\
  기존 센서 응답 형식과 값을 확인한다.

### [wifi_link_main.c 2590~2598행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2590-L2598)

- **2593행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **2594행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **2595행**　`s_dv1.peer_boot = !reason && capable ? in.stm : 0;`\
  모든 대조에 성공하고 지원 표기도 있을 때만 기동 번호를 기억한다.

### [wifi_link_main.c 2642~2651행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2642-L2651)

- **2645행**　`if (!strncmp(line, "FEEDBACK,DV1,", 13)) {`\
  DV1 응답의 고유 접두어를 확인한다.
- **2646행**　`drive_feedback_line(line);`\
  전용 회신 대조기로 넘긴다.
- **2647행**　`return;`\
  다른 TEL이나 수동 시험으로 중복 분류하지 않는다.
- **2648행**　`}`\
  이 처리 범위를 닫는다.

### [wifi_link_main.c 2755~2771행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2755-L2771)

- **2758행**　`s_stm_rx_line[s_stm_rx_length - 1U] == '\r'`\
  보통의 CRLF 처리 조건을 시작한다.
- **2759행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **2760행**　`&& (s_stm_rx_length < 13U || memcmp(s_stm_rx_line,"FEEDBACK,DV1,",13))`\
  DV1은 CR을 제거하지 않고 엄격한 줄 검사에 맡긴다.
- **2761행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **2762행**　`) {`\
  기존 형식에서만 앞선 CR 제거를 적용한다.
- **2768행**　`if (s_stm_rx_length > 0U && !memchr(s_stm_rx_line, 0, s_stm_rx_length)) {`\
  내부 NUL로 문자열 검사가 잘리는 줄을 거절한다.

## [uart_mvp_protocol.c](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)

STM32의 UART 수신과 센서 회차 알림을 맡는다. 센서 송신에서 지원을 표시하고 입력 한 줄을 DV1 또는 기존 처리기로 보낸다.

### [uart_mvp_protocol.c 393~404행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L393-L404)

- **396행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **397행**　`if (length > 0 && size >= SENSOR41_LEN + 6U) {`\
  S41 전송에 성공했고 확장 공간이 있는지 확인한다.
- **398행**　`memcpy(out + SENSOR41_LEN, ",DV1\n", 6);`\
  기존 줄바꿈 위치에 지원 표시와 LF를 넣는다.
- **399행**　`length += 4;`\
  추가된 네 글자를 송신 길이에 반영한다.
- **400행**　`}`\
  이 처리 범위를 닫는다.
- **401행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [uart_mvp_protocol.c 2363~2377행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2363-L2377)

- **2366행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **2367행**　`if (comma && line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, ",DV1,", 5)) {`\
  첫 쉼표 이후의 DV1 식별자를 길이와 함께 확인한다.
- **2368행**　`dv_line(line, line_len);`\
  DV1 수신 처리기로 원문 길이까지 보낸다.
- **2369행**　`return;`\
  기존 명령으로 다시 해석하지 않는다.
- **2370행**　`}`\
  이 처리 범위를 닫는다.
- **2371행**　`if (dv.active) link44_end();`\
  활성 중 다른 형식이 들어오면 기존 중단 경로로 보낸다.
- **2372행**　`if (dv.ending && comma && line_len - (size_t)(comma - line) >= 5U &&`\
  정지 확인이 진행 중인지 확인한다.
- **2373행**　`!memcmp(comma, "," TMR_EXCHANGE ",", 5)) return;`\
  이때 기존 시험으로 새 출발하지 않는다.
- **2374행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [uart_mvp_protocol.c 2463~2471행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2463-L2471)

- **2466행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **2467행**　`memset(&dv, 0, sizeof dv);`\
  UART 초기화 시 이전 회신과 기동 정보를 비운다.
- **2468행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [uart_mvp_protocol.c 2690~2701행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2690-L2701)

- **2693행**　`if(s_line_len > 0u && s_line[s_line_len - 1u] == '\r'`\
  줄 끝의 CR 여부를 판정한다.
- **2694행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **2695행**　`&& (s_line_len < 8U || ((s_line_len < 10U || memcmp(s_line,"BEGIN,DV1,",10)) &&`\
  짧은 줄과 BEGIN 접두어를 구분한다.
- **2696행**　`memcmp(s_line,"SET,DV1,",8) && memcmp(s_line,"END,DV1,",8)))`\
  SET과 END도 CR을 그대로 남겨 잘못된 종료 문자를 거절한다.
- **2697행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **2698행**　`){`\
  나머지 형식은 기존 CR 제거를 진행한다.

## [drive_runtime.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc)

한 세션의 기한, 속도 쌍, 정지와 회신을 관리한다. handle_line이 받은 명령을 검사하고 air48_start와 link44_poll이 기존 PI, 출력과 회신을 처리한다.

### [drive_runtime.inc 1~305행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L1-L305)

- **1행**　`/* DV1 runs only in the UART task. It borrows the TRK183 guard, encoder`\
  UART 태스크가 DV1 상태를 단독으로 갱신한다.
- **2행**　`* observer, PI and final output writer. No parser writes nonzero PWM. */`\
  관측과 PI, 최종 출력은 기존 함수를 거친다.
- **3행**　`#include "../../../shared/drive_begin_rx.h"`\
  BEGIN 수신 구조와 디코더를 가져온다.
- **4행**　`#include "../../../shared/drive_end_rx.h"`\
  END 디코더로 종료 사유를 읽는다.
- **5행**　`#include "../../../shared/drive_set_timing.h"`\
  SET의 기준 회신과 남은 시간을 검사한다.
- **7행**　`static struct {`\
  파일 내부에 세션 하나의 기억 공간을 둔다.
- **8행**　`bool active, ending, started, changing, event, queued_ack;`\
  활성·종료 관측·첫 기동·방향 준비·발송 예약·A 대기를 구분한다.
- **9행**　`drive_begin_t begin;`\
  처음 합의한 설정과 신원을 보관한다.
- **10행**　`drive_feedback_frame_t ack, reply;`\
  다음 SET의 기준 A와 현재 만들 회신을 나눈다.
- **11행**　`drive_speed_target_t target;`\
  마지막으로 받은 좌우 목표를 보관한다.
- **12행**　`uint32_t budget, ack_ms, first_on, selected, sampled, idle_since;`\
  유효시간, A 시각, 첫 출력, 계산에 고른 순번, 속도 표본과 정지 시작을 기억한다.
- **13행**　`int64_t left, right;`\
  카운트 비교용 64비트 좌우 기준값이다.
- **14행**　`unsigned quiet;`\
  연속 정지 구간 수다.
- **15행**　`} dv;`\
  위 상태를 dv라는 이름으로 사용한다.
- **17행**　`static const char *dv_deadline(uint32_t now)`\
  현재 시각에서 목표 만료와 전체 시간 초과를 판정한다.
- **18행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **19행**　`if (!dv.active) return NULL;`\
  활성 세션에만 기한을 적용한다.
- **20행**　`if (now - dry44.stamp >= dv.budget) return "target_expired";`\
  마지막 수신 이후 경과가 잔여 시간 이상이면 만료다.
- **21행**　`unsigned limit = dv.begin.config.time_limit_s;`\
  시작 때 고정한 초 단위 제한을 읽는다.
- **22행**　`if (dv.started && limit && now - dv.first_on >= 1000U * limit) return "time";`\
  첫 출력부터 잰다. 0은 총시간 제한이 없고 목표 기한은 여전히 유효하다.
- **23행**　`return NULL;`\
  통과하면 오류 문자열이 없다.
- **24행**　`}`\
  이 처리 범위를 닫는다.
- **26행**　`/* Prioritize A over E. An event can be coalesced into a later ACK. */`\
  요청에 대한 A를 사건 통지 E보다 먼저 보낸다.
- **27행**　`static void dv_publish(void)`\
  보낼 회신을 공용 UART 송신 칸에 올린다.
- **28행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **29행**　`if (!dv.event || dry44.pending) return;`\
  예약이 없거나 앞선 전송이 대기 중이면 건드리지 않는다.
- **30행**　`drive_feedback_frame_t *f = &dv.reply;`\
  현재 회신을 가리킨다.
- **31행**　`++f->reply_seq;`\
  회신마다 독립된 일련번호를 부여한다.
- **32행**　`int n = drive_format_feedback(dry44.reply, sizeof dry44.reply, &dv.begin, f);`\
  회신과 CRC를 포함한 한 줄을 만든다.
- **33행**　`dv.event = false;`\
  같은 통지를 다음 호출에서 중복 생성하지 않는다.
- **34행**　`if (!n) {`\
  조립 실패를 검사한다.
- **35행**　`if (dv.active) air48_trip("dv_format");`\
  활성 중이면 기존 중단 경로로 보낸다.
- **36행**　`return;`\
  잘못된 바이트 수를 대기열에 넣지 않는다.
- **37행**　`}`\
  이 처리 범위를 닫는다.
- **38행**　`if (f->kind == 'A') {`\
  직접 응답인 A에만 기준점을 갱신한다.
- **39행**　`dv.ack = *f;`\
  다음 SET이 참조할 회신을 복사한다.
- **40행**　`dv.ack_ms = HAL_GetTick();`\
  A를 준비한 STM32 시각을 기록한다.
- **41행**　`}`\
  이 처리 범위를 닫는다.
- **42행**　`dv.queued_ack = f->kind == 'A';`\
  기다리는 줄이 A인지 저장해 덮어쓰기를 막는다.
- **43행**　`dry44.pending = (uint16_t)n;`\
  공용 송신기가 보낼 길이를 공개한다.
- **44행**　`}`\
  이 처리 범위를 닫는다.
- **46행**　`static void dv_ack(uint32_t tx, uint16_t crc)`\
  요청 순번과 CRC를 받아 A를 예약한다.
- **47행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **48행**　`dv.reply.kind = 'A';`\
  직접 응답임을 표시한다.
- **49행**　`dv.reply.request_tx = tx;`\
  어느 요청에 대한 응답인지 기록한다.
- **50행**　`dv.reply.request_crc = crc;`\
  같은 순번에 다른 내용이 들어오는 경우를 구별한다.
- **51행**　`dv.event = true;`\
  송신할 것이 있음을 표시한다.
- **52행**　`dv_publish();`\
  빈 송신 칸이 있으면 바로 채운다.
- **53행**　`}`\
  이 처리 범위를 닫는다.
- **55행**　`static void dv_event(drive_reply_state_t state)`\
  명령을 더 받지 않아도 바뀔 수 있는 상태를 알린다.
- **56행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **57행**　`dv.reply.kind = 'E';`\
  자발적 사건을 뜻하는 E로 지정한다.
- **58행**　`dv.reply.report.state = state;`\
  변화한 상태를 기록한다.
- **59행**　`dv.event = true;`\
  다음 송신 기회에 전달한다.
- **60행**　`}`\
  이 처리 범위를 닫는다.
- **62행**　`static void dv_reset_still(uint32_t now)`\
  정지를 관측할 기준을 현재 값으로 다시 잡는다.
- **63행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **64행**　`dv.idle_since = now;`\
  정지 비교를 시작하는 시각이다.
- **65행**　`dv.sampled = air48.left_ms;`\
  이미 처리한 속도 구간을 중복으로 세지 않는다.
- **66행**　`dv.left = s_encoder_sample.left_count;`\
  왼쪽 카운트를 고정한다.
- **67행**　`dv.right = s_encoder_sample.right_count;`\
  오른쪽 카운트를 고정한다.
- **68행**　`dv.quiet = 0;`\
  연속 정지 횟수를 초기화한다.
- **69행**　`}`\
  이 처리 범위를 닫는다.
- **71행**　`/* Called by every trip path after stopping both channels. Never erase`\
  두 축을 끈 후 모든 중단 경로에서 부른다.
- **72행**　`* accepted/applied numbers on cancellation or a failed output write. */`\
  마지막 접수와 적용 번호는 사후 분석에 남긴다.
- **73행**　`static void dv_off(const char *why)`\
  기존 중단 사유를 DV1 종료 보고로 바꾼다.
- **74행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **75행**　`if (!dv.active) return;`\
  일반 시험 또는 중복 종료는 무시한다.
- **76행**　`dv.active = false;`\
  새 목표 접수를 막는다.
- **77행**　`dv.ending = true;`\
  정지 관측만 계속한다.
- **78행**　`g179.pending = false;`\
  쓰기 전이던 PWM을 취소한다.
- **79행**　`trk.integral[0] = trk.integral[1] = 0;`\
  다음 기동으로 적분값이 넘어가지 않게 한다.
- **80행**　`dv.target = (drive_speed_target_t){0};`\
  이전 속도를 재사용하지 않는다.
- **81행**　`drive_feedback_t *r = &dv.reply.report;`\
  현재 보고서를 가리킨다.
- **82행**　`if (!r->end_reason) {`\
  END가 지정한 명시적 종료 사유를 보존한다.
- **83행**　`r->end_reason = !strcmp(why,"time") ? DRIVE_END_TIME_LIMIT :`\
  전체 시험 시간 제한에 해당한다.
- **84행**　`!strcmp(why,"target_expired") ? DRIVE_END_TARGET_EXPIRED :`\
  목표 갱신 기한 소진을 구분한다.
- **85행**　`!strcmp(why,"estop") ? DRIVE_END_ESTOP :`\
  비상정지 상태를 따로 기록한다.
- **86행**　`!strcmp(why,"lease") ? DRIVE_END_UART_TIMEOUT : DRIVE_END_FAULT;`\
  통신 임대 만료 외에 분류되지 않은 중단은 FAULT로 묶는다.
- **87행**　`}`\
  이 처리 범위를 닫는다.
- **88행**　`/* Only report a sequence actually seen. Keep base+4095 for DISARM. */`\
  독립 DISARM용 마지막 번호를 실제 수신 번호로 보지 않는다.
- **89행**　`dry44.last_seq = s_last_seq;`\
  실제로 받은 마지막 순번으로 다음 시작 검사를 맞춘다.
- **90행**　`dv_reset_still(air48.end_ms);`\
  출력 차단 시점부터 카운트를 관측한다.
- **91행**　`dv_event(DRIVE_REPLY_OUTPUT_OFF);`\
  아직 정지 증거가 없어 OUTPUT_OFF만 알린다.
- **92행**　`}`\
  이 처리 범위를 닫는다.
- **94행**　`/* Two different complete 100 ms speed windows, with no count drift. */`\
  카운트가 변하지 않은 서로 다른 두 속도 구간을 요구한다.
- **95행**　`static void dv_observe_stop(uint32_t now)`\
  종료와 방향 전환에서 같은 정지 확인 함수를 쓴다.
- **96행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **97행**　`if (!dv.ending && !(dv.active && dv.changing)) return;`\
  종료나 방향 전환을 기다릴 때만 관측한다.
- **98행**　`const encoder_sample_t e = s_encoder_sample;`\
  이번 판정에 쓸 표본을 복사한다.
- **99행**　`if (!e.valid || e.sample_ms != air48.sample || now - e.sample_ms > 20U ||`\
  표본 유효성, 최신 번호와 20 ms 기한을 본다.
- **100행**　`air48.left_ms != air48.right_ms || !air48_pwm(0,0) ||`\
  좌우 측정 시점이 같고 실제 PWM이 모두 0이어야 한다.
- **101행**　`e.left_count != dv.left || e.right_count != dv.right ||`\
  기준 이후 한 카운트라도 움직였는지 본다.
- **102행**　`s_left_cps || s_right_cps) {`\
  한 축의 CPS라도 남으면 조건을 충족하지 못한다.
- **103행**　`dv_reset_still(now);`\
  연속 판정을 새로 시작한다.
- **104행**　`return;`\
  이번 표본은 제외한다.
- **105행**　`}`\
  이 처리 범위를 닫는다.
- **106행**　`uint32_t elapsed = air48.left_ms - dv.sampled;`\
  마지막으로 센 속도 구간과의 차이를 구한다.
- **107행**　`if (!elapsed) return;`\
  같은 표본으로 두 번 통과하지 않는다.
- **108행**　`if (elapsed < 100U || elapsed > 120U || e.sample_ms - air48.left_ms >= 100U) {`\
  100~120 ms 밖의 간격과 오래된 속도 구간을 거른다.
- **109행**　`dv_reset_still(now);`\
  비정상 간격 뒤에는 다시 기준을 잡는다.
- **110행**　`return;`\
  이번 구간은 누적하지 않는다.
- **111행**　`}`\
  이 처리 범위를 닫는다.
- **112행**　`dv.sampled = air48.left_ms;`\
  새로 확인한 구간 시각으로 교체한다.
- **113행**　`if (dv.quiet < 2U) ++dv.quiet;`\
  연속 횟수는 2에서 포화한다.
- **114행**　`if (dv.quiet < 2U || now - dv.idle_since < 100U || dv.event) return;`\
  두 구간, 최소 경과시간, 이전 사건 처리 완료를 모두 기다린다.
- **115행**　`if (dv.ending) {`\
  종료 중인지 확인한다.
- **116행**　`dv.ending = false;`\
  종료 관측을 끝낸다.
- **117행**　`dv_event(DRIVE_REPLY_STOPPED);`\
  종료 사유를 그대로 두고 STOPPED를 알린다.
- **118행**　`} else if (!dv.target.left_cps && !dv.target.right_cps &&`\
  세션 중 양쪽 목표가 0인 경우도 본다.
- **119행**　`dv.reply.report.state != DRIVE_REPLY_STOPPED) {`\
  이미 전달한 STOPPED는 반복해 만들지 않는다.
- **120행**　`dv_event(DRIVE_REPLY_STOPPED);`\
  일시 정지에는 종료 사유를 추가하지 않는다.
- **121행**　`}`\
  이 처리 범위를 닫는다.
- **122행**　`}`\
  이 처리 범위를 닫는다.
- **124행**　`static void dv_configure(const drive_start_config_t *cfg, char surface)`\
  BEGIN의 고정 설정을 기존 TRK183 계산 구조로 옮긴다.
- **125행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **126행**　`memset(&trk, 0, sizeof trk);`\
  이전 시험의 적분값과 설정을 비운다.
- **127행**　`trk.configured = true;`\
  유효한 계획이 있음을 표시한다.
- **128행**　`track183_plan_t *p = &trk.plan;`\
  기존 PI가 참조하는 계획을 가리킨다.
- **129행**　`p->text[0] = 'W';`\
  좌우 개별 게인을 쓰는 W 형식을 선택한다.
- **130행**　`p->text[1] = surface;`\
  공중 또는 지면 표시를 보존한다.
- **131행**　`p->mode = 'I';`\
  제어 모드는 PI로 고정한다.
- **132행**　`p->boost_ms = cfg->boost_ms;`\
  기동 출력 유지 시간을 옮긴다.
- **133행**　`p->i_minus_pm = cfg->auto_i_limits ? TRK_AUTO : cfg->i_minus_pm;`\
  음의 적분 한계는 자동 또는 지정값을 사용한다.
- **134행**　`p->i_plus_pm = cfg->auto_i_limits ? TRK_AUTO : cfg->i_plus_pm;`\
  양의 적분 한계도 같은 방식으로 설정한다.
- **135행**　`for (unsigned i=0; i<2; ++i) {`\
  두 축 각각에 대해 처리한다.
- **136행**　`const drive_pi_axis_t *a = i ? &cfg->right : &cfg->left;`\
  0번은 왼쪽, 1번은 오른쪽 설정이다.
- **137행**　`p->launch[i] = a->launch_pm;`\
  기동 출력을 천분율로 복사한다.
- **138행**　`p->cap[i] = a->cap_pm;`\
  유지 상한을 복사한다.
- **139행**　`p->axis_kp[i] = a->kp_milli;`\
  비례 게인의 정수 표현을 보존한다.
- **140행**　`p->axis_ki[i] = a->ki_milli;`\
  적분 게인의 정수 표현을 보존한다.
- **141행**　`p->ff_pm[i] = a->ff_auto ? TRK_AUTO : a->ff_pm;`\
  FF 자동 선택을 기존 제어기의 특수값으로 변환한다.
- **142행**　`}`\
  이 처리 범위를 닫는다.
- **143행**　`}`\
  이 처리 범위를 닫는다.
- **145행**　`static void dv_open(const drive_rx_begin_t *rx, uint32_t now)`\
  검증된 BEGIN을 실제 MCU 세션으로 연다.
- **146행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **147행**　`const drive_begin_t *b = &rx->begin;`\
  파싱된 시작 본문을 참조한다.
- **148행**　`const sensor41_t *m = &pair41.msg;`\
  직전 센서 대조 회차를 가져온다.
- **149행**　`if (dry44.active || dry44.pending || dv.ending || pair41.pending ||`\
  이미 활성 상태거나 송신·종료가 남아 있으면 받지 않는다.
- **150행**　`air48.log_pending || !m->round || b->offer != m->round ||`\
  미처리 로그와 오래된 센서 회차를 확인한다.
- **151행**　`b->session.stm_boot != m->stm || b->session.esp_boot != m->esp ||`\
  두 기동 번호가 이번 연결과 같아야 한다.
- **152행**　`b->base <= s_last_seq || b->offer <= dry44.last_offer ||`\
  이미 쓴 전송 번호나 회차를 거절한다.
- **153행**　`b->session.session_id <= dv.begin.session.session_id ||`\
  이전보다 큰 제어 세션 번호만 받는다.
- **154행**　`(dry44.bound_esp && (dry44.bound_esp != m->esp || s_last_seq != dry44.last_seq)) ||`\
  이미 지정된 ESP와 이전 종료 순번도 같아야 한다.
- **155행**　`air48_guard(&now, false) || now - m->ms >= SENSOR41_WAIT) return;`\
  기존 보호 검사와 회차 수명 검사를 마지막으로 수행한다.
- **157행**　`memset(&dv, 0, sizeof dv);`\
  새 세션의 작업 공간을 0으로 비운다.
- **158행**　`dv.active = true;`\
  세션을 활성화한다.
- **159행**　`dv.begin = *b;`\
  합의한 시작 정보 전체를 고정한다.
- **160행**　`dv.reply.report.session = b->session;`\
  회신에도 같은 세션 신원을 넣는다.
- **161행**　`dv.budget = DRIVE_TARGET_VALID_MS;`\
  첫 SET을 기다릴 수 있는 시간은 200 ms다.
- **162행**　`dv_configure(&b->config, b->surface);`\
  기존 PI 설정에 기동 조건을 반영한다.
- **163행**　`dry44.id = (link44_id_t){.esp=m->esp, .stm=m->stm, .session=b->session.session_id,`\
  기존 링크 기록에 ESP, STM, 제어 세션을 묶는다.
- **164행**　`.base=b->base, .offer=m->round};`\
  전송 번호 시작점과 센서 회차를 저장한다.
- **165행**　`dry44.bound_esp = m->esp;`\
  이번 ESP 기동에 결합한다.
- **166행**　`dry44.last_seq = b->base + LINK44_SPAN - 1U;`\
  독립 차단용 마지막 순번까지 범위를 확보한다.
- **167행**　`dry44.last_offer = b->offer;`\
  같은 센서 회차 재사용을 금지한다.
- **168행**　`dry44.errors = s_error_count;`\
  이번 세션의 UART 오류 비교 기준을 둔다.
- **169행**　`dry44.drops = ring_buffer_dropped(&s_rx_rb);`\
  수신 큐 누락의 기준값을 저장한다.
- **170행**　`dry44.left = s_encoder_sample.left_count;`\
  왼쪽 원점을 저장한다.
- **171행**　`dry44.right = s_encoder_sample.right_count;`\
  오른쪽 원점을 저장한다.
- **172행**　`memset(&g179, 0, sizeof g179);`\
  직전 PI 계산과 대기 출력을 지운다.
- **173행**　`motor_output_stop_all();`\
  시작 시 두 출력을 0으로 둔다.
- **174행**　`s_cmd_timeout_ms = LINK44_LEASE;`\
  기존 링크 기한도 설정한다.
- **175행**　`s_state = ROBOT_ARMED;`\
  명령을 받을 준비 상태로 바꾼다.
- **176행**　`s_reason = ROBOT_REASON_NONE;`\
  이전 정지 사유를 비운다.
- **177행**　`s_encoder_arm_valid = true;`\
  새 엔코더 표본에 세션 표식을 붙이기 시작한다.
- **178행**　`s_encoder_arm_seq = b->base + 1U;`\
  표식으로 시작 전송 번호 다음 값을 사용한다.
- **179행**　`s_last_seq = b->base;`\
  실제 수신한 BEGIN 번호를 남긴다.
- **180행**　`s_has_accepted_cmd = true;`\
  명령 수신 이력을 활성화한다.
- **181행**　`s_last_cmd_ms = s_last_accepted_cmd_ms = now;`\
  명령 시각과 수락 시각을 함께 초기화한다.
- **182행**　`air48.on = air48.off = 0;`\
  이전 주행의 출력 시각을 초기화한다.
- **183행**　`air48.last_sample = s_encoder_sample.sample_ms;`\
  이전 표본의 중복 사용을 구분한다.
- **184행**　`air48.phase = A48_ARM;`\
  출력 전 대기 상태로 진입한다.
- **185행**　`air48.since = air48.poll = dry44.stamp = now;`\
  상태 시작·보호 검사·마지막 수신 시간을 맞춘다.
- **186행**　`dry44.active = true;`\
  기존 구동 관리 루프의 감시를 시작한다.
- **187행**　`dv_ack(b->base, rx->crc);`\
  BEGIN 자체의 CRC와 번호를 담아 응답한다.
- **188행**　`}`\
  이 처리 범위를 닫는다.
- **190행**　`static int dv_sign(int v) { return (v > 0) - (v < 0); }`\
  양수는 1, 음수는 −1, 정지는 0으로 만든다.
- **192행**　`/* Reversals and starting a previously idle axis require a zero-output`\
  방향 변경과 정지 축 재기동에는 무출력 구간이 필요하다.
- **193행**　`* interval. A single-axis zero can drop just that channel immediately. */`\
  한 축만 0으로 바꿀 때에는 해당 축을 따로 끌 수 있다.
- **194행**　`static void dv_set(const drive_rx_set_t *s, uint32_t now)`\
  새 SET의 적용 가능성을 검사하고 목표를 갱신한다.
- **195행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **196행**　`const char *fault = air48_guard(&now, false);`\
  기존 보호 상태를 먼저 확인한다.
- **197행**　`if (fault) { air48_trip(fault); return; }`\
  이미 이상이면 출력을 끄고 요청 처리를 끝낸다.
- **198행**　`uint32_t left = drive_remaining_ms(dv.budget, now - dry44.stamp);`\
  현재 목표의 남은 시간을 구한다.
- **199행**　`drive_set_check_t check = drive_check_received_set(&dv.begin, &dv.ack, left, s,`\
  해당 BEGIN과 마지막 A, 수신 SET을 대조한다.
- **200행**　`(uint64_t)(now - dv.ack_ms) + 2U);`\
  A 이후 경과에 2 ms 여유를 더해 지연을 계산한다.
- **201행**　`if (check.action == DRIVE_SET_EXPIRED) { air48_trip("target_expired"); return; }`\
  만료한 목표로 제어를 되살리지 않는다.
- **202행**　`if (check.action != DRIVE_SET_ACCEPT || (dry44.pending && dv.queued_ack)) return;`\
  거절된 SET이나 아직 못 보낸 A가 있으면 진행하지 않는다.
- **203행**　`/* An unsent E may yield to A. Its applied number survives in the new A. */`\
  E와 달리 A는 다음 요청의 기준이므로 우선한다.
- **204행**　`dry44.pending = 0;`\
  미전송 E의 자리를 새 A에 넘긴다.
- **205행**　`dv.budget = check.remaining_ms;`\
  전송 지연까지 뺀 유효시간만 부여한다.
- **206행**　`dry44.stamp = s_last_cmd_ms = s_last_accepted_cmd_ms = now;`\
  검사에 통과한 경우에만 만료 기준을 이동한다.
- **207행**　`s_last_seq = s->tx;`\
  마지막 UART 요청 번호를 바꾼다.
- **208행**　`dv.target = s->command.update.target;`\
  좌우 목표를 한 쌍으로 복사한다.
- **209행**　`drive_feedback_t *r = &dv.reply.report;`\
  회신 상태에 접근한다.
- **210행**　`r->accepted_seq = s->command.update.target_seq;`\
  이번 목표의 접수 순번을 먼저 올린다.
- **211행**　`r->state = DRIVE_REPLY_ACCEPTED;`\
  접수를 알리고 실제 적용은 나중에 보고한다.
- **212행**　`int v[] = {dv.target.left_cps, dv.target.right_cps};`\
  좌우 값을 배열 순서로 맞춘다.
- **213행**　`bool zero = !v[0] && !v[1];`\
  양쪽 모두 0인지 확인한다.
- **214행**　`bool change = zero;`\
  양쪽 0이면 정지 관측이 필요하다.
- **215행**　`for (unsigned i=0; i<2; ++i)`\
  각 축의 방향을 살핀다.
- **216행**　`if (v[i] && dv_sign(v[i]) != trk.plan.sign[i]) change = true;`\
  정지 축 시작이나 부호 전환을 감지한다.
- **217행**　`if (change && !dv.changing) {`\
  이미 대기 중이면 정지 기준을 반복해 지우지 않는다.
- **218행**　`motor_output_stop_all();`\
  먼저 두 축 출력을 끈다.
- **219행**　`air48.on = air48.off = 0;`\
  종료 요약에서 직전 구간 시각을 분리한다.
- **220행**　`dv.changing = true;`\
  방향 변경 준비 상태로 둔다.
- **221행**　`dv_reset_still(now);`\
  정지 관측을 새로 시작한다.
- **222행**　`memset(&g179, 0, sizeof g179);`\
  기존 계산과 대기 PWM을 버린다.
- **223행**　`trk.tracking = false;`\
  유지 제어 중이라는 표시를 내린다.
- **224행**　`trk.integral[0] = trk.integral[1] = 0;`\
  반대 방향으로 적분이 넘어가지 않게 한다.
- **225행**　`if (air48.phase != A48_ARM) air48.phase = A48_ZERO;`\
  최초 ARM 외에는 무출력 상태로 이동한다.
- **226행**　`}`\
  이 처리 범위를 닫는다.
- **227행**　`if (zero) {`\
  양쪽 정지 목표를 별도로 처리한다.
- **228행**　`r->applied_seq = r->accepted_seq;`\
  이미 출력이 0이므로 이 목표는 반영되었다.
- **229행**　`r->state = dv.quiet >= 2U ? DRIVE_REPLY_STOPPED : DRIVE_REPLY_OUTPUT_OFF;`\
  정지 관측 여부에 따라 출력 차단과 정지 확인을 나눈다.
- **230행**　`} else if (!dv.changing) {`\
  방향을 바꿀 필요가 없는 비영 목표를 처리한다.
- **231행**　`for (unsigned i=0; i<2; ++i) {`\
  왼쪽과 오른쪽을 따로 본다.
- **232행**　`trk.plan.goal[i] = trk_abs(v[i]);`\
  부호와 분리한 속도 크기를 기존 PI 목표로 둔다.
- **233행**　`if (v[i] || !trk.plan.sign[i]) continue;`\
  0으로 바뀐 축만 아래 처리가 필요하다.
- **234행**　`trk.plan.sign[i] = 0;`\
  해당 축의 방향 사용을 중단한다.
- **235행**　`trk.integral[i] = 0;`\
  그 축의 적분값만 지운다.
- **236행**　`if (air48.phase == A48_RUN) {`\
  출력 중이면 다음 쓰기에서 끄도록 준비한다.
- **237행**　`/* Discard an uncommitted pair. Drop this channel at the next`\
  미반영 PWM 한 쌍은 폐기한다.
- **238행**　`* guarded write without changing the other channel's DIR. */`\
  다른 축은 직전 출력 방향을 보존한다.
- **239행**　`if (!g179.pending) {`\
  이미 대기 중인 쓰기의 제한 시간을 늘리지 않는다.
- **240행**　`g179.pending = true;`\
  새 쓰기를 예약한다.
- **241행**　`g179.pending_ms = now;`\
  대기 시작 시각을 기억한다.
- **242행**　`}`\
  이 처리 범위를 닫는다.
- **243행**　`g179.axis[i].next = 0;`\
  멈출 축에 0을 예약한다.
- **244행**　`g179.axis[1U-i].next = g179.axis[1U-i].applied;`\
  계속 돌 축은 기존 출력으로 유지한다.
- **245행**　`dv.selected = 0;`\
  한 축만 끈 조작을 새 쌍 전체 적용으로 기록하지 않는다.
- **246행**　`}`\
  이 처리 범위를 닫는다.
- **247행**　`}`\
  이 처리 범위를 닫는다.
- **248행**　`}`\
  이 처리 범위를 닫는다.
- **249행**　`dv_ack(s->tx, s->crc);`\
  수락한 SET의 순번과 CRC를 되돌린다.
- **250행**　`}`\
  이 처리 범위를 닫는다.
- **252행**　`/* Only select a target with a current arm-tagged sample. Reset the position`\
  현재 ARM 표식이 붙은 표본만 방향 준비에 쓴다.
- **253행**　`* origin after coast, before asking the existing writer to settle the pins. */`\
  관성 이동 뒤 위치 원점을 다시 잡는다.
- **254행**　`static void dv_ready(uint32_t now)`\
  정지에서 방향 설정과 기동 대기로 넘어간다.
- **255행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **256행**　`if (!dv.active || !dv.changing || dv.quiet < 2U ||`\
  세션이 살아 있고 두 구간 정지 확인이 있어야 한다.
- **257행**　`(!dv.target.left_cps && !dv.target.right_cps) ||`\
  목표가 계속 양쪽 0이면 재출발하지 않는다.
- **258행**　`!s_encoder_sample.arm_valid || s_encoder_sample.arm_seq != s_encoder_arm_seq) return;`\
  현재 세션과 다른 엔코더 표본을 거른다.
- **259행**　`int v[] = {dv.target.left_cps, dv.target.right_cps};`\
  두 축 최신 목표를 꺼낸다.
- **260행**　`for (unsigned i=0; i<2; ++i) {`\
  각 축의 계획을 갱신한다.
- **261행**　`trk.plan.sign[i] = dv_sign(v[i]);`\
  출력 방향을 설정한다.
- **262행**　`trk.plan.goal[i] = trk_abs(v[i]);`\
  목표 크기는 양수로 둔다.
- **263행**　`dry44.id.tag[6+i] = v[i] < 0 ? 'R' : 'F';`\
  기존 드라이버가 읽는 전진·후진 표시를 쓴다.
- **264행**　`}`\
  이 처리 범위를 닫는다.
- **265행**　`if (trk_write(0,0) != HAL_OK || !air48_pwm(0,0)) { air48_trip("dv_zero"); return; }`\
  방향을 바꾸며 0을 쓰고 실제 0인지 검사한다.
- **266행**　`dv.changing = false;`\
  정지 관측 단계를 끝낸다.
- **267행**　`dry44.left = s_encoder_sample.left_count;`\
  새 방향의 왼쪽 원점을 정한다.
- **268행**　`dry44.right = s_encoder_sample.right_count;`\
  새 방향의 오른쪽 원점을 정한다.
- **269행**　`memset(&g179, 0, sizeof g179);`\
  이전 관측과 대기 출력을 제거한다.
- **270행**　`air48.phase = A48_REST;`\
  방향 안정화 대기로 이동한다.
- **271행**　`air48.since = now;`\
  400 ms 대기의 기준 시각을 정한다.
- **272행**　`}`\
  이 처리 범위를 닫는다.
- **274행**　`static void dv_applied(uint32_t seq)`\
  실제로 반영한 목표 번호를 보고한다.
- **275행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **276행**　`if (!dv.active || !seq || seq <= dv.reply.report.applied_seq) return;`\
  비활성·0·이미 보고한 순번을 무시한다.
- **277행**　`dv.reply.report.applied_seq = seq;`\
  적용 번호를 단조 증가시킨다.
- **278행**　`dv_event(seq == dv.reply.report.accepted_seq ? DRIVE_REPLY_APPLIED : DRIVE_REPLY_ACCEPTED);`\
  더 새 접수가 있으면 ACCEPTED를 유지하고 아니면 APPLIED로 바꾼다.
- **279행**　`}`\
  이 처리 범위를 닫는다.
- **281행**　`static void dv_line(const char *line, size_t len)`\
  UART 한 줄을 BEGIN, END, SET 순으로 분류한다.
- **282행**　`{`\
  위 함수 또는 조건의 처리 범위를 연다.
- **283행**　`if (len + 1U >= LINK44_SIZE) return;`\
  줄바꿈을 복구할 버퍼 공간부터 확인한다.
- **284행**　`char wire[LINK44_SIZE];`\
  로컬 수신 줄을 준비한다.
- **285행**　`memcpy(wire,line,len);`\
  원문 길이만큼 복사한다.
- **286행**　`wire[len++] = '\n';`\
  공통 디코더가 요구하는 LF를 되붙인다.
- **287행**　`uint32_t now = HAL_GetTick();`\
  STM32 수신 시각을 잡는다.
- **288행**　`if (!dv.active) {`\
  세션을 아직 열지 않은 경우다.
- **289행**　`drive_rx_begin_t b;`\
  BEGIN을 받을 구조체를 준비한다.
- **290행**　`if (drive_decode_begin(wire,len,&b)) dv_open(&b,now);`\
  디코딩이 성공할 때만 시작 검사를 호출한다.
- **291행**　`return;`\
  이 상태에서는 나머지 요청을 사용하지 않는다.
- **292행**　`}`\
  이 처리 범위를 닫는다.
- **293행**　`drive_rx_end_t end;`\
  END 후보를 담는다.
- **294행**　`if (drive_decode_end(wire,len,&end) &&`\
  종료 형식과 CRC를 확인한다.
- **295행**　`drive_session_matches(&dv.begin.session,&end.request.session) &&`\
  현재 소유자·두 기동·세션이 일치하는지 본다.
- **296행**　`end.tx > s_last_seq && end.tx - dv.begin.base < LINK44_COUNT) {`\
  과거 번호와 예약 범위 밖의 번호를 막는다.
- **297행**　`s_last_seq = end.tx;`\
  정지 요청 자체의 순번을 보존한다.
- **298행**　`dv.reply.report.end_reason = end.request.reason;`\
  외부의 종료 사유를 우선 저장한다.
- **299행**　`air48_trip("dv_end");`\
  공용 차단 함수로 두 PWM부터 끈다.
- **300행**　`dv_ack(end.tx,end.crc);`\
  출력 차단 상태와 END 번호를 A로 보낸다.
- **301행**　`return;`\
  정지 요청을 SET으로 다시 다루지 않는다.
- **302행**　`}`\
  이 처리 범위를 닫는다.
- **303행**　`drive_rx_set_t s;`\
  속도 갱신 후보를 담는다.
- **304행**　`if (drive_decode_set(wire,len,&s)) dv_set(&s,now);`\
  SET 디코딩이 성공해야 목표 검사에 들어간다.
- **305행**　`}`\
  이 처리 범위를 닫는다.

## [air48.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc)

기존 보호 검사·속도 관측·최종 PWM 쓰기를 수행한다. DV1이 고른 목표를 g179_observe와 trk_update로 보내고 쓰기 결과를 회신에 반영한다.

### [air48.inc 23~33행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L23-L33)

- **26행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.
- **28행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **29행**　`static const char *air48_guard(uint32_t *clock, bool tx_only);`\
  보호 함수가 뒤에 정의되어도 새 구현에서 호출할 수 있게 한다.
- **30행**　`#include "drive_runtime.inc"`\
  기존 제어기와 상태를 공유하는 위치에 DV1 처리를 넣는다.

### [air48.inc 64~70행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L64-L70)

- **67행**　`dv_off(reason);`\
  실제 출력 차단 후 세션을 종료 관측으로 보낸다.

### [air48.inc 143~152행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L143-L152)

- **146행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **147행**　`const char *expired = dv_deadline(now);`\
  현재 목표와 총 시간 기한을 확인한다.
- **148행**　`if (expired) return expired;`\
  기한이 다하면 해당 사유를 반환한다.
- **149행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [air48.inc 210~236행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L210-L236)

- **213행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **214행**　`if (dv.active && dv.changing) {`\
  아직 방향을 준비 중인 무출력 구간을 처리한다.
- **215행**　`if (s_left_cps >= G179_MAX_CPS || s_left_cps <= -G179_MAX_CPS ||`\
  왼쪽 양·음 방향의 과속을 확인한다.
- **216행**　`s_right_cps >= G179_MAX_CPS || s_right_cps <= -G179_MAX_CPS) return "speed";`\
  오른쪽도 같은 크기 기준으로 차단한다.
- **217행**　`if (pending) return "dma_pending";`\
  센서 갱신이 지연되면 중단한다.
- **218행**　`air48.last_sample = e.sample_ms;`\
  현재 표본을 처리한 것으로 기록한다.
- **219행**　`air48.poll = now;`\
  최근 감시 시각을 갱신한다.
- **220행**　`return NULL;`\
  무출력 구간에서는 기존 주행 PI를 돌리지 않는다.
- **221행**　`}`\
  이 처리 범위를 닫는다.
- **222행**　`bool calculation = dv.active && run && !g179.pending && !pending &&`\
  이번에 새 PI 계산이 가능한지 구분한다.
- **223행**　`air48.left_ms != g179.window && now - air48.on >= trk.plan.boost_ms &&`\
  새 속도 구간이며 기동 시간이 지나야 한다.
- **224행**　`now - air48.on >= air48.left_ms - g179.window;`\
  완전한 측정 구간인지 확인한다.
- **225행**　`const char *why = g179_observe(e, now, pending);`\
  기존 엔코더와 PI 처리기를 호출한다.
- **226행**　`if (calculation && !why) {`\
  이번 처리에서 이상 없이 계산했는지 본다.
- **227행**　`dv.selected = dv.reply.report.accepted_seq;`\
  계산에 쓰인 순번을 별도로 고정한다.
- **228행**　`if (!g179.pending) dv_applied(dv.selected);`\
  PWM이 같아 새 쓰기가 필요 없으면 적용으로 기록한다.
- **229행**　`}`\
  이 처리 범위를 닫는다.
- **230행**　`return why;`\
  기존 관측 함수의 이상 사유를 호출자에게 전한다.
- **231행**　`#else`\
  이 기능이 꺼진 구성에서는 기존 분기로 이어진다.
- **233행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [air48.inc 324~333행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L324-L333)

- **327행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **328행**　`dv_publish();`\
  대기 중인 A 또는 E를 송신 칸에 올린다.
- **329행**　`dv_observe_stop(now);`\
  활성 구동이 끝났어도 정지 표본을 관측한다.
- **330행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [air48.inc 349~361행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L349-L361)

- **352행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **353행**　`if (dv.active) {`\
  DV1의 첫 출력 준비 조건을 구분한다.
- **354행**　`if (now - air48.since >= 500U) { air48_trip("start_late"); return false; }`\
  기동 대기 500 ms 내에 조건을 못 맞추면 중단한다.
- **355행**　`return !dv_deadline(now) && !s_line_len && !ring_buffer_available(&s_rx_rb) &&`\
  기한이 남고 미처리 입력이 없어야 한다.
- **356행**　`!dry44.pending;`\
  보내지 않은 응답도 없어야 한다.
- **357행**　`}`\
  이 처리 범위를 닫는다.
- **358행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [air48.inc 384~397행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L384-L397)

- **387행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **388행**　`if (dv.active && dv.changing) {`\
  시작 또는 방향 변경 중 검사한다.
- **389행**　`const char *fault = air48_guard(&now, false);`\
  현재 보호 조건을 먼저 확인한다.
- **390행**　`if (fault) air48_trip(fault);`\
  이상이면 종료한다.
- **391행**　`else if (!s_line_len && !ring_buffer_available(&s_rx_rb)) dv_ready(now);`\
  수신 줄이 비어 있을 때만 방향을 준비한다.
- **392행**　`return;`\
  같은 루프에서 곧바로 기동하지 않는다.
- **393행**　`}`\
  이 처리 범위를 닫는다.
- **394행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [air48.inc 406~412행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L406-L412)

- **409행**　`if (dv_deadline(at) || at - dry44.stamp >= LINK44_LEASE || at - air48.last_sample > 20U ||`\
  실제 PWM 쓰기 직전 목표 기한도 다시 검사한다.

### [air48.inc 463~471행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L463-L471)

- **466행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **467행**　`dv_applied(dv.selected);`\
  쓰기 성공 후 계산에 실제로 사용한 목표 번호를 기록한다.
- **468행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

### [air48.inc 521~532행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L521-L532)

- **524행**　`#if TMR_TRACK183_ENABLED`\
  이 보드의 TRK183 기능을 선택했을 때만 포함한다.
- **525행**　`if (dv.active) {`\
  첫 출력 성공 시에만 DV1 이력을 갱신한다.
- **526행**　`if (!dv.started) { dv.first_on = now; dv.started = true; }`\
  방향을 바꿔도 전체 시간은 처음 출력부터 계속 잰다.
- **527행**　`dv_applied(dv.reply.report.accepted_seq);`\
  기동 출력에 사용한 목표 순번을 알린다.
- **528행**　`}`\
  이 처리 범위를 닫는다.
- **529행**　`#endif`\
  선택적으로 컴파일하는 영역이 끝난다.

## [track183.inc](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc)

시험 설정과 사용자의 입력, 수신 상태와 기록을 관리한다. 준비·G 입력으로 요청을 보내고 pv_snapshot 응답으로 다음 갱신과 종료를 결정한다.

### [track183.inc 56~62행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L56-L62)

- **59행**　`"<header><div><strong>TMR　/　TRK183　·　PI DV1　/　PWM·P TX1</strong><h1>궤도 주행 통합 시험</h1></div>\n"`\
  화면 제목에 PI와 PWM·P가 사용하는 형식을 구분해 보여 준다.

### [track183.inc 220~229행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L220-L229)

- **223행**　`"function targets(){return plan.goal.map((v,i)=>plan.dirs[i]==='R'?-v:v)}\n"`\
  화면에서 고른 후진 방향에 음수 부호를 붙인다.
- **226행**　`"    view.edit===true&&now()-at<150&&(record?.wire==='DV1'?targets().every((v,i)=>v===view.goal?.[i]):view.plan===encode(plan));\n"`\
  편집 전 DV1의 실제 목표 또는 기존 TX1 계획이 화면과 같은지 확인한다.

### [track183.inc 351~359행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L351-L359)

- **354행**　`"  if(plan.mode==='I'&&view.dv1!==true)return lost();\n"`\
  PI 사용 시 상대의 DV1 지원을 명시적으로 요구한다.
- **355행**　`"  if(plan.mode==='I'&&view.dv1){record.wire='DV1';record.planWire=encode(plan)}\n"`\
  이번 기록에 통신 종류와 시작 설정 문자열을 저장한다.
- **356행**　`"  send(record.wire==='DV1'?'DV1_RUN':'TX1_RUN',',k='+view.k44+',v='+encode(plan));\n"`\
  PI와 기존 수동 시험에 맞는 시작 명령을 선택한다.

### [track183.inc 430~467행](https://github.com/pr0ved99/TIL/blob/249fbff852791349db38a9000c69f5d6da9cd1d1/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/ui/track183.inc#L430-L467)

- **433행**　`"    draw();start();\n"`\
  최신 상태를 그리고 시작 조건을 확인한다.
- **434행**　`"    if(x.dv1&&x.owner&&x.source==='ros2'){result.textContent='ROS 2 · '+x.state;detail.textContent='접수 '+x.accepted+' · 적용 '+x.applied+' · '+x.reason}\n"`\
  다른 주체가 ROS 2로 운전 중이면 관측만 한다.
- **435행**　`"    return;\n"`\
  직접 운전 중인 경우의 처리를 건너뛴다.
- **439행**　`"  if(record.wire==='DV1'){\n"`\
  현재 PI 기록만 전용 경로에서 처리한다.
- **440행**　`"    if(x.phase==='OPENING'&&x.owner===epoch.session&&!record.control)return;\n"`\
  시작 예약 중에는 확정된 제어 번호를 기다린다.
- **441행**　`"    if(!x.dv1||x.source!=='browser'||x.owner!==epoch.session||x.sel!==1||x.target!==epoch.target||\n"`\
  출처, 연결, 선택과 구동 축이 맞는지 검사한다.
- **442행**　`"       !positive(x.stm)||!positive(x.control)||x.applied>x.accepted)return lost();\n"`\
  기동·제어 번호와 적용 순번의 범위를 검사한다.
- **443행**　`"    if(record.control&&(record.control!==x.control||record.stm!==x.stm))return lost();\n"`\
  중간에 바뀐 기동이나 세션으로 제어를 넘기지 않는다.
- **444행**　`"    record.control=x.control;record.stm=x.stm;\n"`\
  확인한 제어 세션과 기동 번호를 저장한다.
- **445행**　`"    if(x.phase==='LINK_UNCONFIRMED')return finish('정지 미확인 · '+x.reason);\n"`\
  근거가 없으면 정지 미확인 사유를 남긴다.
- **446행**　`"    if(x.phase==='LINK_OK'||x.phase==='LINK_ABORTED'){\n"`\
  정상 및 보호 중단 모두 정지 증거를 확인한다.
- **447행**　`"      const ok=x.state==='STOPPED'&&x.reason!=='NONE'&&x.fresh&&zero(x)&&\n"`\
  최종 상태·사유·최신 표본·양쪽 0을 검사한다.
- **448행**　`"        Array.isArray(x.still)&&((x.still[1]-x.still[0])>>>0)===100;\n"`\
  두 표본 간 100 ms 간격을 32비트 순환까지 고려해 확인한다.
- **449행**　`"      record.feedback=x;\n"`\
  저장 JSON에 보드 회신을 보관한다.
- **450행**　`"      return finish('STM32 '+x.reason+' · '+(ok?'정지 확인':'정지 미확인'),ok);\n"`\
  실제 종료 사유와 정지 확인 여부를 함께 보여 준다.
- **451행**　`"    }\n"`\
  이 처리 범위를 닫는다.
- **452행**　`"    if(x.phase==='LINK_STOP'){\n"`\
  출력 차단 뒤 증거를 모으는 구간을 처리한다.
- **453행**　`"      held=false;if(!ending)stopAt=now();ending=true;\n"`\
  키 입력을 해제하고 처음에만 대기 시각을 저장한다.
- **454행**　`"      result.textContent='출력 종료 · 정지 확인 중';draw();return;\n"`\
  사용자에게 정지 확인 진행 중임을 알린다.
- **455행**　`"    }\n"`\
  이 처리 범위를 닫는다.
- **456행**　`"    if(x.phase!=='LINK'||!x.fresh)return cancel('state');\n"`\
  갱신 단계가 틀리거나 값이 오래되면 취소한다.
- **457행**　`"    if(ending)return;\n"`\
  종료 중에는 목표를 더 보내지 않는다.
- **458행**　`"    result.textContent='PI · 접수 '+x.accepted+' · 적용 '+x.applied;draw();\n"`\
  접수와 적용 번호를 나란히 표시한다.
- **459행**　`"    if(!awaiting&&held&&positive(x.k44)&&now()-sentAt>=75){\n"`\
  G 유지, 응답 대기 없음, 유효한 표와 75 ms 이상 경과를 요구한다.
- **460행**　`"      const [l,r]=targets();\n"`\
  좌우 방향을 반영한 목표를 구한다.
- **461행**　`"      send('DV1_SET',',k='+x.k44+',sel=1,l='+l+',r='+r);\n"`\
  설정은 그대로 두고 부호 있는 속도 한 쌍만 보낸다.
- **462행**　`"    }\n"`\
  이 처리 범위를 닫는다.
- **463행**　`"    return;\n"`\
  이전 TX1 HOLD와 중복 송신하지 않는다.
- **464행**　`"  }\n"`\
  이 처리 범위를 닫는다.
