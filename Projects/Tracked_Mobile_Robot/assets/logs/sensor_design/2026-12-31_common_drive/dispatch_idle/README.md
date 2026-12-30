# DV1 · ESP32 명령 전달 수정판 설치 확인

**2026-12-31 KST · ESP32 소스 `32eed90d` · 준비 잠금 확인 · 주행 검증 전**

사용자가 ESP32 Build·Flash 성공과 준비 잠금·정지를 보고했다. STM32는 기존 설치 상태를 유지했다. PC에서는 읽기 전용으로 `/`와 `/api/status`만 조회했다. 시험 명령과 ROS 2 주행 입력은 보내지 않았다.

[기존 코드·변경 이유·교체 코드](../../../../../03_Firmware/tests/common_drive/dispatch_wake.md) · [원본](capture.zip) · [파일별 SHA-256](artifacts.json) · [이전 미기동 기록](../../2026-12-30_common_drive/browser_pi_02/README.md)

| 항목 | 설치 전 | 설치 후 |
|---|---:|---:|
| PC 상태 수신 시각 | 00시 34분 13.342초 ~ 31.912초 | 00시 34분 42.759초 ~ 35분 16.783초 |
| ESP32 기동 번호 | 1057720314 | 1432093380 |
| STM32 기동 번호 | 3566155662 | 3566155662 |
| ESP32가 제공한 화면 크기 | 46,863바이트 | 47,322바이트 |
| 상태 응답 수 | 23 | 180 |
| STM32 TEL 누계 범위 | 30,891~31,079 | 54~395 |
| 전단 J7 | 13,885~19,652 µV | 13,592~20,124 µV |
| 후단 J8 | 10,590~14,651 µV | 10,415~14,886 µV |

모든 응답에서 `TRK183 · MATCH · ESTOP_ACTIVE · BOTH_LOW`이며 K1 표본은 유효하고 STM32 연결은 최신이었다. 좌우 PWM과 CPS, `err`와 `drop`은 모두 0이었다. 좌우 엔코더 누적치는 +7과 −2로 유지됐다. 설치 사이 HTTP 조회 시간 초과 4건은 `idle.log`에 남겼다. 상태 조회는 간헐적인 표본이므로 수신이 비어 있던 순간의 상태까지 확정할 수 없다.

빌드 설정에서 `TMR_TRACK183_ENABLED=1`과 `TMR_AIR48_ENABLED=0`을 확인했다. 로컬 ELF에 `drive_uart_read`와 `drive_wake_uart`가 있고 PC 검사 화면 전체가 ELF와 BIN에 각각 한 번씩 들어 있었다. 설치 뒤 HTTP 본문은 이 47,322바이트와 일치했다. 플래시 전체를 다시 읽어 비교하지는 않았다.

## 재확인

압축 파일의 `before.bin`과 `after.bin`은 HTTP 화면 본문이다. `status.jsonl`에는 PC 수신 시각과 상태 응답을 저장했다. 이 폴더에서 다음 명령을 실행하면 원본 무결성과 대기 상태를 대조할 수 있다.

~~~sh
python3 - <<'PY'
import hashlib, json, zipfile
from pathlib import Path

meta = json.loads(Path('artifacts.json').read_text())
with zipfile.ZipFile('capture.zip') as z:
    for name in z.namelist():
        raw = z.read(name)
        assert len(raw) == meta[name]['bytes']
        assert hashlib.sha256(raw).hexdigest() == meta[name]['sha256']
    rows = [json.loads(line)['data'] for line in z.open('status.jsonl')]
assert [r['boot_id'] for r in rows] == [1057720314]*23 + [1432093380]*180
assert len({r['tel_count'] for r in rows[23:]}) == 180
for r in rows:
    p = r['pair41']
    assert (p['mode'], p['state'], p['stm']) == ('TRK183', 'MATCH', 3566155662)
    assert r['stm_connected'] and not r['stm_stale'] and r['reason'] == 'ESTOP_ACTIVE'
    assert r['k1']['valid'] and r['k1']['state'] == 'BOTH_LOW'
    assert all(r[k] == 0 for k in ('left_pwm', 'right_pwm', 'left_cps', 'right_cps', 'err', 'drop'))
print('PASS', len(rows))
PY
~~~

다음 확인 대상은 같은 조건의 카펫 우회전 PI에서 목표 적용이 시작되는지, 2초 뒤 정지와 제어권 반납이 기록되는지다. 이번 자료로는 명령 갱신 지연의 개선 폭과 실제 주행 결과를 알 수 없다.
