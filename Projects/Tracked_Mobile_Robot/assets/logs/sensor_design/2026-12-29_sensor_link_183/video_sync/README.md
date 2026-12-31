# TRK183 · STM32 출력 시각과 고정 영상 맞추기

2026-12-29 · [판독기](../../../../../04_PC_Serial_Control/tools/trk183_video.py) · [두 회차 원본 대조](../pivot_video/README.md) · [프레임별 시각 추정](frames.csv) · [결과 JSON](summary.json)

**기존 두 영상에서 각각 191~192번, 158~159번 사이에 두 모터의 방향 표시등이 어두워졌다.** STM32 구동 시간과 점등 시점으로 먼저 예측한 구간이 두 건 모두 이 구간과 겹쳤다. 두 시험의 종료 장면을 찾기에 충분했다. 표시등과 MCU 사이의 절대 시차는 미측정이다.

![점등으로 계산한 종료 구간과 실제 소등 구간, 우회전 각도](sync.png)

| 항목 | IMG_0457 | IMG_0458 |
|---|---:|---:|
| STM32 종료 사유 | `apply_late` | `time` |
| STM32 시작 → 종료 (ms) | 113292 → 113662 | 97836 → 99836 |
| STM32 기록상 구동 시간 | 370 ms | 2000 ms |
| 점등 경계 (프레임) | 179~180 | 98~99 |
| 점등과 구동 시간으로 예측한 종료 구간 | 190.1~191.1 | 158~159 |
| 영상에서 측정한 소등 경계 | 191~192 | 158~159 |
| 점등 프레임 수와 환산 시간 | 12장 · 400 ms | 60장 · 2000 ms |
| 영상 환산 시간 − STM32 시간 | +30 ms | 0 ms |
| 종료 부근 최대 우회전 각도 | 192번 · 6.15° | 159번 · 39.24° |
| 기존 분석의 최종 우회전 각도 | 5.74° | 38.98° |

두 건 모두 첫 소등 장면에서 각도가 최대였다. [17장씩 다시 읽은 차체 각도](angles.csv)는 기존 [고정 배경 보정](../pivot_video/video.py)과 같은 방식으로 계산했다. 표와 그림은 우회전을 양수로 바꿨다. 원본은 0번부터 센다. 촬영 구간이 30 fps라 한 장이 약 33.3 ms다. 30 ms 차이를 실제 정지 지연으로 해석할 수 없고, 차이가 0이어도 지연이 없다는 뜻은 아니다.

## 두 시계를 연결한 방법

1. **실물 표식 선택**　현재 상부 구도에서는 쉴드 아래 NUCLEO 사용자 LED를 구별하기 어렵다. [Cytron MDD10A V2.0 설명서 §5, 인쇄 및 PDF 7~8쪽](https://cdn.robotshop.com/media/c/cyt/rb-cyt-153/pdf/rb-cyt-153_-_mdd10a_users_manual_v2.0_-_2017-06.pdf#page=7)의 1·2·9·10번은 모터 출력 방향 표시등, 3번은 전원 표시등이다. 6번의 PWM·DIR 표를 참고했다. 구동 중 켜진 빨간 두 개를 A·B로, 초록 하나를 전원 유지 확인용으로 추적했다. 듀티와 색 신호가 비례한다고 가정하지 않았다.
2. **동일 시험 확인**　[선택 목록](clips.json)에서 원본 SHA-256과 ESP32 기동 번호·STM32 기동 번호·명령 번호를 명시한다. 영상과 기록의 짝은 기존에 확인한 두 회차를 따른다. 영상 자체에 시험 번호가 없어 같은 길이의 다른 영상과 자동으로 구분할 수 없다. [USB와 Wi-Fi 원본](../pivot_video/capture.zip)의 TRK183·R183 결과가 일치했다. 제어기 시각은 [첫 출력 직전](https://github.com/pr0ved99/TIL/blob/9ecaacaa302adf9943935b6940baa241352cb847/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L460-L472)과 [출력 차단 함수 복귀 직후](https://github.com/pr0ved99/TIL/blob/9ecaacaa302adf9943935b6940baa241352cb847/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L35-L49)의 기록을 쓴다. 브라우저 종료 문구와 PC 수신 시각은 쓰지 않는다.
3. **광학 경계 검출**　[원본 시각 간격](timing.json)은 두 영상 모두 600 Hz 기준 20틱이다. [214개 프레임](signals.csv)에서 표시등 주변을 제외한 기판 특징점을 추적했다. 각 빨간 영역은 R − max(G, B), 초록은 G − B의 상위 64픽셀 평균이다. 빨간 신호의 처음 8장 중앙값을 0%, 가장 강한 6장 중앙값을 100%로 잡았다. 두 건 모두 25·50·75% 경계와 두 표시등의 프레임이 일치했다.
4. **독립 대조**　마지막 어두운 프레임을 a, 첫 밝은 프레임을 b, 영상 간격을 T ms라고 하면 i번 프레임의 조건부 시각은 `on + (i − b) × T`부터 `on + (i − a) × T`다. 이 계산에는 소등 장면을 사용하지 않는다. [시각표](frames.csv)는 이 두 값과 각각에서 STM32의 off를 뺀 값을 담았다. 별도로 소등을 검출해 시간 차이가 한 프레임을 넘으면 거부한다. 결과의 `review_frames`는 두 구간을 모두 덮는 정수 프레임 범위다.
5. **한계**　계산은 점등과 시작이 같은 순간이라는 가정에 따른다. 일정한 시차는 두 경계의 차를 구할 때 사라진다. PWM 반영, LED, 카메라 노출 및 영상 행별 읽기 지연을 포함한 오차 한계는 구하지 못했다. `optical_latency_ms`와 `stop_distance_mm`를 비워 둔다. 제동 거리, S0 성능, Nav2 안전 여유는 이번 판독 범위 밖이다.

## 다음 직진에 사용하기

다음에 예정된 저속 직진을 촬영할 때 두 방향 표시등, 전원 표시등, 차체 기준점과 고정 배경이 한 화면에서 계속 보이는 원본을 쓴다. 직진에서는 켜지는 방향 표시등 위치가 우회전과 다를 수 있다. 가능하면 초당 60장 이상의 실제 시간 원본을 보존한다. 슬로모션으로 시간을 늘린 내보내기는 제외한다. 동일 회차 JSON의 `stmResult`는 그때 무선 기록과 대조한다.

PC에서 새 폴더에 [형식 예시](clips.json)를 따라 첫 장과 마지막 장, 첫 장의 표시등 좌표·반경(원본 픽셀), 영상 해시와 시험 파일명을 지정한다. 한 번의 연속 구동과 양쪽에 어두운 구간을 각각 8장 이상 포함한다. PC 판독기가 두 채널의 한 구간, 전원 유지, 고정 프레임 간격과 시험 식별을 확인한다. 그 뒤 [기존 직진 분석](../../2026-12-29_straight_stop/README.md)의 전진축에서 종료 후보별 최대 전진량과 최종 위치를 분리한다. 실제 시차를 독립적으로 확인하기 전에는 프레임별 추정값으로만 남긴다.

## PC 검사와 재생

프로젝트 루트에서 Python 3, NumPy, OpenCV, Matplotlib, Noto Sans CJK를 썼다. 장치 연결은 필요 없다. 새 영상에는 아래의 d와 src를 해당 자료 경로로 바꾸고 `python3 -B "$reader/extract.py" --directory "$d" --source "$src"`로 표본부터 만든다. src에는 원본을 담은 raw 폴더와 raw.sha256, 시험 파일이 있어야 한다. 각도와 그래프 프로그램은 이번 우회전 두 건 전용이다.

```bash
reader=assets/logs/sensor_design/2026-12-29_sensor_link_183/video_sync
d="$reader"
src="$reader/../pivot_video"
python3 -B 04_PC_Serial_Control/tools/trk183_video.py "$d" "$src" --frames "$d/frames.csv" > "$d/summary.json"
python3 -B "$reader/plot.py"
python3 -B -m pytest -q -p no:cacheprovider 04_PC_Serial_Control/tests/{test_trk183_video,test_monitor_wifi183,test_monitor_c46}.py
```

[새 검사 19건](../../../../../04_PC_Serial_Control/tests/test_trk183_video.py)을 포함해 138건 통과. 시계·기동 번호·결과 불일치, 프레임 누락, 추적 실패, 신호 소실·중복, 양쪽 경계 차이를 거부했다. 120 fps는 계산 검사만 했다. 원본부터 [표시등](extract.py)과 [각도](angles.py)를 두 번 읽어 표본·결과·그래프의 재생성 일치를 확인했다. 영상은 기존 로컬 보관본을 사용했다. 이번 작업에는 펌웨어 수정, 보드 설치, 추가 구동이 없었다.
