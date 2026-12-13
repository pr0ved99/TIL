# SENSOR-LINK-20 · 상태 지연 재현과 Nav2 위치 추정

2026-12-14 · PC에서만 수행했다. 로봇은 전원을 분리했다. [그림 2쪽 PDF](TMR_WiFi_AMCL_ko.pdf) · [실물 지도와 계측](../2026-12-14_sensor_link_19/README.md) · [판정과 다음 단계](../../../../docs/verification/53_Room_Map_and_WiFi_2026-12-14_ko.md)

## 1. 250 ms를 늘리지 않고 한쪽 연결 지연을 견디는가

![상태 도착 간격과 PC 재현](wifi.png)

[ESP의 ws_broadcast](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L1414-L1434)는 같은 JSON을 조종 창과 기록기에 보낸다. 두 TCP 연결은 같은 무선망을 공유한다. [조종 창 관찰기](../../../../05_ROS2_Integration/bench/encoder_odom/status_view.py)는 전용 Chrome 창에서 수신된 STM_UART 상태만 같은 PC의 파일에 기록한다. 개인 브라우저에 연결하지 않는다. 기존 화면의 HELLO 외에 자동 입력은 없다. **창 자체는 조종이 가능**하다. 다른 조종 탭을 추가하지 않는다.

[병합기](../../../../05_ROS2_Integration/bench/encoder_odom/paired_status.py)는 직접 수신을 기준으로 시작해 같은 부팅·ESP 시각의 내용이 일치해야 보조 자료를 쓴다. 이후 먼저 관측된 상태를 한 번만 전달한다. 늦은 복사본으로 수신 시각을 다시 매기지 않는다. 최근 128건을 대조하며 재기동·충돌·역행·오래된 새 입력에는 중단한다. [위치 수신기](../../../../05_ROS2_Integration/bench/encoder_odom/wifi_motion.py)의 STM 표본 연속성, 시각 및 250 ms 판정은 그대로다. 완전 단절이나 세션 종료 뒤 자동 재개하지 않는다. 원본은 각자 별도 저장한다.

### 같은 구간을 세 번씩 검증

[주행 원문](../2026-12-14_sensor_link_19/run02/status.ndjson.gz)에서 최대 공백 전후 184건을 잘라 로컬 서버가 두 연결에 전송했다. 지연 경로에는 실제 PC 수신 간격을 주고 정상 경로는 ESP 작성 간격으로 모의했다. 실제 조종 창의 당시 도착 자료는 없다. [시험 코드](dual_replay.py)는 저장된 ESP HTML과 Chrome, ROS 2 Jazzy EKF, TF와 기록기를 실제로 구동했다. 표의 최대 간격은 PC가 각 연결의 콜백에서 관측한 값이다.

| 지연을 준 연결 | 병합 후 최대 간격 1 / 2 / 3회 (ms) | 위치 출력 | 3회차 대조 |
| --- | --- | --- | --- |
| 기록기 | [72.101](direct/result.json) / [72.059](direct/repeat.json) / 72.156 | 유지 | [184쌍, 누락 0](direct/audit.json) |
| 조종 창 | [71.823](browser/result.json) / [71.731](browser/repeat.json) / 72.863 | 유지 | [184쌍, 누락 0](browser/audit.json) |
| 양쪽 | [408.824](both/result.json) / [409.543](both/repeat.json) / 409.004 | 중단, 자동 재개 없음 | [184쌍, 누락 0](both/audit.json) |

각 회차 입력과 원본을 순서대로 비교하고 모든 /odom과 TF를 쌍별로 비교했다. [전체 기록 재생](full_replay.py)은 별도 계산이다. 18회차 run06 887행과 19회차 run02 3,898행에 정상 경로를 ESP 주기 + 고정 3 ms로 가정했다. [6개 결과](full_replay.json)에서 한쪽 지연 시 최대 77.767 / 88.139 ms였다. 양쪽이 같이 늦으면 각각 807 / 3,684행에서 위치 계산이 중단되고 상태는 모두 남았다. 03회차 등 이전 로그에는 이 시험을 소급 적용하지 않았다.

### HTTP 지연을 별도로 판별한다

[실물 두 회차의 계산](timing.py)으로 경고 시각에서 요청 경과 시간을 뺐다. [헤더 시간 초과 8건](timing.json)은 짝수 초 시작 뒤 약 408~417 ms에 요청한 것으로 추정된다. 그 요청을 앞뒤로 감싼 상태 간격은 7건에서 49.00~56.04 ms, 1건에서 408.83 ms였다. 표본이 작고 성공한 요청의 전체 시작 시각도 없다. 특정 주기나 기기를 원인으로 단정하거나 이 시각만 피하도록 코드를 고정하지 않았다.

[C1 수신기](../../../../05_ROS2_Integration/bench/rplidar_c1/live_esp_frame.py)는 시간 초과 시 요청 시각과 같은 소켓의 전후 [TCP_INFO](../../../../05_ROS2_Integration/bench/encoder_odom/tcp_rx.py)를 남긴다. 순서 이탈, 미확인 송신, PC의 누적 재전송, RTT, 최근 수신 간격을 소켓별로 대조한다. 값이 없으면 null이다. 다른 연결의 누계를 빼지 않는다. [Linux 구조체](https://github.com/torvalds/linux/blob/v6.8/include/uapi/linux/tcp.h)와 PC의 linux/tcp.h 오프셋을 확인했다.

[HTTP 모의 결과](http_tcp.json)에서 구독 준비 전 요청 0건, 헤더 지연과 부분 본문 지연을 구분했다. 1·3·5번만 보존하고 빠진 2·4번은 두 번 경고했다. 120 ms는 재사용 연결의 개별 소켓 대기 한도다. 부분 본문 수신을 포함한 전체 대기는 160.9 ms였다. 새 연결은 500 ms를 사용한다.

## 2. 지도와 주행의 일관성

![지도 위의 SLAM과 AMCL 비교](amcl.png)

[AMCL 재생](amcl_replay.py)은 [원본 MCAP](../2026-12-14_sensor_link_19/run02/bag/metadata.yaml)에서 C1 지도용 스캔, 정적 TF와 odom → base_footprint만 임시로 추렸다. 저장된 map → odom, /pose, /map을 넣지 않았다. 저장 지도는 map_server가 읽고 AMCL이 새 위치를 계산했다. [설정](realtime/amcl.yaml)은 시뮬레이션 설정 사본에서 거리 0.04 m, 각도 0.05 rad, 레이저 범위 0.25~15 m, TF 허용 시간 0.2초로 지정했다. [Nav2 설정 항목](https://docs.nav2.org/configuration/packages/configuring-amcl.html)을 참고한다. 기존 Nav2 운용 파일은 바꾸지 않았다.

| 초기값과 배속 | AMCL 위치 / map → odom | 같은 스캔 160쌍 위치 차이 중앙값 / 95백분위 | 방향 차이 중앙값 |
| --- | --- | --- | --- |
| [원점 1배](realtime/result.json) | 390 / 2,177 | 2.27 / 3.95 cm | 1.00° |
| [원점 2배](known/result.json) | 390 / 2,177 | 2.27 / 3.95 cm | 1.00° |
| [x +18 cm, y +10 cm, 방향 +12° 2배](offset/result.json) | 390 / 2,177 | 2.22 / 20.09 cm | 0.93° |

[SLAM CSV](../2026-12-14_sensor_link_19/run02/poses.csv)가 소수점 6자리여서 시각 차이 1 µs 이하만 같은 스캔으로 판정했다. 결과 파일의 nearby_pairs는 별도 참고치로 110 ms 이내 최근접 256쌍이다. 원점 1배와 2배의 amcl.csv는 바이트까지 일치했다. 초기 위치를 바꾸면 초반 차이가 커진다. 지도를 만든 주행을 다시 썼고 위치 실측값은 없다. 새 주행의 절대 위치 정확도나 자율주행 결과로 사용할 수 없다.

## 3. 전원 없이 재현하기

이 폴더에서 실행한다. ROS 2 Jazzy, Nav2, Chrome, Python Playwright 1.59 및 PyGObject Soup 3가 필요하다. 격리된 로컬 ROS 도메인을 쓰고 각 출력은 새 폴더에 만든다. 변동하는 스케줄 때문에 지연과 위치 메시지 수는 조금 달라질 수 있다.

```bash
export ROS_DOMAIN_ID=108 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
dds=../../../../05_ROS2_Integration/bench/encoder_odom/local_dds.py
out=$(mktemp -d)
python3 timing.py
python3 full_replay.py
for kind in direct browser both
do
    python3 "$dds" python3 dual_replay.py "$out/$kind" --mode "$kind"
done
python3 "$dds" python3 ../2026-12-14_sensor_link_18/check_c1.py --fast-retry --wait-for-mapper
python3 "$dds" python3 amcl_replay.py "$out/normal" --rate 1
python3 "$dds" python3 amcl_replay.py "$out/fast" --rate 2
python3 "$dds" python3 amcl_replay.py "$out/offset" --rate 2 --x 0.18 --y 0.10 --yaw 12
```

[PC 검사 65개](tests.txt)와 [호스트 전용 검사](host_checks.py) · [출력](host_checks.txt.gz). 이전 무구동 전용 검사는 현재 0U 설정을 거부했다. 임시 복사본만 1U로 둔 뒤 예전 계약을 검증했다. 실제 저장본은 BNO085와 WASD·곡선 키 검사에서 확인했다. 보드 빌드와 플래시는 하지 않았다. [그림 생성](figures.py)은 보관된 CSV·JSON과 PGM을 읽는다. 게시 로그에서 PC 경로와 ANSI 색상 코드는 정리했다.
