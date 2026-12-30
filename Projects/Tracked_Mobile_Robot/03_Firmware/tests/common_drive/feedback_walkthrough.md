# DV1 회신 한 줄을 ⑤·⑥·⑧에서 따라가기

읽기용 해설이다. 입력할 코드는 [⑤ 수신](feedback_rx.md#새-헤더-전체), [⑥ 대조](feedback_match.md#새-헤더-전체), [⑧ 기록](feedback_history.md#새-헤더-전체)에 있다.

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
