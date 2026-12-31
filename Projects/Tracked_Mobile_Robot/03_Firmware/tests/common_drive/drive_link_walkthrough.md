# 3-2 · ESP32 시작 준비 코드 한 줄씩 읽기

**현행 소스**　[주행 코드 대조표](../../TRK183_Drive_Names_ko.md) · [현재 PI 계산을 한 줄씩 읽기](drive_pi_walkthrough.md)　아래 예제는 3-2단계의 `ee41d8e2` 기준이다. [현재 BEGIN 송신 함수](../../esp32_wifi_link/main/bench/drive_begin_tx.inc#L62)는 62행에서 시작한다.

[3-2 전체 흐름과 변경 이유](drive_link.md) · [3-1 저장본](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/drive_owner.h)

행 번호는 3-2단계 송신을 연결한 저장본 `ee41d8e2`을 따른다. 먼저 B에서 기동 번호를 초기화하고, [UART 송신부](drive_begin_tx_walkthrough.md)가 A를 호출해 예약을 확정한다. 빈 줄은 생략했다.

## [A · BEGIN 준비와 기존 시험의 시작 검사](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/bench/bench_owner.inc#L109-L162)

- **109행**　`#if TMR_TRACK183_ENABLED`\
  TRK183을 켠 구성에서만 새 상태와 도우미 함수를 컴파일한다.
- **110행**　`#include "../drive_owner.h"`\
  현재 파일은 `main/bench` 안에 있으므로 한 단계 위 `main`의 3-1 헤더를 읽는다.
- **112행**　`static struct {`\
  이 소스 안에서 기동 후 계속 유지할 상태 한 개를 선언한다. 정적 저장 기간이므로 최초에는 각 필드가 0이다.
- **113행**　`drive_owner_state_t owner;`\
  브라우저와 ROS 2가 공유할 3-1 제어권 상태다. 현재 연결, 세션 식별자, 단계를 포함한다.
- **114행**　`drive_begin_t begin;`\
  시작할 때 확정한 설정을 보관한다. 이후 SET을 생성하거나 회신을 대조할 때 같은 시작 정보를 사용한다.
- **115행**　`drive_feedback_history_t history;`\
  직접 회신을 기다리는 요청과 가장 최근에 채택한 회신을 보관한다.
- **116행**　`uint32_t peer_boot;  /* Only a verified DV1 peer may set this. TRK183 MATCH is insufficient. */`\
  DV1 지원이 확인된 STM32 기동 번호다. 초기값 0은 미확인이다. 지금은 PC 모형에서만 채운다.
- **117행**　`struct {`\
  UART 태스크가 아직 꺼내지 않은 시작 요청 한 건을 담을 구조체를 연다.
- **118행**　`drive_begin_t begin;`\
  요청 당시의 STM32 기동 번호, 회차, 환경, PI 설정을 복사해 둔다. 위 114행은 확정본을 보관한다.
- **119행**　`drive_owner_t owner;`\
  어느 경로에서 들어왔는지 브라우저와 ROS 2를 구별한다.
- **120행**　`uint32_t client;  /* zero means no request */`\
  ESP32가 부여한 연결 번호다. 0이면 보낼 요청이 없다.
- **121행**　`uint64_t queued_at;`\
  요청을 받은 ESP32 시각을 밀리초 단위로 보관한다.
- **122행**　`} request;`\
  이 필드들을 `s_dv1.request`로 묶는다.
- **123행**　`uint64_t sent_at;`\
  송신을 확정한 시각이다. 첫 회신을 기다릴 수 있는 시간을 여기서부터 센다.
- **124행**　`const char *failure;`\
  취소 또는 실패 이유를 보관한다. 값이 NULL이면 현재 기록된 실패가 없다.
- **125행**　`} s_dv1;`\
  앞의 세 필드를 묶은 실제 변수 이름이 `s_dv1`이다. 연결마다 이 변수를 따로 만들면 두 주체가 동시에 예약할 수 있다.
- **127행**　`static inline int drive_prepare_begin_locked(char *out, size_t size, drive_begin_t begin,`\
  출력 버퍼와 크기, 시작 설정을 받는다. `begin`은 값으로 받으므로 아래에서 세션과 offer를 바꿔도 호출자가 넘긴 원본은 유지된다.
- **128행**　`drive_owner_t owner, uint32_t client, uint64_t deadline)`\
  입력 승인 여부는 대기 전에 검사한다. 여기서는 출처와 연결 번호, 송신 가능한 마지막 시각의 경계값을 받는다.
- **129행**　`{`\
  `_locked`는 호출자가 공용 잠금을 잡아야 한다는 관례다. 여기서 잠금을 새로 잡지는 않는다.
- **130행**　`if (!out || !size) return 0;`\
  쓸 공간이 없으면 아무것도 기록하지 않고 길이 0을 반환한다.
- **131행**　`out[0] = '\0';`\
  이전 전송 문자열의 첫 바이트를 NUL로 지운다. 실패 후에는 반환값 0을 보고 전송을 건너뛴다.
- **132행**　`drive_owner_state_t next = s_dv1.owner;`\
  현재 제어권을 복사한다. 148행에 도달하기 전에는 새 세션 번호를 확정하지 않는다.
- **133행**　`const bool ready = s_dv1.peer_boot == pair41.stm && !preview_owner.used &&`\
  DV1 지원을 확인한 기동과 현재 STM32 기동이 같고 기존 브라우저 시험도 비어 있어야 한다.
- **134행**　`next.slot.boot_id == s_boot_id &&`\
  번호 발급기의 ESP32 기동 번호가 지금도 유효한지 확인한다.
- **135행**　`dry44_ready_locked(wifi_control_now());`\
  앞 조건을 통과했을 때만 현재 시각으로 보드 대조, 전압, 정지, offer 유효시간을 검사한다.
- **136행**　`if (!drive_owner_reserve(&next, owner, client, pair41.stm, ready)) return 0;`\
  3-1 예약 함수를 복사본에 적용한다. 번호 발급이 실패하거나 다른 주체가 이미 자리를 차지했다면 즉시 끝낸다.
- **138행**　`begin.session = next.session;`\
  3-1에서 발급한 주체, 두 기동 번호, 세션 번호 네 항목을 BEGIN에 담는다.
- **139행**　`begin.offer = pair41.round;`\
  STM32와 지금 대조 중인 회차 번호를 넣는다. 세션 번호와 용도가 다르다.
- **140행**　`const int n = drive_format_begin(out, size, &begin);`\
  2단계 함수가 PI 설정과 전송 번호 범위를 확인하고 CRC와 LF까지 채운다. 성공하면 길이는 121이다.
- **141행**　`if (!n) return 0;`\
  유효하지 않은 설정으로 BEGIN이 만들어지지 않았다면 복사본 `next`를 버리고 돌아간다.
- **142행**　`const drive_rx_frame_t frame = drive_check_frame(out, (size_t)n);`\
  완성한 한 줄을 공통 규칙으로 다시 읽어 종류와 CRC를 얻는다. `(size_t)` 변환은 길이가 양수인 시점에 한다.
- **143행**　`if (frame.kind != DRIVE_RX_BEGIN || wifi_control_now() >= deadline) {`\
  한 줄을 구성하는 사이 기한이 지났거나 BEGIN으로 복원되지 않으면 예약을 폐기한다. 기한과 정확히 같은 시각도 늦다.
- **144행**　`out[0] = '\0';`\
  실패한 문자열을 재사용하지 않도록 첫 바이트를 다시 지운다.
- **145행**　`return 0;`\
  발급기·세션·응답 기록을 건드리지 않고 실패를 알린다.
- **146행**　`}`\
  프레임 종류가 잘못된 경우의 분기를 닫는다.
- **148행**　`s_dv1.owner = next;`\
  모든 준비 검사가 성공했으므로 `OPENING`과 새 번호를 공유 상태에 반영한다. 아직 UART 전송이나 STM32 수신이 확인된 시점은 아니다.
- **149행**　`s_dv1.begin = begin;`\
  이번 회차에 사용할 BEGIN 내용을 보관한다. 이후 다른 사용자의 화면 변경이 이 사본에 섞이지 않는다.
- **150행**　`s_dv1.history = (drive_feedback_history_t){.pending = {begin.base, frame.crc}};`\
  첫 요청의 전송 번호와 CRC를 `pending`에 넣는다. 지정하지 않은 필드는 모두 0이 되어 앞 세션의 회신 번호나 시각을 남기지 않는다.
- **151행**　`return n;`\
  UART 태스크가 사용할 바이트 수를 돌려준다. 이 함수 자체는 전송하지 않는다.
- **152행**　`}`\
  이 함수에서 문자열 준비가 끝난다. 쓰기와 그 결과 처리는 송신 태스크가 맡는다.
- **153행**　`#endif`\
  새 상태와 함수를 정의하는 TRK183 조건부 구간이 끝난다.
- **155행**　`static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,`\
  여기부터 기존 브라우저 시험의 시작 요청을 처리하는 함수다. 접속 객체와 기동·세션 번호를 받는다.
- **156행**　`uint32_t request, dp_plan_t plan, bool diagnostic)`\
  요청 번호, 선택한 시험 계획, 진단 여부를 받는다. 기존 함수의 인자 순서를 유지한다.
- **157행**　`{`\
  기존 시작 처리에 앞서 새 경로가 사용 중인지 확인할 위치다.
- **158행**　`#if TMR_TRACK183_ENABLED`\
  TRK183을 켰을 때만 `s_dv1`을 읽는다. 다른 구성에는 이 변수가 없다.
- **159행**　`if (s_dv1.request.client || s_dv1.owner.phase != DRIVE_IDLE) return false;`\
  아직 세션 발급 전이어도 대기 요청이 있으면 기존 시험을 막는다. 세션 발급 후에는 IDLE로 돌아올 때까지 막는다.
- **160행**　`#endif`\
  이후의 기존 요청 검사는 TRK183 구성과 관계없이 실행한다.
- **161행**　`if (preview_owner.used ||`\
  기존 시험이 이미 사용 중이면 같은 쪽의 중복 시작도 거부한다.
- **162행**　`!preview_session_locked(s, boot, session, request)) return false;`\
  연결과 기동 번호, 세션, 요청 순번 검사를 유지한다. 본문은 163행부터 이어진다.

## [B · app_main() 초기화](https://github.com/pr0ved99/TIL/blob/ee41d8e2788c9f4d9451ce030b74e5ebf8e2fe45/Projects/Tracked_Mobile_Robot/03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L3272-L3277)

- **3272행**　`s_boot_id = esp_random();`\
  기존 앱에서 ESP32가 기동할 때 쓰는 번호를 만든다. 번호가 0이면 3-1 예약 검사에서 거부된다.
- **3273행**　`wifi_control_executor_init(&s_control, s_boot_id);`\
  기존 제어 실행기를 같은 기동 번호로 초기화한다. 그 안의 상태를 DV1용으로 재사용하지 않는다.
- **3274행**　`wifi_control_ticket_pool_init(&s_ticket_pool, s_boot_id);`\
  기존 연결에 발급하는 티켓 번호 관리도 그대로 초기화한다.
- **3275행**　`#if TMR_TRACK183_ENABLED`\
  TRK183이 활성화된 경우에만 새 번호 발급기도 초기화한다.
- **3276행**　`wifi_control_owner_init(&s_dv1.owner.slot, s_boot_id);`\
  `s_dv1.owner.slot`에 ESP32 기동 번호와 다음 제어 번호 1을 저장한다. 이후 세션을 넘길 때마다 이 줄을 다시 실행하면 번호가 중복된다.
- **3277행**　`#endif`\
  조건부 초기화를 끝낸다. 기존 `app_main()`의 나머지 초기화가 이어진다.
