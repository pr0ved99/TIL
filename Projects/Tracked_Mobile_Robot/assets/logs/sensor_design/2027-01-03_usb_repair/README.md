# STM32 USB 커넥터 재납땜 후 정지 수신 확인

2027-01-03 KST · 사용자가 [전진 시험 중 파손](../2027-01-03_room02_carpet/README.md)된 STM32 보드의 USB 단자를 납땜으로 복구하고 로봇에 다시 연결했다고 보고했다. 이번 확인은 장착 후 정지 상태의 수신에 한정한다.

- [커널 기록](usb.log)에서 00시 38분 59초에 ST-LINK가 ttyACM0, ESP32가 ttyACM1로 등록됐다. 00시 42분 31초까지 새 USB 분리나 인식 오류를 찾지 못했다.
- [Wi-Fi 상태 100건](status.ndjson.gz)은 00시 41분 53초부터 00시 42분 07초까지 서로 다른 STM32 시각을 담고 있다. 모두 ESTOP_ACTIVE, BOTH_LOW, 좌우 PWM·속도 0이었다. ESP32 기동 번호는 114195073, 상태 표본 나이는 1~100 ms였다.
- 00시 42분 24~31초에 ST-LINK 가상 직렬 포트를 읽기 전용 115200 bps로 열었다. [USB 원본](usb.bin.gz)의 K1 70건은 100 ms 간격으로 이어졌고 SENSOR_LINK 70건 모두 usb_err=0이었다. [동시 Wi-Fi 조회 41건](paired.ndjson.gz) 중 k1.ms가 USB와 겹친 40건 모두 seq, j7_uv, j8_uv, state가 일치했다. USB LINK_ERR 7건에서 err=1, ore=1이 증가하지 않았다.
- 두 조회 구간 모두 TRK183의 pair41.state는 RESTART, pair41.stm은 0이었다. 상태 수신은 확인했고 보드 간 MATCH는 미확인이다. 펌웨어 변경, 리셋, 구동 명령은 없었다. 납땜부의 기계적 강도·주행 중 접촉 안정성·디버거 기능은 시험하지 않았다.
