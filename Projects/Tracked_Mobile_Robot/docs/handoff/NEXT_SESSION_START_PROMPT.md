# 다음 세션 시작 프롬프트

TMR 작업을 이어서 진행하자. 루트와 프로젝트 AGENTS.md, [현재 인수인계](CURRENT_SESSION_CONTEXT.md), [12/09 계측·IMU 재기동 기록](../progress/2026-12-09_progress.md)을 읽어.

12/09에 6채널 PC 환산, [입고 시험표](../verification/51_RevA3_First_Board_Inspection_ko.md) 작성, BNO085 정지·수동 회전을 마쳤어. B2 리셋에서는 3회 모두 첫 표본을 받았고 USB 재연결 3회는 TX_OK 뒤 1초 타임아웃이었어. 집에서는 냉기동 알림·설정 응답을 MCU 시각과 함께 남겨 첫 표본이 끊긴 위치를 찾아. 12/08에 J3_AUX5V는 복구했고 이후 IMU 벤치에 USB를 사용했으니 재개할 때 현재 전원 연결 상태를 확인해. 노트북만 있으면 UART 원본의 시각·순번·단위를 정리해. 다음은 제한전원 확인, 도착품별 하네스·LiDAR 검사야. [일자별 계획](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

시뮬레이션을 다시 실행할 때는 [GATE-02 결과](../verification/48_Simulation_Gate02_2026-11-24_ko.md)를 참고해. 시뮬레이션 기본 주행은 Nav2야. 주행을 재현할 때는 보고서의 P05 명령과 15 cm·무접촉·2초 정지 기준을 사용해.
