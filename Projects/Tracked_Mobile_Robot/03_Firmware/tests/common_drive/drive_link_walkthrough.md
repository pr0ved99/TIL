# 3-2 · ESP32 시작 준비 코드 한 줄씩 읽기

[3-2 전체 흐름과 변경 이유](drive_link.md) · [3-1 저장본](../../esp32_wifi_link/main/drive_owner.h)

행 번호는 ESP32 소스의 실제 위치다. 빈 줄만 생략했다. 먼저 기동 때 B가 한 번 실행된다. A의 새 요청 준비 함수는 현재 [PC 검사](drive_link_host.c)에서 호출한다. 실제 UART 태스크에는 아직 연결하지 않았다.

## [A · BEGIN 준비와 기존 시험의 시작 검사](../../esp32_wifi_link/main/bench/bench_owner.inc#L99-L142)

- **99행**　`#if TMR_TRACK183_ENABLED`\
  TRK183을 켠 구성에서만 새 상태와 도우미 함수를 컴파일한다.
- **100행**　`#include "../drive_owner.h"`\
  현재 파일은 `main/bench` 안에 있으므로 한 단계 위 `main`의 3-1 헤더를 읽는다.
- **102행**　`static struct {`\
  이 소스 안에서 기동 후 계속 유지할 상태 한 개를 선언한다. 정적 저장 기간이므로 최초에는 각 필드가 0이다.
- **103행**　`drive_owner_state_t owner;`\
  브라우저와 ROS 2가 공유할 3-1 제어권 상태다. 현재 연결, 세션 식별자, 단계를 포함한다.
- **104행**　`drive_begin_t begin;`\
  시작할 때 확정한 설정을 보관한다. 이후 SET을 생성하거나 회신을 대조할 때 같은 시작 정보를 사용한다.
- **105행**　`drive_feedback_history_t history;`\
  직접 회신을 기다리는 요청과 가장 최근에 채택한 회신을 보관한다.
- **106행**　`} s_dv1;`\
  앞의 세 필드를 묶은 실제 변수 이름이 `s_dv1`이다. 연결마다 이 변수를 따로 만들면 두 주체가 동시에 예약할 수 있다.
- **108행**　`static inline int drive_prepare_begin_locked(char *out, size_t size, drive_begin_t begin,`\
  출력 버퍼와 크기, 시작 설정을 받는다. `begin`은 값으로 받으므로 아래에서 세션과 offer를 바꿔도 호출자가 넘긴 원본은 유지된다.
- **109행**　`drive_owner_t owner, uint32_t client, bool source_ready)`\
  `owner`는 브라우저 또는 ROS 2, `client`는 연결 번호다. `source_ready`는 입력 경로에서 검증한 결과다. 외부 메시지에 적힌 허가 표시를 그대로 넣지 않는다.
- **110행**　`{`\
  `_locked`는 호출자가 공용 잠금을 잡아야 한다는 관례다. 여기서 잠금을 새로 잡지는 않는다.
- **111행**　`if (!out || !size) return 0;`\
  쓸 공간이 없으면 아무것도 기록하지 않고 길이 0을 반환한다.
- **112행**　`out[0] = '\0';`\
  이전 전송 문자열의 첫 바이트를 NUL로 지운다. 실패 후에는 반환값 0을 보고 전송을 건너뛴다.
- **113행**　`drive_owner_state_t next = s_dv1.owner;`\
  현재 제어권 정보를 `next`에 복사한다. 아래 예약이 성공해도 128행 전까지는 전역 상태가 바뀌지 않는다.
- **114행**　`const bool ready = source_ready && !preview_owner.used && next.slot.boot_id == s_boot_id &&`\
  현재 출처가 유효하고 기존 시험이 자리를 차지하지 않았으며 번호 발급기의 기동 번호가 같은지 검사한다.
- **115행**　`dry44_ready_locked(wifi_control_now());`\
  앞 조건을 통과했을 때만 현재 시각으로 보드 대조, 전압, 정지, offer 유효시간을 검사한다.
- **116행**　`if (!drive_owner_reserve(&next, owner, client, pair41.stm, ready)) return 0;`\
  3-1 예약 함수를 복사본에 적용한다. 번호 발급이 실패하거나 다른 주체가 이미 자리를 차지했다면 즉시 끝낸다.
- **118행**　`begin.session = next.session;`\
  3-1에서 발급한 주체, 두 기동 번호, 세션 번호 네 항목을 BEGIN에 담는다.
- **119행**　`begin.offer = pair41.round;`\
  STM32와 지금 대조 중인 회차 번호를 넣는다. 세션 번호와 용도가 다르다.
- **120행**　`const int n = drive_format_begin(out, size, &begin);`\
  2단계 함수가 PI 설정과 전송 번호 범위를 확인하고 CRC와 LF까지 채운다. 성공하면 길이는 121이다.
- **121행**　`if (!n) return 0;`\
  유효하지 않은 설정으로 BEGIN이 만들어지지 않았다면 복사본 `next`를 버리고 돌아간다.
- **122행**　`const drive_rx_frame_t frame = drive_check_frame(out, (size_t)n);`\
  완성한 한 줄을 공통 규칙으로 다시 읽어 종류와 CRC를 얻는다. `(size_t)` 변환은 길이가 양수인 시점에 한다.
- **123행**　`if (frame.kind != DRIVE_RX_BEGIN) {`\
  완성된 프레임이 BEGIN으로 확인되지 않으면 실패 처리를 시작한다.
- **124행**　`out[0] = '\0';`\
  실패한 문자열을 재사용하지 않도록 첫 바이트를 다시 지운다.
- **125행**　`return 0;`\
  발급기·세션·응답 기록을 건드리지 않고 실패를 알린다.
- **126행**　`}`\
  프레임 종류가 잘못된 경우의 분기를 닫는다.
- **128행**　`s_dv1.owner = next;`\
  모든 준비 검사가 성공했으므로 `OPENING`과 새 번호를 공유 상태에 반영한다. 아직 UART 전송이나 STM32 수신이 확인된 시점은 아니다.
- **129행**　`s_dv1.begin = begin;`\
  이번 회차에 사용할 BEGIN 내용을 보관한다. 이후 다른 사용자의 화면 변경이 이 사본에 섞이지 않는다.
- **130행**　`s_dv1.history = (drive_feedback_history_t){.pending = {begin.base, frame.crc}};`\
  첫 요청의 전송 번호와 CRC를 `pending`에 넣는다. 지정하지 않은 필드는 모두 0이 되어 앞 세션의 회신 번호나 시각을 남기지 않는다.
- **131행**　`return n;`\
  UART 태스크가 사용할 바이트 수를 돌려준다. 이 함수 자체는 전송하지 않는다.
- **132행**　`}`\
  BEGIN 준비 함수를 닫는다. 실제 송신에 실패한 뒤 처리할 일은 호출부에 남는다.
- **133행**　`#endif`\
  새 상태와 함수를 정의하는 TRK183 조건부 구간이 끝난다.
- **135행**　`static bool preview_queue_locked(wifi_ws_session_t *s, uint32_t boot, uint32_t session,`\
  여기부터 기존 브라우저 시험의 시작 요청을 처리하는 함수다. 접속 객체와 기동·세션 번호를 받는다.
- **136행**　`uint32_t request, dp_plan_t plan, bool diagnostic)`\
  요청 번호, 선택한 시험 계획, 진단 여부를 받는다. 기존 함수의 인자 순서를 유지한다.
- **137행**　`{`\
  기존 시작 처리에 앞서 새 경로가 사용 중인지 확인할 위치다.
- **138행**　`#if TMR_TRACK183_ENABLED`\
  TRK183을 켰을 때만 `s_dv1`을 읽는다. 다른 구성에는 이 변수가 없다.
- **139행**　`if (s_dv1.owner.phase != DRIVE_IDLE) return false;`\
  예약 중, 목표 허용 중, 종료 확인 대기 중이면 기존 시험의 새 시작을 거부한다. 별도의 DISARM 함수는 이 조건을 거치지 않는다.
- **140행**　`#endif`\
  이후의 기존 요청 검사는 TRK183 구성과 관계없이 실행한다.
- **141행**　`if (preview_owner.used ||`\
  기존 시험이 이미 사용 중이면 같은 쪽의 중복 시작도 거부한다.
- **142행**　`!preview_session_locked(s, boot, session, request)) return false;`\
  기존 접속과 기동 번호, 세션, 요청 순번 대조를 유지한다. 143행부터 이어지므로 여기서 함수를 닫지 않는다.

## [B · app_main() 초기화](../../esp32_wifi_link/main/wifi_link_main.c#L3255-L3260)

- **3255행**　`s_boot_id = esp_random();`\
  기존 앱에서 ESP32가 기동할 때 쓰는 번호를 만든다. 번호가 0이면 3-1 예약 검사에서 거부된다.
- **3256행**　`wifi_control_executor_init(&s_control, s_boot_id);`\
  기존 제어 실행기를 같은 기동 번호로 초기화한다. 그 안의 상태를 DV1용으로 재사용하지 않는다.
- **3257행**　`wifi_control_ticket_pool_init(&s_ticket_pool, s_boot_id);`\
  기존 연결에 발급하는 티켓 번호 관리도 그대로 초기화한다.
- **3258행**　`#if TMR_TRACK183_ENABLED`\
  TRK183이 활성화된 경우에만 새 번호 발급기도 초기화한다.
- **3259행**　`wifi_control_owner_init(&s_dv1.owner.slot, s_boot_id);`\
  `s_dv1.owner.slot`에 ESP32 기동 번호와 다음 제어 번호 1을 저장한다. 이후 세션을 넘길 때마다 이 줄을 다시 실행하면 번호가 중복된다.
- **3260행**　`#endif`\
  조건부 초기화를 끝낸다. 기존 `app_main()`의 나머지 초기화가 이어진다.
