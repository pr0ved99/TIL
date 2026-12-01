# 다음 세션 시작 프롬프트

TMR 작업을 이어서 진행하자. 루트와 프로젝트 AGENTS.md, [현재 인수인계](CURRENT_SESSION_CONTEXT.md), [12/02 마감과 재개 순서](../progress/2026-12-02_progress.md)를 읽어.

집에서는 [7채널 ADC 실측](../verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md)에서 재개해. 직전 상태 B에서 CubeIDE Terminate 후 NUCLEO USB 분리를 확인했다. ESP32는 만능기판에서 분리돼 있다. 배터리와 외부 전원 두 2핀은 이 USB 벤치에서 사용하지 않았다. 마지막 B 배선은 PA4·PB0·PC0·PC1이 GND, PC2·PC3가 같은 분압점이야. 기존 이미지에서 보드 시각 60초 이상 연속 수신을 먼저 확인하고 TIM2 중단·재시작으로 넘어가.

발주 준비는 U2 1개와 J7·J8 450 mm 감지 하네스 2개의 납기부터 확인한다. 집에서는 조건부 재고와 CAN 배선 길이를 확인하고, 제작업체 미리보기의 PCB 외곽과 홀을 제조 ZIP에 대조한다. 시뮬레이션을 다시 실행할 때는 [GATE-02 결과](../verification/48_Simulation_Gate02_2026-11-24_ko.md)를 참고해. 시뮬레이션 기본 주행은 Nav2야. 주행을 재현할 때는 보고서의 P05 명령과 15 cm·무접촉·2초 정지 기준을 사용해.
