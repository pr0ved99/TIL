# DV1 · 주행 중 PI와 회신 대기 분리 후 USB 기동 확인

2026-12-31 02시 16분~18분 KST · STM32 `cf2df20f` · [변경 내용과 빌드 지문](../../../../../03_Firmware/tests/common_drive/drive_mailbox.md) · [원본](capture.zip)

**사용자가 STM32 Run을 보고했다. USB 허브로 두 보드를 함께 다시 켠 뒤 두 기동 번호가 일치 상태로 대조됐고 사용자가 준비 잠금과 실제 정지를 확인했다.** ESP32 설치판은 유지했다. 주행 요청은 없었다.

| 구분 | STM32 Run 직후 기록 | USB 동시 재기동 후 기록 |
| --- | --- | --- |
| PC 상태 수신 시각 | 02:16:58.546~02:18:00.755 | 02:18:16.516~02:18:47.756 |
| ESP32 기동 번호 | 3779865176 | 3233186660 |
| ESP32가 기억한 STM32 기동 번호 | 2588294236 (이전 세션) | 1409377834 |
| 상태 조회 | 415건 모두 RESTART | 209건 모두 MATCH |
| J7 / J8 최대 | 21.475 / 15.416 mV | 22.180 / 15.473 mV |
| USB 결합 표본 | 624건 | 340건 |
| 무선 TEL | 676건 | 341건 |

두 구간에서 모든 상태 조회가 TRK183, ESTOP_ACTIVE, BOTH_LOW였고 매번 TEL 누계가 증가했다. 상태 조회와 무선 TEL 모두 좌우 PWM·CPS와 drop이 0이었다. 같은 기동을 두 경로로 읽은 결과다. Run 직후의 RESTART는 이전 기동 정보를 유지하는 [ESP32 처리](../../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L2592)와 일치한다.

동시 재기동 시 USB에서 엔코더 자체 검사 2종이 통과했다. K1 첫 블록은 PENDING, 이후 339건은 BOTH_LOW였다. IMU는 WAIT 3건 뒤 OK 337건이었다. 무선 TEL은 WAIT 4건, STARTUP 2건, CHECK 2건을 거쳐 STM32 1,158 ms부터 MATCH 333건이 이어졌다. 첫 TEL의 err=1이 끝까지 유지됐다. 발생 원인은 이 기록으로 판단하지 않았다.

## 원본과 한계

`post_run/`과 `cold/`에 각 구간의 USB 원문·수신 시각, 상태 조회, 무선 이력과 접속 로그를 보존했다. Run 뒤 USB 첫 줄에는 잘린 접두부가 있다. 허브 분리 때 조회 만료 1건, 재연결 후 첫 상태 수신 전 조회 만료 4건이 있었다. 이전 ESP32에서 최초 조회 이전 이력 153,773건은 범위 밖이다. 두 구간 모두 수집된 무선 이력에서 추가 누락·판독 오류·주행 시험은 0건이었다. USB 재생 오류도 0건이다.

압축을 새 폴더에 풀고 그 경로를 `data`로 지정해 프로젝트 루트에서 재생한다.

~~~sh
for name in post_run cold
do
    python3 -B 04_PC_Serial_Control/tools/monitor_c46.py "$data/$name"
    python3 -B 04_PC_Serial_Control/tools/monitor_wifi183.py "$data/$name-wifi" --replay "$data/$name/wire.jsonl"
done
~~~

로컬 ELF 지문은 빌드 때와 일치한다. 보드 플래시 전체를 읽어 비교하지 않았다. 준비 잠금은 사용자 관찰이다. PC 기록 종료 시 두 USB가 연결돼 있었다. 주행 중 PWM 갱신과 UART 송신이 겹칠 때의 동작, 시간 종료·정지 회신·제어권 반납은 실물 확인이 남아 있다.
