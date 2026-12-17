# 저속 듀티 시험 · PC 검사

## 12/18 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../../../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [소스 위치와 원본](../../../assets/logs/sensor_design/2026-12-18_sensor_link_105/README.md) · [실측 그래프 PDF](../../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf)

104회차 전용 메뉴에서 STM32가 왼쪽 목표를 500 CPS로 두고 오른쪽 목표만 보정마다 15씩 320까지 낮춘다. ESP32는 목표와 순번을 대조한다. 105회차는 공중 전진 5초, 9% 출발, 10% 상한으로 47회 보고와 정지 확인을 마쳤다. 70회차 설명·비교 PDF와 PC 검사 결과는 당시 버전 기준이다.

## 12/17 당시 · SENSOR-LINK-70 · 두 궤도 속도 보정

[두 보드 변경점](../../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../../../docs/verification/57_Speed_Control_Build_2026-12-17_ko.md)

70회차는 STM32·ESP32 모두 소스 반영과 사용자 빌드를 마쳤다. 새 버전 플래시·구동은 미확인이다. 마지막으로 확인한 설치판은 STM32 54회차와 ESP32 62회차(화면 55)다.

현재 소스를 PC에서 재검사할 때는 [반영 후 검사](../speed_mode_candidate/check_applied.py)를 사용한다. 이전 후보 생성기는 당시 소스가 필요하다.

## SENSOR-LINK-66 · 당시 기록 · 같은 목표 속도와 좌우 P 제어 PC 실험

[평가 방법과 결과](../../../assets/logs/sensor_design/2026-12-16_sensor_link_66/README.md) · [그래프 PDF](../../../assets/logs/sensor_design/2026-12-16_sensor_link_66/speed_p_66_ko.pdf) · [계산](speed_p66.py) · [검사](check_p66.py) · [PDF 생성](brief_p66.py)

원본 6건과 65회차 속도 80쌍을 대조했다. PC 288건, 34,560개 시점, 864개 목표 변경을 검사하고 CSV 9개를 다시 생성해 대조했다. 펌웨어 변경·빌드·플래시·실물 구동은 없었다. 52·53·54회차 공중 기록을 사용했다. 일부 듀티를 제외한 예측에서 실측과 평균 약 20 CPS씩 차이가 났다. 모델의 범위 60~79‰와 비교 계수 0.075·0.10은 PC 실험용이다. 실물용 Kp는 미확정이다.

## SENSOR-LINK-65 · 당시 기록 · 좌우 궤도의 전진·후진 속도 비교

[분석 기록](../../../assets/logs/sensor_design/2026-12-16_sensor_link_65/README.md) · [그래프 PDF](../../../assets/logs/sensor_design/2026-12-16_sensor_link_65/speed_65_ko.pdf) · [계산](compare_speed65.py) · [재현 검사](check_speed65.py) · [PDF 생성](brief65.py)

PC에서 원본 24건을 재생했다. 기존 방식의 331쌍과 64회차의 카운트 변화 3건이 일치했고 CSV 7개를 다시 생성해 대조했다. 추가 구동·펌웨어 변경은 없었다. PDF를 만들 때만 로컬 Chrome을 사용한다.

## SENSOR-LINK-64 · 당시 기록 · 왼쪽 전진 한 단계 완료와 기록기 자동 종료

[실측 기록](../../../assets/logs/sensor_design/2026-12-16_sensor_link_64/README.md) · [정지 보고와 연결 대조](check_trace64_board.py) · [세 회차 비교](compare_step64.py)

두 스크립트 모두 저장한 자료만 사용한다. 첫 PASS 이후 1.012초를 더 기록하고 정상 종료한 시점, STM 원본 두 보고와 Chrome 연결 유지 여부를 대조했다. 실측 때는 탭 설정을 끝낸 뒤 대상 연결이 하나일 때 한 회차 기록기를 시작한다. 기록 중에는 로컬 파일에서 상태를 읽고 새로고침이나 추가 HTTP 조회는 피한다.

## SENSOR-LINK-63 · 당시 기록 · 공중에서 W 해제 후 정지 보고 두 건 확인

[실측 기록](../../../assets/logs/sensor_design/2026-12-16_sensor_link_63/README.md) · [실물 기록 대조](check_trace63_board.py) · [판독기](trace62.py) · [검사 결과](../../../assets/logs/sensor_design/2026-12-16_sensor_link_63/checks.txt)

`python3 -B check_trace63_board.py`는 저장한 63회차를 읽어 탭의 응답 순서와 보드 판정, 263·363 ms 정지 보고 두 건, 전원 정리 후 상태를 대조한다. [한 회차 기록기](observe_trial.py)의 자동 종료 시점까지만 재생해도 같은 증거를 얻는다. 기기 접속은 없다.

## SENSOR-LINK-62 · 당시 기록 · 공중 시험 정지 확인과 PC 판독

[교체 코드](SENSOR_LINK_62.md) · [PC 검사](review62.py) · [기록 판독기](trace62.py) · [재생 결과](../../../assets/logs/sensor_design/2026-12-16_sensor_link_62/README.md)

공중 시험에서 DISARM 승인과 양쪽 PWM 0이 300 ms 미만에 확인된 경우에만 송신 시작 후 총 500 ms 미만까지 기다린다. 100 ms 간격으로 양쪽 속도·출력 0과 좌우 누적 카운트 일치를 두 번의 보고로 확인한다. 기존 `t58`의 300 ms 규칙은 유지하고 새 기록은 `t62`로 구분한다.

`review62.py --browser --single`은 안내서의 코드로 PC 검사를 실행한다. 사용자가 저장한 뒤에는 `--check-saved`를 추가한다. 실물 적용 전이다.

## SENSOR-LINK-61 · 당시 기록 · 정지 확인 기한과 연속 보고 비교

[28건 PC 재생 결과](../../../assets/logs/sensor_design/2026-12-16_sensor_link_61/README.md) · [재생 검사](stop61.py) · [임시 C 모형](stop61.c.in)

`stop61.py`는 임시 PC 실행 파일에서 8가지 기한·확인 횟수 조합을 비교한다. `--browser`를 추가하면 기존판과 후보의 출력, 해제 명령 시각과 판독기 호환성도 검사한다. 실물은 기존 300 ms·1회 확인을 유지한다.

## SENSOR-LINK-60 · 왼쪽 전진 중 W 해제

[실측과 PC 재현](../../../assets/logs/sensor_design/2026-12-16_sensor_link_60/README.md) · [기록 대조](check_trace60_board.py) · [PC 재현](replay_trace60.py)

`check_trace60_board.py`는 사용자 탭의 7개 응답과 독립 기록기의 종료 보고를 비교한다. `replay_trace60.py`는 같은 검사 뒤 PC에서 속도 0 보고의 도착 시간을 261·299·300 ms로 바꿔 판정 경계를 확인한다. `--browser`는 별도 모의 키 해제 시험만 실행한다.

## SENSOR-LINK-59 · ESP32 출발·정지 시각 실측

[교체 코드 두 블록](SENSOR_LINK_59.md) · [검사 결과](../../../assets/logs/sensor_design/2026-12-16_sensor_link_59/README.md) · [검사 도구](review59.py)

`review59.py`는 임시 파일에만 코드를 적용한다. `--display`는 종료 응답 순서, `--regression`은 기존 기능, `--saved`는 사용자가 입력한 파일과 검증본의 일치를 확인한다. 기존 58회차 재현은 55회차 원본이 필요하다. 59회차 저장 후에는 `review59.py`가 55회차 원본을 복원해 비교한다.

[왼쪽 전진 1초 실측](../../../assets/logs/sensor_design/2026-12-16_sensor_link_59/left_forward/README.md)은 `python3 -B 03_Firmware/tests/duty_bench_candidate/check_trace59_board.py`로 보드 연결 없이 다시 검사한다.

## SENSOR-LINK-58 · ARM 승인 시각과 정지 확인 시각 분리

[모의 시험 원리 PDF](../../../assets/logs/sensor_design/2026-12-16_sensor_link_58/how_pc_test_ko.pdf) · [기록 형식과 검사 결과](../../../assets/logs/sensor_design/2026-12-16_sensor_link_58/README.md) · [모의 입력](../../../assets/logs/sensor_design/2026-12-16_sensor_link_58/example_simulated.jsonl)

프로젝트 최상위에서 `python3 -B 03_Firmware/tests/duty_bench_candidate/check_trace58.py`로 임시 호스트 모델의 기록 추가 전후를 비교한다. `trace58.py`에 저장한 JSONL 또는 JSONL.GZ 한 회차를 넘겨 판독한다. 기존 보드는 새 필드를 보내지 않으므로 시각 정보가 비어 있다. `brief58.py`는 검사 결과에서 설명 PDF를 만든다.

## SENSOR-LINK-57 · 저장한 보고로 출발·정지 판정 재생

[6건 분석과 한계](../../../assets/logs/sensor_design/2026-12-16_sensor_link_57/README.md) · [한 장 요약](../../../assets/logs/sensor_design/2026-12-16_sensor_link_57/timing_57_ko.pdf) · [검사 출력](../../../assets/logs/sensor_design/2026-12-16_sensor_link_57/checks.txt)

프로젝트 최상위에서 `python3 -B 03_Firmware/tests/duty_bench_candidate/timing57.py`를 실행한다. Git 이력의 53회차 소스와 저장 기록 12개를 사용한다. PC용 C 검사와 CSV 두 개를 생성한다. PDF를 갱신하려면 같은 폴더의 `brief57.py`를 실행한다. 보드와 연결하지 않는다.

## SENSOR-LINK-56 · PC 기록기 한 회차와 로컬 조회

[동작과 검증 범위](../../../assets/logs/sensor_design/2026-12-16_sensor_link_56/README.md) · [재생 결과](../../../assets/logs/sensor_design/2026-12-16_sensor_link_56/replay.txt)

프로젝트 최상위에서 `python3 -B 03_Firmware/tests/duty_bench_candidate/check_observe_trial.py`로 오프라인 재생을 실행한다.

향후 실제 시험의 기록 담당자는 관측용 WebSocket 하나만 사용한다. `record`는 Linux의 ss와 websockets 패키지를 사용한다. 해당 PC의 ESP-IDF 가상환경에서 확인했다. 첫 명령은 기록용이며 사용자가 직접 조종한다. 두 번째 명령은 다른 터미널에서 기록 중인 파일을 읽는다. 실제 수신이 필요할 때만 사용하고 파일명은 매번 새로 정한다.

```bash
C=03_Firmware/tests/duty_bench_candidate
"$HOME/.espressif/tools/python/v6.0.2/venv/bin/python" -B "$C/observe_trial.py" record 192.168.0.17 /tmp/tmr-sweep.jsonl 600
```

```bash
python3 -B 03_Firmware/tests/duty_bench_candidate/observe_trial.py status /tmp/tmr-sweep.jsonl
```

기록 중에는 추가 HTTP 조회를 열지 않는다. 새로고침이나 다음 화면으로 넘어가기 전에 기록기의 종료를 확인한다. 수집을 중간에 끝낼 때는 `touch /tmp/tmr-sweep.done`을 사용한다. PC 기록기 종료는 모터를 멈추거나 정지를 승인하지 않는다. 장시간 전원 변화 기록에는 기존 observe.py를 쓴다.

## SENSOR-LINK-55 · 중단 응답과 정지 상태 대조

[ESP32 교체 코드](SENSOR_LINK_55.md) · [검사 결과와 한계](../../../assets/logs/sensor_design/2026-12-16_sensor_link_55/README.md)

프로젝트 최상위에서 `python3 -B 03_Firmware/tests/duty_bench_candidate/replay55_left.py`로 [왼쪽 전진 실측과 응답 순서 비교](../../../assets/logs/sensor_design/2026-12-16_sensor_link_55/left_forward/README.md)를 재생한다. 실물 관측 상태와 조종 탭의 마지막 20줄을 대조한 뒤 두 화면을 각각 다섯 조건에서 확인한다. 아래 265건과 별도인 오프라인 검사다.

`review55.py`는 54회차 원본과 문서의 세 코드 블록을 대조해 임시 폴더에서만 조립한다. 사용자 입력이 끝난 뒤에는 같은 검사로 저장된 55회차 파일도 확인할 수 있다. 원본과 후보 파일의 지문이 모두 다르면 중단한다. `verify.py`는 54·55 두 화면 버전을 읽도록 버전 검사를 갱신했다. 54회차의 당시 검사 파일 지문은 이전 기록에 보존했다.

프로젝트 최상위에서 다음 명령으로 265건을 검사한다. 54회차 169건, 기존 응답 순서 재생 6건, 늦은 요청과 잘못된 요청 6건, 원본 두 건에 각 42가지 응답 조합을 사용한다. MCU 빌드·플래시·실물 접속을 하지 않는다.

```bash
C=03_Firmware/tests/duty_bench_candidate
python3 -B "$C/review55.py" --all
```

사용자가 입력한 뒤 `python3 -B "$C/review55.py" --saved`로 실제 파일이 검증한 후보와 일치하는지 확인한다. 54회차 원본에서는 이 대조가 실패해야 정상이다.

## SENSOR-LINK-54 · PC에서 검사하기

[53회차 실물 판정과 수신 원본](../../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [검증 55](../../../docs/verification/55_Lifted_Duty_2026-12-16_ko.md)

[후진 탐색](../../../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 기록](../../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md)　신규 32건과 기존 137건을 구분한다. D는 정지 재생에 필요한 53회차 원본이다.

## 54회차 오후 실측 재현

[실측 비교 PDF](../../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

프로젝트 최상위에서 실행한다. 모의 브라우저의 응답은 합성한 입력이다. 마지막 두 명령은 board 폴더에 분석용 CSV와 실측 PDF를 다시 쓴다. 수신 원본은 읽기만 한다.

```bash
C=03_Firmware/tests/duty_bench_candidate
python3 -B "$C/check_seek_board.py"
python3 -B "$C/check_abort_reply.py"
python3 -B "$C/report54.py"
python3 -B "$C/brief54_board.py"
```

## 빌드 전 PC 검사 169건

프로젝트 최상위에서 실행한다. Python 3, 호스트용 C 컴파일러와 로컬 Chrome 또는 Chromium을 사용한다. 보드 접속·MCU 빌드·플래시는 없다. 이 폴더의 관측용 도구는 아래 검사에서 실행하지 않는다.

```bash
C=03_Firmware/tests/duty_bench_candidate
D=assets/logs/sensor_design/2026-12-16_sensor_link_53
python3 -B "$C/check_seek.py"
python3 -B "$C/verify.py" --single --full
python3 -B "$C/check_ready.py"
python3 -B "$C/check_state_gap.py"
python3 -B "$C/check_finish.py"
python3 -B "$C/check_finish_pair.py"
python3 -B "$C/check_finish_board.py"
python3 -B "$C/check_target.py"
python3 -B "$C/check_stop_replay.py" "$D"
python3 -B "$C/check_next_screen.py"
```

| 항목 | 건수 | 확인 내용 |
|---|---:|---|
| check_seek | 32 | 계획 제한 3묶음과 연속·단계별 왕복, 오류 주입 29건 |
| verify | 65 | 모의 UART로 양쪽·개별, 전후진과 보호 동작 확인 |
| ready / state_gap | 11 + 5 | 시작 전 늦은 상태와 실행 중 수신 지연 구분 |
| finish / pair / board | 28 + 4 + 5 | 완료와 늦은 유지·해제 요청의 순서 확인 |
| target | 8 | 선택하지 않은 쪽의 움직임, 부호·응답 오류 확인 |
| stop_replay | 2 | 02·03 관측 상태를 모의 사용자 세션으로 재생 |
| next_screen | 9 | 실제 화면 코드에 모의 소켓을 넣고 준비·종료 문구와 자동 재개 금지 확인 |

[brief54.py](brief54.py)는 54회차 seek.txt를 확인하고 PC 예시 PDF 한 장을 다시 만든다.

[report53.py](report53.py)는 저장된 TEL에서 중복과 오래된 상태를 제외하고 단계별 CSV를 다시 만든다. [brief53.py](brief53.py)는 결과를 읽어 교과서 보충 PDF를 만든다. 52회차 전진 자료만 확인할 때는 `python3 -B "$C/check_forward.py" assets/logs/sensor_design/2026-12-16_sensor_link_52`를 쓴다. Python의 assert 검사를 끄는 최적화 옵션은 사용하지 않는다.
