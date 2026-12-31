# 3-2 · BEGIN 송신 코드 한 줄씩 읽기

**현행 소스**　[주행 코드 대조표](../../TRK183_Drive_Names_ko.md) · [현재 PI 계산을 한 줄씩 읽기](drive_pi_walkthrough.md)　아래 예제는 3-2단계의 `ee41d8e2` 기준이다. [현재 BEGIN 송신 함수](../../esp32_wifi_link/main/bench/drive_begin_tx.inc#L62)는 62행에서 시작한다.

[기존 코드와 변경 이유](drive_begin_tx.md) · [시작 요청 준비의 각 행](drive_link_walkthrough.md)

**처음 읽을 때는 54행 → 66행 → 86행 → 99행 순서로 따라가면 된다.** 54행이 UART 태스크에서 실행된다. 66행에서 한 건을 꺼내고 86행에서 전송할 문자열을 완성한 뒤 99행에서 쓴다. 다음 순회에서는 57행에서 회신을 기다린다.

## drive_begin_tx.inc

공백을 제외한 각 행을 원본 순서로 읽는다. 아래의 행 번호는 각 제목에 연결된 파일을 기준으로 한다.

### [시작 요청을 복사해 두기](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L1-L21)

- **1행**　`/* One queued start under s_stm_lock. Only the UART task consumes it.`\
  공용 잠금 안에서 시작 요청 한 건만 기다릴 수 있다는 주석이다.
- **2행**　`* owner and client come from the validated input adapter, never the packet. */`\
  호출 쪽에서 확인한 출처와 연결 번호를 사용하라는 뜻이다.
- **3행**　`static inline bool drive_queue_begin_locked(drive_owner_t owner, uint32_t client,`\
  주행을 요청한 경로와 연결 번호를 받는다. 반환값은 대기에 성공했는지다.
- **4행**　`bool source_ready, char surface,`\
  출처 승인 결과와 공중 또는 지면 표시를 받는다.
- **5행**　`const drive_start_config_t *config)`\
  시작 때 고정할 PI 설정을 읽기 전용 포인터로 받는다.
- **6행**　`{`\
  요청 접수 함수 본문을 시작한다.
- **7행**　`const uint64_t now = wifi_control_now();`\
  ESP32 시계로 요청이 들어온 시각을 저장한다.
- **8행**　`if (!source_ready || !client || !config || !s_dv1.peer_boot ||`\
  출처가 거부됐거나 연결 번호, 설정, DV1 지원 확인 중 하나라도 없으면 실패다.
- **9행**　`(owner != DRIVE_OWNER_BROWSER && owner != DRIVE_OWNER_ROS2) ||`\
  시작 주체는 브라우저와 ROS 2 두 종류만 허용한다.
- **10행**　`s_dv1.peer_boot != pair41.stm || s_dv1.request.client || preview_owner.used ||`\
  확인한 STM32 기동 번호가 다르거나 이미 대기 중이거나 기존 시험을 사용 중이면 막는다.
- **11행**　`s_dv1.owner.phase != DRIVE_IDLE || !dry44_ready_locked(now)) return false;`\
  세션이 비어 있고 기존 준비 조건이 맞을 때만 아래로 내려간다.
- **13행**　`s_dv1.request.begin = (drive_begin_t){`\
  대기용 BEGIN 구조체를 새로 만든다. 지정하지 않은 값은 0으로 시작한다.
- **14행**　`.session.stm_boot = pair41.stm, .offer = pair41.round,`\
  접수 당시 STM32 기동 번호와 보드 대조 회차를 함께 고정한다.
- **15행**　`.surface = surface, .config = *config`\
  환경과 설정을 값으로 복사한다. 이후 화면 값을 바꿔도 여기에는 영향을 주지 않는다.
- **16행**　`};`\
  대기 내용 초기화를 마친다.
- **17행**　`s_dv1.request.owner = owner;`\
  어느 경로에서 들어왔는지 기록한다.
- **18행**　`s_dv1.request.client = client;`\
  연결 번호를 저장한다. 이 값이 있는 동안 기존 시험도 시작할 수 없다.
- **19행**　`s_dv1.request.queued_at = now;`\
  7행에서 읽었던 시각을 저장한다. UART 태스크가 대기 시간을 계산할 때 쓴다.
- **20행**　`return true;`\
  대기 요청을 받았음을 알린다. 아직 전송을 확정하지 않았다.
- **21행**　`}`\
  요청 접수 함수가 끝난다.

### [취소가 언제 들어왔는지 구분하기](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L23-L39)

- **23행**　`/* A browser disconnect is local to that tab. Zero cancels either source. */`\
  특정 창 닫힘과 전체 취소를 인자로 구분한다는 주석이다.
- **24행**　`static void drive_abort_locked(uint32_t browser, const char *reason)`\
  닫힌 브라우저 번호와 사유를 받는다. 번호 0은 출처를 가리지 않는 취소다.
- **25행**　`{`\
  취소 처리 본문을 시작한다.
- **26행**　`if (s_dv1.request.client && (!browser || (s_dv1.request.owner == DRIVE_OWNER_BROWSER &&`\
  대기 중인 요청이 있고 전체 취소이거나 브라우저에서 온 요청인지 검사한다.
- **27행**　`s_dv1.request.client == browser))) {`\
  특정 창 취소라면 연결 번호까지 같아야 한다.
- **28행**　`s_dv1.request.client = 0;`\
  0을 써서 대기를 지운다. 다음 UART 순회에서 이 요청을 꺼낼 수 없다.
- **29행**　`s_dv1.failure = reason;`\
  보내기 전에 지운 원인을 기록한다.
- **30행**　`}`\
  대기 요청 취소 분기를 닫는다.
- **32행**　`drive_owner_state_t *owner = &s_dv1.owner;`\
  확정된 제어권을 가리키는 포인터를 얻는다.
- **33행**　`if (owner->phase == DRIVE_IDLE || owner->phase == DRIVE_CLOSING) return;`\
  아직 예약이 없거나 이미 종료 처리 중이면 추가 정지를 예약하지 않는다.
- **34행**　`if (browser && (owner->session.owner != DRIVE_OWNER_BROWSER ||`\
  특정 창을 닫은 경우 실제 세션의 출처가 브라우저인지 본다.
- **35행**　`owner->slot.ws_session_id != browser)) return;`\
  다른 창의 세션이면 종료하지 않고 돌아간다.
- **36행**　`drive_owner_close(owner);`\
  3-1 함수가 새 목표를 보낼 권한을 지우고 상태를 CLOSING으로 바꾼다. 세션 식별 정보는 남는다.
- **37행**　`s_dv1.failure = reason;`\
  확정한 뒤 처음 발생한 실패 사유를 기록한다.
- **38행**　`preview_owner.used = preview_owner.stop_requested = true;`\
  기존 시험의 시작을 막고 독립 정지 전송을 요청한다. 여기서 직접 UART를 쓰지 않는다.
- **39행**　`}`\
  취소 처리가 끝난다.

### [연속 번호의 시작값 찾기](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L41-L51)

- **41행**　`/* Peek at the shared cursor without consuming a partial range on failure. */`\
  공용 전송 번호를 확정하기 전에 후보만 계산한다는 주석이다.
- **42행**　`static uint32_t drive_begin_base(void)`\
  첫 번호를 반환한다. 0은 사용 가능한 구간이 없다는 뜻이다.
- **43행**　`{`\
  번호 후보 계산을 시작한다.
- **44행**　`uint64_t base = s_wifi_uart_next_seq;`\
  기존 UART의 다음 번호를 64비트로 복사해 32비트 끝에서 0으로 돌아가는 일을 막는다.
- **45행**　`const uint32_t reserved[] = {s_stm_startup.disarm_seq, s_stm_startup.ping_seq};`\
  기동 때 정지와 연결 확인에 따로 쓴 두 번호를 나열한다.
- **46행**　`for (unsigned i = 0; i < 2; ++i) {`\
  두 예약 번호를 차례로 확인한다.
- **47행**　`if (reserved[i] >= base && reserved[i] - base < LINK44_SPAN)`\
  예약 번호가 이번 후보부터 4096개 안에 들어가는지 확인한다. 먼저 크기를 비교해 음수가 되는 뺄셈을 피한다.
- **48행**　`base = (uint64_t)reserved[i] + 1U;`\
  충돌하면 해당 번호 바로 뒤로 후보를 옮긴다. 덧셈 전에 64비트로 확장한다.
- **49행**　`}`\
  두 번호의 확인을 마친다.
- **50행**　`return base <= UINT32_MAX && drive_base_valid((uint32_t)base) ? (uint32_t)base : 0;`\
  첫 번호가 32비트 안에 있고 마지막 독립 정지 번호까지 들어갈 때만 돌려준다.
- **51행**　`}`\
  공용 번호를 변경하지 않고 후보 계산을 마친다.

### [회신을 기다리거나 새 요청을 한 번 보내기](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/drive_begin_tx.inc#L53-L104)

- **53행**　`/* Called with the lock held. Consume each queued request at most once. */`\
  호출자가 잠금을 잡고 진입하며 요청 한 건을 최대 한 번 처리한다는 주석이다.
- **54행**　`static void drive_begin_step_locked(void)`\
  UART 태스크가 매번 호출하는 함수다. 대기 요청과 첫 회신 기한을 관리한다.
- **55행**　`{`\
  한 번의 처리를 시작한다.
- **56행**　`const uint64_t now = wifi_control_now();`\
  이번 검사에 사용할 현재 시각을 읽는다.
- **57행**　`if (s_dv1.owner.phase == DRIVE_OPENING) {`\
  이미 BEGIN을 보낸 세션은 첫 회신을 기다리는 분기로 간다.
- **58행**　`if (now < s_dv1.sent_at || now - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS)`\
  시각이 뒤로 갔거나 송신 확정 후 150 ms가 지났는지 본다.
- **59행**　`drive_abort_locked(0, "ack_timeout");`\
  첫 회신이 늦었다는 사유로 전체 취소를 요청한다.
- **60행**　`else if (!dry44_inputs_locked(now) || pair41.queued ||`\
  기존 전압과 정지 입력이 깨졌거나 새 보드 대조 응답이 대기 중인지 본다.
- **61행**　`pair41.stm != s_dv1.begin.session.stm_boot || pair41.stm != s_dv1.peer_boot)`\
  현재 STM32가 BEGIN을 보낸 대상 및 DV1 지원을 확인했던 기동과 여전히 같은지 본다.
- **62행**　`drive_abort_locked(0, "link_inputs");`\
  조건이 어긋났으면 주행 권한을 회수하고 독립 정지를 요청한다.
- **63행**　`return;`\
  기다리는 동안 같은 BEGIN을 다시 보내지 않고 돌아간다.
- **64행**　`}`\
  첫 회신 대기 분기가 끝난다.
- **66행**　`const uint32_t client = s_dv1.request.client;`\
  현재 대기 중인 연결 번호를 지역 변수에 옮긴다.
- **67행**　`if (!client) return;`\
  0이면 새로 보낼 것이 없다.
- **68행**　`s_dv1.request.client = 0;`\
  대기 칸을 비운다. 아래에서 실패해도 다음 순회에서 같은 요청을 다시 실행하지 않는다.
- **69행**　`s_dv1.failure = "link_inputs";`\
  아래 기본 조건에서 거부되면 남길 사유다. 구체적인 사유가 생기거나 전송이 확정되면 바꾼다.
- **70행**　`drive_begin_t begin = s_dv1.request.begin;`\
  접수했던 설정과 회차를 지역 변수에 복사한다.
- **71행**　`if (dp.phase != DP_IDLE || preview_owner.stop_requested ||`\
  기존 시험이 진행 중이거나 독립 정지가 요청된 상태인지 먼저 본다.
- **72행**　`s_stm_startup.state != STM_STARTUP_READY || now < s_dv1.request.queued_at ||`\
  STM32 초기 준비가 끝나지 않았거나 시계가 접수 시각보다 과거이면 거부한다.
- **73행**　`begin.session.stm_boot != pair41.stm || pair41.stm != s_dv1.peer_boot ||`\
  접수할 때 기록한 기동 번호와 지원 확인을 현재 STM32에 대조한다.
- **74행**　`begin.offer != pair41.round) return;`\
  대기 중 회차가 바뀌면 새 회차를 대신 쓰지 않고 종료한다.
- **76행**　`const uint64_t queue_end = s_dv1.request.queued_at + WIFI_CONTROL_QUEUE_MS;`\
  사람이 요청한 시각에 기존 대기 제한 50 ms를 더한다.
- **77행**　`const uint64_t offer_end = pair41.received + SEL67_LIMIT;`\
  STM32 대조 표본을 받은 시각에 기존 선택 한계 110 ms를 더한다.
- **78행**　`const uint64_t deadline = queue_end < offer_end ? queue_end : offer_end;`\
  두 기한 가운데 먼저 닿는 시각을 최종 경계로 정한다.
- **79행**　`begin.base = drive_begin_base();`\
  아직 공용 번호를 바꾸지 않고 BEGIN에 사용할 첫 번호를 찾는다.
- **80행**　`if (!begin.base || now >= deadline) {`\
  연속 번호가 없거나 현재 시각이 기한에 닿으면 전송을 포기한다.
- **81행**　`s_dv1.failure = begin.base ? "begin_timeout" : "sequence";`\
  번호 부족은 sequence, 시간 초과는 begin_timeout으로 구분한다.
- **82행**　`return;`\
  한 바이트도 보내지 않고 돌아간다.
- **83행**　`}`\
  번호 및 시간 거부 분기를 닫는다.
- **85행**　`char line[LINK44_SIZE];`\
  128바이트 지역 배열을 준비한다. BEGIN은 LF를 포함해 121바이트를 사용한다.
- **86행**　`const int n = drive_prepare_begin_locked(line, sizeof line, begin,`\
  배열, 배열 크기와 시작 설정을 기존 준비 함수에 넘긴다.
- **87행**　`s_dv1.request.owner, client, deadline);`\
  주체, 연결 번호, 기한도 전달한다. 함수는 문자열 완성 직후 시각을 한 번 더 검사한다.
- **88행**　`if (!n) {`\
  길이가 0이면 요청이 거절된 것이다.
- **89행**　`s_dv1.failure = wifi_control_now() >= deadline ? "begin_timeout" : "begin_invalid";`\
  기한을 넘겼는지에 따라 시간 초과와 설정 등 준비 실패를 구분한다.
- **90행**　`return;`\
  공용 번호와 회차를 쓰지 않고 돌아간다.
- **91행**　`}`\
  준비 실패 분기가 끝난다.
- **93행**　`/* Commit before unlocking. A cancellation from here on requires DISARM. */`\
  여기까지 왔다면 잠금을 풀기 전에 번호와 회차를 확정한다. 이후 취소에는 독립 정지가 필요하다.
- **94행**　`s_wifi_uart_next_seq = (uint64_t)begin.base + LINK44_SPAN;`\
  첫 번호가 100이면 100부터 4195까지 확보하고 다음 공용 번호를 4196으로 바꾼다.
- **95행**　`pair41_drop_locked("CHECK");`\
  현재 회차를 대기 상태에서 내려 같은 회차를 다시 사용하지 못하게 한다.
- **96행**　`s_dv1.sent_at = wifi_control_now();`\
  첫 회신의 대기 시간을 계산할 기준 시각을 저장한다. UART 쓰기에 걸리는 시간도 포함된다.
- **97행**　`s_dv1.failure = NULL;`\
  69행의 임시 실패 사유를 지운다.
- **98행**　`xSemaphoreGive(s_stm_lock);`\
  UART 쓰기가 끝나기를 기다리는 동안 창 닫힘 등 다른 처리가 가능하도록 잠금을 푼다.
- **99행**　`const int written = uart_write_bytes(STM_UART_PORT, line, (size_t)n);`\
  STM32 연결 포트에 n바이트만 쓴다. 마지막 LF는 포함하고 C 문자열 끝의 NUL은 제외한다.
- **100행**　`xSemaphoreTake(s_stm_lock, portMAX_DELAY);`\
  결과를 공유 상태에 반영할 수 있도록 잠금을 다시 얻는다.
- **101행**　`if (written != n) drive_abort_locked(0, "short_write");`\
  기록된 길이가 다르면 일부만 보냈을 수 있으므로 다시 보내지 않고 독립 정지를 요청한다.
- **102행**　`else if (wifi_control_now() - s_dv1.sent_at >= WIFI_CONTROL_ACK_MS)`\
  전부 썼더라도 그 사이 150 ms가 지났는지 확인한다.
- **103행**　`drive_abort_locked(0, "ack_timeout");`\
  기한을 넘겼으면 첫 회신을 계속 기다리지 않고 독립 정지를 요청한다.
- **104행**　`}`\
  잠금을 보유한 상태로 preview_step()에 돌아간다.

## 기존 파일에서 달라진 줄

`bench_owner.inc`의 상태, 문자열 준비와 기존 시험 검사 부분은 [109~162행 해설](drive_link_walkthrough.md)에서 확인할 수 있다. 나머지 연결 부분은 아래에 모았다.

### [bench/bench_owner.inc](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc) · 창과 연결 종료, 수동 정지

- **26행**　`#if TMR_TRACK183_ENABLED`\
  TRK183 구성에서만 취소 함수 선언을 읽는다.
- **27행**　`static void drive_abort_locked(uint32_t browser, const char *reason);`\
  창 닫힘 함수보다 뒤에 있는 취소 함수를 미리 선언한다.
- **28행**　`#endif`\
  선언 범위가 끝난다.
- **33행**　`#if TMR_TRACK183_ENABLED`\
  현재 구성이 TRK183일 때만 새 경로도 확인한다.
- **34행**　`if (id) drive_abort_locked(id, "owner_closed");`\
  유효한 창 번호가 있을 때만 해당 창의 요청을 취소한다. 0을 잘못 넘겨 전체를 취소하지 않도록 한다.
- **35행**　`#endif`\
  기존 창 정리 처리는 그대로 이어진다.
- **46행**　`#if TMR_TRACK183_ENABLED`\
  TRK183 구성에서 전체 단절 처리를 추가한다.
- **47행**　`drive_abort_locked(0, "transport_lost");`\
  0을 전달해 전체 통신이 끊긴 경우 대기 요청을 지우고 진행 중인 세션은 닫는다.
- **48행**　`#endif`\
  이후 기존 시험과 티켓 정리를 이어간다.
- **225행**　`#if TMR_TRACK183_ENABLED`\
  일반 명령 중 DISARM으로 확인된 경우에만 이 지점에 도달한다.
- **226행**　`drive_abort_locked(0, "manual_stop");`\
  어느 창에서 정지를 요청해도 먼저 새 주행의 권한을 거둔다.
- **227행**　`#endif`\
  기존 시험의 정지 접수 코드로 돌아간다.

### [wifi_link_main.c](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c) · 전압 이상, 송신 호출과 독립 정지

- **2220행**　`drive_abort_locked(0, "k1_lost");`\
  K1 전압을 무효화할 때 시작 대기 또는 진행 중인 세션을 취소한다.
- **2241행**　`next.seq - s_stm_k1.seq != 1U || next.ms - s_stm_k1.ms != 100U) {`\
  기존 순번과 100 ms 간격 검사를 그대로 쓰고, 조건에 해당하면 다음 두 동작을 함께 수행한다.
- **2242행**　`preview_revoke_locked("k1_changed");`\
  기존 브라우저 시험의 권한을 거둔다.
- **2243행**　`#if TMR_TRACK183_ENABLED`\
  TRK183을 사용하는 경우에만 DV1도 검사한다.
- **2244행**　`drive_abort_locked(0, "k1_changed");`\
  전압이나 표본 연속성이 깨지면 대기 중이던 요청을 취소하고 진행 중인 권한을 거둔다.
- **2245행**　`#endif`\
  조건부 컴파일을 닫는다.
- **2246행**　`}`\
  전압 이상과 순번 이상을 처리한 분기를 마친다.
- **2415행**　`#if TMR_TRACK183_ENABLED`\
  TRK183이 켜졌는지 확인한다.
- **2416행**　`#include "bench/drive_begin_tx.inc"`\
  위에 정의된 UART 상태와 전송 함수를 이용할 수 있는 위치에 새 파일을 포함한다.
- **2417행**　`#endif`\
  다른 구성에서는 이 파일을 읽지 않는다.
- **2456행**　`uint32_t seq = 0;`\
  예약한 정지 번호가 아직 없다는 뜻으로 0부터 시작한다.
- **2457행**　`dp.failure = "manual_stop";`\
  일반 정지 요청일 때 적용할 기본 사유를 보관한다.
- **2458행**　`#if TMR_TRACK183_ENABLED`\
  TRK183에서만 새 세션의 정지 번호를 가져온다.
- **2459행**　`if (s_dv1.owner.phase == DRIVE_CLOSING) {`\
  세션을 닫는 중인지 확인한다.
- **2460행**　`seq = s_dv1.begin.base + LINK44_SPAN - 1U;`\
  예약 구간의 끝 번호를 가져온다. 첫 번호가 100이면 4195다.
- **2461행**　`dp.failure = s_dv1.failure;`\
  단순 수동 정지로 덮어쓰지 않도록 첫 실패 사유를 가져온다.
- **2462행**　`}`\
  예약 번호를 찾는 분기를 닫는다.
- **2463행**　`#endif`\
  구성에 따른 분기를 마친다.
- **2464행**　`if (!seq && !wifi_uart_allocate_seq(&seq)) {`\
  미리 확보한 번호가 없을 때만 일반 발급기를 호출한다. 실패 시 기존 정지 미확인 분기로 들어간다.
- **2506행**　`#if TMR_TRACK183_ENABLED`\
  공용 잠금을 잡고 기존 시험 정리를 마친 시점이다. TRK183에서만 새 송신 처리를 추가한다.
- **2507행**　`drive_begin_step_locked();`\
  새 요청을 보내거나 이전 BEGIN의 첫 회신 기한을 검사한다. 정지 요청은 아래 기존 코드가 실행한다.
- **2508행**　`#endif`\
  이후 기존 시험 처리 순서는 유지된다.
