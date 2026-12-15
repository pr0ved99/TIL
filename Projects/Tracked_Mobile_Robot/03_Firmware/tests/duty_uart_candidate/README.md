# SENSOR-LINK-42 · 듀티 시험용 UART 메시지 해석

[PC 검사 170건과 한계](../../../assets/logs/sensor_design/2026-12-15_sensor_link_42/README.md) · [기존 시험 판정 함수](../duty_trial_candidate/README.md)

**현재 단계**　[사용자 저장본](../../../assets/logs/sensor_design/2026-12-15_sensor_link_42/saved.txt)으로 PC 검사 170건을 통과했다. 아래 두 곳은 이미 적용됐다. [사용자 Debug 빌드](../../../assets/logs/sensor_design/2026-12-15_sensor_link_42/build.txt) 오류·경고 0건. 미호출 해석 함수는 최종 ELF에서 제외됐다. 메시지를 읽는 부분만 분리했으며, 출력이나 시험 시작 권한을 부여하는 코드는 포함하지 않는다.

## CubeIDE 적용 완료 범위

| 순서 | 위치 | 넣을 내용 |
| --- | --- | --- |
| 1 | `stm32_uart_mvp/Core/Inc/duty_uart.h` 새 파일 | [duty_uart.h 전체](duty_uart.h)로 새 파일의 기본 틀을 교체 |
| 2 | [Core/Src/uart_frame_parser.c 기존 317행](../../stm32_uart_mvp/Core/Src/uart_frame_parser.c#L317) | `uart_frame_type_name()`의 마지막 닫는 중괄호 **다음 빈 줄**부터 [parse_duty.inc 전체](parse_duty.inc)를 붙여 넣기 |

맨 아래에 `#include "duty_uart.h"`부터 마지막 중괄호까지 한 번만 추가한다. `parse_duty.inc`를 별도 소스 파일로 만들지 않는다. 기존 파일 안의 길이 검사와 정수 변환 함수를 사용하기 때문에 같은 C 파일에 둔다. `pc_session.inc`, `parser_test.c`, `host.c`, `check.py`는 PC 전용이다. 기존 `uart_frame_parser.h`, `uart_mvp_protocol.c`, `motor_output.c`와 ESP32는 그대로 둔다.

## 한 회차 예시

아래는 검사에 쓴 문자열이다. 로봇에 보낼 명령 목록으로 사용하지 않는다.

```text
DUTY_START,seq=12,arm=10,mode=UP,dir=F,lo=70,hi=90,step=10
DUTY_KEEP,seq=13,arm=10
```

- `arm`은 이번 수동 ARM의 번호, `seq`는 각 명령의 순번이다. 시험 시작 때만 방향 F/R과 증가 UP·감소 DOWN·정지 후 증가 RESTART, 범위와 간격을 받는다. 예시의 70~90‰는 7~9%이고 10‰는 1%p다.
- 해석기는 줄바꿈을 제거한 한 줄을 읽는다. 필드 순서, 부호, 앞자리 0, 정수 넘침, 범위, 나머지 문자를 검사한다. 실패하면 결과를 비운다. `KEEP`에 설정이 섞여도 거절한다.
- 기존 `DISARM`으로 중단한다. 회차와 순번, 유효 시간, 실제 허가와 보드 상한은 연결부가 따로 판단한다. 이번에 입력하는 해석기만으로는 동작하지 않는다.

**재검사**　이 폴더에서 `python3 -B check.py --saved`로 저장본을 확인한다. 구문 검사, 회차 61건과 분할 수신 109건을 통과하고 모의 타이머 비교값이 모두 0이어야 한다. 연결부는 이 검사에서도 PC에만 임시로 넣는다. 플래시와 실물 조작은 이번 단계에 포함되지 않는다.
