# SENSOR-LINK-18 · 발행이 0.3초씩 멈춘 이유

**2026년 12월 14일 · PC에서 재현 및 우회 확인**  
ROS 2 Jazzy의 Fast DDS가 공유 메모리 포트를 여는 동안 다른 메시지 발행도 같은 송신 잠금을 기다렸다. TMR 직접 수신기는 이때 다음 상태를 처리하지 못한다. 250 ms가 지나면 오래된 센서값으로 위치가 계속 나가는 것을 막기 위해 출력을 중단한다.

![노드 참여를 반복했을 때 기본 설정과 로컬 UDP 비교](comparison.png)

## 1. 멈춘 순간 누구를 기다렸나

| 추적 위치 | 확인한 내용 |
| --- | --- |
| TMR 수신기의 주 스레드 | 1,067번째 발행인 `/imu/data`에서 `__rmw_publish → RTPSWriter::send_nts → pthread_mutex_lock` 대기 |
| 잠금 소유자 | GDB에서 주 스레드의 `mutex->__data.__owner` 값이 **210680**. 스레드 목록에서 같은 번호가 **dds.ev.0** |
| 해당 DDS 스레드 | 응답을 보내던 중 `SharedMemTransport::send → find_port` 안에서 세마포어 대기 |
| 다른 독립 시험 | ROS 숫자만 보내도 `find_port` 안에서 `nanosleep`과 발행 측 잠금 대기가 동시에 관찰됨 |

[스레드와 잠금 원문 발췌](stack.txt) · 직접 수신기에서 발행이 75 ms를 넘었을 때 시험용 자식 프로세스에 GDB를 붙였다. 디버거가 실행을 잠시 멈추므로 이 회차의 487 ms는 성능 비교에서 제외했다. 실물 04회차에는 호출 스택이 없다. 그때 바퀴 메시지 발행 시각부터 기록기 수신까지 [307.940 ms](../README.md)가 걸린 현상과 잘 들어맞는 PC 원인이다.

**왜 300 ms대가 반복됐나**  
설치 버전은 Fast DDS 2.14.7, rmw_fastrtps_cpp 8.4.5다. [송신부](https://github.com/eProsima/Fast-DDS/blob/v2.14.7/src/cpp/rtps/participant/RTPSParticipantImpl.h#L288-L316)는 송신 자원 잠금을 잡은 채 전송한다. [공유 메모리 포트 검사](https://github.com/eProsima/Fast-DDS/blob/v2.14.7/src/cpp/rtps/transport/shared_mem/SharedMemGlobal.hpp#L862-L898)는 리스너 상태가 아직 확인되지 않으면 [기본 1,000 ms](https://github.com/eProsima/Fast-DDS/blob/v2.14.7/include/fastdds/rtps/transport/shared_mem/SharedMemTransportDescriptor.h#L45-L52)를 [3으로 나눈 시간](https://github.com/eProsima/Fast-DDS/blob/v2.14.7/src/cpp/rtps/transport/shared_mem/SharedMemGlobal.hpp#L1279-L1281)만큼 기다린다. 발행이 이 대기 중간에 시작되면 남은 시간만큼 밀릴 수 있다. 포트 검사에서 최초로 대기가 생긴 이유와 각 회차의 정확한 내부 분기는 미확정이다.

## 2. 같은 입력으로 비교

[PC 시험](../test_local.sh)에서 상태 417개를 25초에 걸쳐 로컬 WebSocket으로 보냈다. C1은 04회차 기록의 스캔과 전방 표시만 재생했다. 두 기록은 서로 다른 주행이라 지도 정확도 판정에는 쓸 수 없다. RViz는 껐다. 클라이언트 응용 데이터 송신은 모든 회차 0건이다.

| 조건 | 입력 완주 | 최장 발행 | 최대 상태 간격 | 최대 /odom 수신 간격 | EKF 주기 경고 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 기본 · 임시 노드 반복 | 0/3 | 318.670 ms | 337.869 ms | 362.876 ms | 9 |
| 로컬 UDP · 임시 노드 반복 | 3/3 | 0.897 ms | 70.699 ms | 38.671 ms | 0 |
| 로컬 UDP · 전방 거리 조회 | 2/2 | 0.271 ms | 71.341 ms | 38.714 ms | 0 |
| 로컬 UDP와 분리 기록 · 임시 노드 반복 | 1/1 | 0.272 ms | 70.581 ms | 34.055 ms | 0 |
| 로컬 UDP와 분리 기록 · 전방 거리 조회 | 1/1 | 0.912 ms | 70.877 ms | 33.976 ms | 0 |

- **임시 노드 반복**은 로봇과 무관한 토픽을 2.5초 구독하는 [노드](../observer.py)를 약 1.06초마다 최대 18개 시작했다. 직접 연결 기본 세 회차는 261·161·261개에서 중단됐다. 두 번째는 원본 bag의 첫 스캔 시점인 10.6초에 도달하기 전이었다. 조회만 세 차례 했던 과거 기본 설정에서는 완주한 회차도 있었다.
- **전방 거리 조회**는 기존 `ros2 topic echo`를 매회 3회 실행했다. 로컬 UDP 7회 전체에서 원본 2,919개가 일치하고 바퀴·관절·자이로가 각 1,750개로 일치했다. 위치와 TF 5,260쌍이 일치했고 위치는 매회 30 Hz였다. 정상 회차도 마지막 입력 후 의도적으로 무응답을 만들어 250 ms 기준에 따른 종료를 확인한다.
- **공백을 보존한 시험**에서 [실물 간격 재생](gap.json)과 [추가 310 ms 공백](early_gap.json) 모두 120개가 일치했다. 위치는 멈춘 채로 공백 뒤 4개와 40개가 각각 원본에 남았다.
- **숫자만 보낸 대조 시험**에서는 약 10 ms마다 UInt64를 보내는 프로세스 3개, 수신기 1개, 임시 노드 8개로 비교했다. [각 2회 결과](minimal.json)에서 기본 설정은 세 프로세스가 두 번 모두 거의 동시에 323~333 ms 대기했다. 로컬 UDP에서는 최장 0.357 ms였다.

[10회 수치](results.json) · [기본 회차](def_ch1/) · [UDP 회차](udp_ch1/) · [분리 기록 회차](udp_split/) · [검사 34건](tests.txt) · [수치 검증 코드](../check_dds.py) · [그래프 코드](../plot_dds.py)

원본 보관 세 회차는 개별 관찰자 로그를 한 파일로 합치고 실행 로그에서 PC 경로를 가렸다. 실행 중 시험 스크립트를 수정해 셸 오류가 난 UDP 회차는 제외하고 새 경로에서 다시 실행한 `udp_ch3b`를 사용했다.

## 3. PC 안에서만 우회하는 방법

[Jazzy의 LOCALHOST 설정](https://github.com/ros2/rmw_fastrtps/blob/jazzy/rmw_fastrtps_shared_cpp/src/participant.cpp#L170-L200)은 공유 메모리를 직접 추가한다. [실행 도구](../../../../../../05_ROS2_Integration/bench/encoder_odom/local_dds.py)가 자식 프로세스에 한해 [전용 XML](../../../../../../05_ROS2_Integration/bench/encoder_odom/loopback_udp.xml)을 적용한다. 노드 탐색과 데이터 전송 모두 UDPv4의 127.0.0.1만 사용한다. 첫 UDP 시험에서 수신기·EKF·robot_state_publisher 세 프로세스의 UDP 소켓이 모두 127.0.0.1에 묶이고 공유 메모리 스레드가 없음을 확인했다.

기존 LOCALHOST 실행은 유지했다. 새 방식으로 실행할 때는 **같은 도메인의 수신기, EKF, bag, C1 ROS 발행기 및 RViz 모두** 같은 도구를 거친다. SYSTEM_DEFAULT만 셸에 전역 설정하지 않는다. 수신기는 지정된 파일 경로·해시·환경을 검사한다. ESP32와 PC 사이의 통신 방식, ROS QoS, 센서 갱신 제한은 그대로다.

이 폴더에서 프로젝트의 사용하지 않는 로컬 도메인으로 다음 PC 시험을 실행할 수 있다.

```bash
bench=../../../../../../05_ROS2_Integration/bench/encoder_odom
export ROS_DOMAIN_ID=104 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
out=$(mktemp -d)
bash ../test_local.sh "$out/default" churn
python3 "$bench/local_dds.py" bash ../test_local.sh "$out/udp" churn
python3 "$bench/local_dds.py" bash ../test_local.sh "$out/split" observe split
python3 ../check_dds.py "$out/default" "$out/udp" "$out/split"
python3 "$bench/local_dds.py" python3 ../../check_recording.py "$out/gap" --early
```

**[후속 실물 시험](../../README.md)**에서 분리 기록과 로컬 UDP로 정지 상태의 센서·RViz·bag 연속성을 확인했다. 직진 준비 중 [다른 상태 수신 공백](../../live_gap.png)이 발생했다. 03회차 자이로 단독 공백과 C1 순번 누락은 별도로 추적한다. 실물 무선 구간과 모터 제어 지연은 이번 PC 시험에서 측정하지 않았다.
