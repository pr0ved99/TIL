# SENSOR-LINK-54 · PC에서 검사하기

[실물 판정과 수신 원본](../../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [검증 55](../../../docs/verification/55_Lifted_Duty_2026-12-16_ko.md)

[후진 탐색](../../../docs/verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 기록](../../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md)　신규 32건과 기존 137건을 구분한다. D는 정지 재생에 필요한 53회차 원본이다.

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
