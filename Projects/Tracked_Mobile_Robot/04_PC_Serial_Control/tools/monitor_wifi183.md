# TRK183 무선 모니터와 기록기

**12/30 · [DV1 목표 갱신과 종료 회신](../../03_Firmware/tests/common_drive/target_expiry.md)**　수정본부터 ESP32는 현재 제어 연결에서 받은 속도 목표를 `WSSET`으로 남긴다. 시작 요청이 연결된 시험만 기록한다. 브라우저 저장 파일과 PC가 작성한 `trial-*.json`을 다음 순서로 대조한다.

1. 브라우저 `events[]`에서 `kind=request`, `data.op=DV1_SET`인 요청의 `data.q`를 본다. PC의 같은 시험에서 `events[]` 중 `dv1=WS_SET`인 행의 `ws_session`과 `q`를 맞춘다. `dv1_ws_set`은 가장 최근 한 건이다.
2. `ws_rx_ms`는 ESP32가 완성된 웹 메시지 처리를 시작한 시각이다. `decision_ms`는 그때부터 판정 기록까지 걸린 시간이다. 브라우저와 시계가 다르므로 이 값으로 무선 지연을 계산할 수 없다.
3. `decision=accepted`이면 ESP32가 목표를 대기열에 넣었다. 같은 `control`과 `target_seq`의 `SET`으로 UART 송신을 찾고 `FEEDBACK`의 `accepted_seq`와 `applied_seq`로 STM32의 접수와 적용을 따로 본다. 순번은 누계 건수와 다를 수 있다.
4. 거절한 요청은 `target_seq=0`이며 `decision`에 첫 원인이 남는다. 예를 들어 `sequence`는 순번, `ticket`은 요청표, `source_timeout`은 입력 기한 문제다. `format`일 때는 `q=0`이다. 원문과 요청표 값은 이 기록에 넣지 않는다.

이전 펌웨어에는 웹 수신 이력이 없다. 누락 여부는 `wifi_before_start`, `wifi_gap`, `invalid_total`과 함께 확인한다. `WS_SET`이 없다는 사실만으로 패킷 유실을 판정할 수 없다.

**12/29 · [궤도별 PI 설정](../../03_Firmware/tests/track_183/pi_panel.md)**　`W`의 목표도 10 CPS 단위다. `axis_kp`·`axis_ki`는 화면 값의 1,000배다. `ff_pm`은 축별 기본 출력, `i_bounds_pm`은 공통 감소폭과 증가폭으로 0.1%p 단위다. 자동은 `null`, 고정 0은 숫자 0으로 구분한다.

**12/29 · [목표 형식](../../03_Firmware/tests/track_183/speed_target_8000.md)**　`V`의 세 자리 속도 목표를 10배해 CPS로 복원한다. 기존 `T`의 속도는 실제 CPS, PWM은 ‰ 단위다. [카펫 16회](../../assets/logs/sensor_design/2026-12-29_sensor_link_183/rotation_series/README.md)에서 화면의 `new_offer`만으로 차단 사유를 알 수 없었다. 시험별 JSON의 `stm_result.gd_reason`이 없으면 미확정으로 남긴다.

[실행 파일](monitor_wifi183.py) · [판독기](wifi183.py) · [USB와 공유하는 화면](monitor_c46.html) · [모의 검사](../tests/test_monitor_wifi183.py)

ESP32의 `GET /api/track183`만 조회한다. 노트북은 로봇과 같은 네트워크에 있어야 한다. ST-LINK 포트와 브라우저 조작 탭은 기록을 시작하는 데 필요하지 않다. 두 보드에 무선 기록용 TRK183이 설치돼 있어야 모든 자료가 채워진다. 기존 USB 기록은 계속 사용할 수 있다. 이 프로그램은 보드 전원 구성을 바꾸지 않는다.

## USB와 Wi-Fi를 함께 기록할 때

TRK183의 [복합 구성](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2973-L2979)은 포트 80에 클라이언트 두 개를 허용한다. [ESP32 설정](../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L935-L940)상 한도를 넘으면 [ESP-IDF가 최근 사용 시각이 가장 오래된 연결을 정리할 수 있다](https://docs.espressif.com/projects/esp-idf/en/v6.0.2/esp32s3/api-reference/protocols/esp_http_server.html). 시험 화면이나 ROS 2 중 현재 사용하는 연결 하나와 PC 기록기 하나를 쓴다. PC에서 표시 포트만 8747로 바꿔도 ESP32 쪽 연결 수는 같다.

프로젝트의 `04_PC_Serial_Control`에서 다음 명령 하나로 기록한다. 별도 `monitor_wifi183.py` 실시간 프로세스는 열지 않는다.

```sh
python3 tools/monitor_c46.py logs/trk183-combined-01 --live --track183
```

ST-LINK 수신을 시작하면 `/api/status` 응답을 읽고 같은 HTTP 연결로 `/api/track183`을 조회한다. 상태와 USB를 대조해 [PC 화면](http://127.0.0.1:8746/)에 표시한다. 무선 이력은 같은 폴더의 `wire.jsonl`과 시험별 JSON에 따로 저장한다. 대기 중 쌓인 과거 이력으로 실시간 상태를 채우지 않는다. 연결 오류나 잘린 응답은 버리고 다음 조회 때 다시 연결한다. 무선 이력 CSV가 필요하면 아래 재생 명령의 입력 파일을 이 폴더의 `wire.jsonl`로 지정한다.

## Wi-Fi만 기록할 때

프로젝트의 `04_PC_Serial_Control`에서 아래 명령으로 시작한다. 매번 새 결과 폴더를 지정한다.

```sh
python3 tools/monitor_wifi183.py logs/trk183-wifi-01 --host 192.168.0.17
```

[PC 모니터](http://127.0.0.1:8746/)를 열면 최근 320개 표본을 볼 수 있다. `--duration 60`은 60초 뒤에 저장하고 끝낸다. 기본은 Ctrl+C까지 기록한다. 기록기 종료와 로봇 정지는 별개다.

- `wire.jsonl`에 매 요청의 경로, PC 수신 시각, 왕복 시간과 원문 또는 접속 오류를 즉시 기록한다. 오류 후 같은 위치부터 다시 조회한다.
- `trial-<ESP 기동>-<STM 기동>-<base>.json`을 시험 진행 단계마다 교체한다. `events`는 시간순으로 설정·정지 증거·종료 보고를 담는다. `esp_result.requested`는 요청 설정이고 `stm_result`는 STM32가 보고한 실제 최종 출력과 이유다. 보고가 오지 않은 키는 생략된다. 원본 시계열은 같은 기동과 시험 번호로 대조한다.
- 정상 종료 또는 Ctrl+C 때 `monitor.csv`, `monitor.html`과 자이로가 있으면 `monitor_gyro.csv`를 만든다. HTML은 오프라인에서 재생할 수 있다. 중간에 프로세스가 종료됐다면 다음 명령으로 원문을 새 폴더에 복원한다. 마지막 줄이 쓰이다 끊겼으면 그 줄은 건너뛴다.

```sh
python3 tools/monitor_wifi183.py logs/trk183-replay-01 --replay logs/trk183-wifi-01/wire.jsonl
```

## 읽는 기준

- 실시간 화면은 새 STM32 TEL을 기준으로 갱신한다. ESP32 내부에서 대기한 시간과 PC 요청 시작 이후 경과를 포함해 500 ms 이상이면 값을 숨긴다. 과거 기록을 따라잡거나 빈 응답을 받아도 같은 표본의 나이를 초기화하지 않는다. HTTP 오류가 발생하면 실시간 표시를 중단한다.
- 상태와 PWM, CPS, 누계는 TEL 기준이다. `0`과 빈 칸을 구분한다. 전압은 300 ms 이내 K1, 전류 센서 출력은 그 K1과 순번·시각이 일치하는 ADC만 붙인다. 온도는 1초 평균이다. 자이로는 TEL 이전의 최근 300 ms 이내 표본을 표시한다. 원문과 CSV 행 수는 다를 수 있다.
- 기본은 J3·J4의 전압을 V로 표시한다. `--idle-reference`는 모터 무전류 상태를 별도로 확인한 경우에만 쓰는 선택 사항이다. 같은 기동 안에서 MATCH, ESTOP_ACTIVE, BOTH_LOW 또는 J7_ONLY, 후단 60 mV 이하, 좌우 출력·속도 0, 채널 정상과 입력 범위를 만족하는 연속 100개 블록으로 기준을 한 번 정한다. 이후 같은 구간에서 기준 대비 전압 차이를 프로젝트의 0.044 V/A로 나눠 ΔA로 표시한다. 절대 전류와 과전류 보호에는 쓰지 않는다. 기동 변경, 무선 기록 누락, 손상 시 기준을 폐기한다.
- `wifi_missing`은 첫 조회 전에 보존 범위 밖으로 밀린 `wifi_before_start`와 기록 중 누락된 `wifi_gap`의 합이다. `diag_skipped`는 STM32에서 전송 전에 교체되거나 포맷에 실패한 진단 누계다. `diag_increase`는 이번에 같은 STM32 기동에서 처음 수신한 진단을 기준으로 늘어난 수다. 화면에서 기록 손실 경고는 `wifi_gap`과 `diag_increase`로 판단한다. `issues`는 잘못된 이벤트의 누계다. 이 수치들만으로 모든 UART 표본이 전달됐다고 판단할 수 없다.
- `proof_stage` 1은 정지 명령, 2는 회신, 3은 ESP32에서 두 정지 표본을 확인한 단계다. `esp_phase=12`는 정지 미확인이다. 회신을 못 받은 경우나 기록이 누락된 경우 임의의 성공값을 만들지 않는다. `gd_reason`은 STM32 출력 종료 이유, `esp_reason`은 ESP32 쪽 관측이다. 실제 정지·릴레이 차단·배터리 분리는 각각 별개다.
- `pc_time`은 페이지 수신 시각이라 한 페이지의 여러 행이 같을 수 있다. 동작 시간 비교에는 같은 기동 안에서 STM32의 `ms`, `gd_on`, `gd_off`, `gd_end`를 쓴다. `esp_rx_ms`는 ESP32 수신 시각이다. 다른 보드의 시각을 서로 빼지 않는다.
