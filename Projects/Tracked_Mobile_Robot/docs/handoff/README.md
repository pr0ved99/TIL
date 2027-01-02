# Handoff Notes

**1/3 마감**　[검증 73](../verification/73_ROOM02_and_Wired_Forward_2027-01-03_ko.md) · [재개 순서](NEXT_SESSION_START_PROMPT.md)　실물 1회는 끝났다. USB 없이 명령을 시작할 수 있는지 PC에서 저장본을 먼저 대조한다.

**1/2 마감**　[재개 순서](NEXT_SESSION_START_PROMPT.md) · [빌드 근거](../verification/72_DV1_Manual_and_Nav2_2027-01-02_ko.md)　새 STM32와 기존 ESP32의 USB 단독 대조부터 시작한다.

**1/1 · [노트북 복습부터 재개](NEXT_SESSION_START_PROMPT.md)**　[마감 기록](../progress/2027-01-01_progress.md)에서 실물 검증 범위와 저장소에만 반영된 변경을 구분한다.

**12/31 · [DV1 실물 확인](../verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)**　[현재 상태](CURRENT_SESSION_CONTEXT.md) · [재개 순서](NEXT_SESSION_START_PROMPT.md) · [운용 범위](CURRENT_MVP_OPERATION_RUNBOOK_ko.md). 단독 5차에서 PC가 반납 응답을 받았다. 6·7차는 feedback 정지 후 추가 PWM이 없었다. 8차는 버튼 해제 후 정상 정지와 반납을 확인했다. 9차는 ROS 2 제어 소켓 종료 후 정지와 재출발 없음을 확인했다.

**12/30 · [TRK183 설치판과 DV1 개발 범위](../verification/70_TRK183_and_DV1_2026-12-30_ko.md)**　[현재 상태](CURRENT_SESSION_CONTEXT.md)와 [다음 대화](NEXT_SESSION_START_PROMPT.md)에서 2단계 수신 검사부터 재개한다.

**12/29 · [검증 69](../verification/69_TRK183_Carpet_and_Speed_2026-12-29_ko.md)**　[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [운용 범위](CURRENT_MVP_OPERATION_RUNBOOK_ko.md). TRK183 설치 후 정지 대조를 마쳤다. 카펫 15%와 PI 첫 보정을 비교한다.

## 12/28 · ADC 진단 마감

[재개점](NEXT_SESSION_START_PROMPT.md) · [현재 상태](CURRENT_SESSION_CONTEXT.md) · [운용 범위](CURRENT_MVP_OPERATION_RUNBOOK_ko.md) · [검증 68](../verification/68_RevA3_ADC_C88_2026-12-28_ko.md)

ADC 진단 당시에는 C-78 센서 전용판을 썼다. C-88 보드 설치 없이 진단을 마쳤다. 주행 제어를 재개할 때 [지면 회전의 출발과 유지](../../assets/logs/sensor_design/2026-12-21_sensor_link_178/README.md)를 구분한다.

## 12/27 · C-69 종료

[재개점](NEXT_SESSION_START_PROMPT.md) · [현재 상태](CURRENT_SESSION_CONTEXT.md) · [운용 범위](CURRENT_MVP_OPERATION_RUNBOOK_ko.md) · [검증 67](../verification/67_RevA3_C69_2026-12-27_ko.md) · [일자별 계획](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

좌우 공중 단측 전진과 정지 판정을 각각 확인했다. 당시 후속인 전압 독립점과 전류 기준은 27일 저녁에 검토했다.

## 12/23 · C-31 전류 센서 비교 종료

[현재 상태](CURRENT_SESSION_CONTEXT.md)와 [다음 시작점](NEXT_SESSION_START_PROMPT.md)을 먼저 읽는다. [검증 60](../verification/60_RevA3_Board1_C31_2026-12-23_ko.md)에서 1호 조립부터 전압과 직류 응답까지 확인한 범위를 구분했다. 모터 전원선은 분리 상태다.

## 12/21 · 다음 시작점

공중 좌회전 10회 실측이 끝났다. 왼쪽 기본 듀티는 PC에서 비교했고 +4‰는 보류했다. 우회전 기본 동작과 실물 Nav2 첫 도착이 우선이다.

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [검증 59](../verification/59_Pivot_PI_2026-12-21_ko.md) · [1호 검수표](../verification/51_RevA3_First_Board_Inspection_ko.md)

## 12/18 당시 · SENSOR-LINK-105 · 좌우 독립 PI 전진 완료

[검증 58](../../docs/verification/58_Independent_PI_2026-12-18_ko.md) · [실측 그래프 PDF](../../assets/logs/sensor_design/2026-12-18_sensor_link_105/speed105.pdf) · [일자별 계획](../../docs/plans/2026-11-27_TMR_Daily_Plan_ko.md) · [간트 차트](../../docs/plans/2026-11-27_TMR_Project_Gantt_ko.md)

104회차 펌웨어를 두 보드에 적용했다. 105회차 공중 전진 5초에서 좌 500·우 320 CPS로 목표를 나눴고 감속 후 2.5초 평균은 좌 500.8·우 318.4 CPS였다. 지면 정지 거리와 실물 Nav2 도착은 미확인이다.

12/18~19 예정 작업은 비우고 20일 일요일 휴식도 유지한다. 21일에 ROOM-02 후반 저속 요청 8건과 PCB 1호 검수부터 재개한다.

## 12/17 당시 · SENSOR-LINK-70 · OFF·P·PI 공중 시험용 소스 반영

[두 보드 변경점](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_Control_70_ko.md) · [비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Speed_70_ko.pdf) · [검증 57](../verification/57_Speed_Control_Build_2026-12-17_ko.md)

[교체 ZIP](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/TMR_70_replacements.zip) · [반영 전 안내 보관본](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/APPLY_ko.md) · [PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/README.md) · [비교 PDF](../../assets/logs/sensor_design/2026-12-17_sensor_link_70/speed_modes_70_ko.pdf)

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · STM32·ESP32 소스 4개를 수정하고 2개를 추가했다. 6개 모두 PC 검증본과 일치한다. 두 프로젝트 모두 사용자 빌드가 성공했고 산출물에서 70회차 변경을 확인했다. 플래시와 실물 동작은 미확인이다.

## 12/17 · SENSOR-LINK-69 · 당시 기록 · 목표 속도와 좌우 출력의 통신 검증

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [PC 통신 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_69/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_69/speed_p_69_ko.pdf)

PC에서 ESP32가 목표를 보내고 STM32가 좌우 출력을 보정해 돌려주는 전 과정을 확인했다. 단독 120건과 재부팅 없는 연속 시험 6개 조합이 모두 예상과 일치했다. 정상 P 시험 62건의 속도·출력 보고 434쌍이 일치했다.

[실물 Nav2 첫 목표 도착](../../05_ROS2_Integration/bench/nav2_first_goal/README.md)을 우선하고 PCB 1장 검증을 병행한다. 다음은 PC에서 실시간 Nav2 속도 명령을 모의 수신기에 연결해 좌우 목표 속도와 취소·통신 중단 시 정지를 확인하는 일이다. P 전용 화면은 후순위다.

## 12/17 · SENSOR-LINK-68 · 당시 기록 · 출발 후 P 제어 전환과 정지 확인

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [PC 통합 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_68/speed_p_68_ko.pdf)

기존 STM32 코드의 임시 복사본에 67회차 P 제어를 연결했다. 양쪽 회전 확인 뒤 새 속도로 보정하고 첫 출력부터 1초에 양쪽을 껐다. PC 통합 검사 248건이 예상대로 동작했다.

다음은 ESP32와 STM32가 P 시험 선택, 목표 속도, 좌우 출력과 종료 사유를 같은 회차로 주고받는지 PC에서 검증하는 일이다. 실제 출발 듀티와 Kp는 미정이다.

## 12/17 · SENSOR-LINK-67 · 당시 기록 · P 제어 C 후보와 엔코더 갱신 시각

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [PC 검증](../../assets/logs/sensor_design/2026-12-17_sensor_link_67/README.md) · [한 장 설명](../../assets/logs/sensor_design/2026-12-17_sensor_link_67/speed_p_67_ko.pdf) · [C 후보](../../03_Firmware/tests/speed_control_candidate/README.md)

양쪽이 이미 회전 중인 공중 조건용 PC 후보이며 기동 로직과 실물용 Kp는 미정이다. 보드 소스 변경·MCU 빌드·플래시·추가 구동은 없었다. 다음은 기존 STM32의 두 속도 갱신 시각과 카운트·권한을 함께 전달하고 출력 제어권을 전환하는 경로를 PC에서 검증하는 일이다. 실제 펌웨어에는 아직 반영하지 않는다.

## 12/16 · SENSOR-LINK-66 · 당시 기록 · 같은 목표 속도와 좌우 P 제어 PC 실험

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [평가 방법과 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_66/speed_p_66_ko.pdf)

다음은 ⑤ STM32 적용 전 PC에서 속도 제어 C 후보를 검증하는 일이다. 0 요청·미출발·엔코더 오류·기한 초과·출력 제한부터 확인한다. 시뮬레이션의 60‰ 하한은 실물에 적용하지 않는다.

## 12/16 · SENSOR-LINK-65 · 당시 기록 · 좌우 궤도의 전진·후진 속도 비교

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [분석 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/README.md) · [그래프 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_65/speed_65_ko.pdf)

반면 52·53회차 양쪽 동시 감속 7.9→6.0%에서 누적 카운트는 오른쪽이 전진 6.5%, 후진 15.7% 많았다. 구동 조건과 회차가 달라 고정 듀티 보정이나 지면 속도 환산은 보류한다. 다음은 PC에서 동시 구동 기록으로 좌우 목표 속도를 같게 두는 경우의 제어 평가 기준을 정한다. 완료한 공중 시험은 반복하지 않는다.

## 12/16 · SENSOR-LINK-64 · 당시 기록 · 왼쪽 전진 한 단계 완료와 기록기 자동 종료

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_64/README.md)

왼쪽 전진 한 단계 PASS와 기록기 자동 종료를 실물에서 확인했다. 현재 USB 전원만 유지한다.

## 12/16 · SENSOR-LINK-63 · 당시 기록 · 공중에서 W 해제 후 정지 보고 두 건 확인

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_63/README.md)

W 해제 후 263·363 ms의 두 정지 보고와 조종 탭 결과가 일치했다. 실물 시험을 마치고 두 보드 USB 전원만 유지했다.

## 12/16 · SENSOR-LINK-62 · 당시 기록 · 공중 시험 정지 확인과 PC 판독

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [ESP32 교체 코드](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_62.md) · [재생 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/README.md) · [검사 로그](../../assets/logs/sensor_design/2026-12-16_sensor_link_62/checks.txt)

사용자가 ESP32 빌드·플래시를 마쳤다. 새 화면 24,531바이트가 BIN과 일치했고 대기 보고 65건 모두 시험 준비가 잠겼다. 공중 시험에서 실제 `t62`와 STM 원본 두 보고의 대조는 남아 있다.

## 12/16 · SENSOR-LINK-61 · 당시 기록 · 정지 확인 기한과 연속 보고 비교

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [28건 PC 재생 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_61/README.md)

28건 중 4건은 첫 0 뒤에 오른쪽 속도가 다시 잡혔다. 100 ms 간격으로 두 번 연속 양쪽 출력·속도 0과 누적 카운트 일치를 확인한 뒤에는 관찰 구간 안에서 추가 변화가 없었다. 실물 적용은 보류했다.

## 12/16 · SENSOR-LINK-60 · 당시 기록 · 회전 중 W 키 해제

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [실측과 PC 재현](../../assets/logs/sensor_design/2026-12-16_sensor_link_60/README.md)

왼쪽 전진 중 W를 놓아 중단했고 양쪽 정지를 확인했다. ESP32 내부 확인은 261 ms, 조종 탭 요청부터 결과 기록까지는 351 ms였다.

## 12/16 · SENSOR-LINK-59 · 당시 기록 · ESP32 출발·정지 시각 실물 확인

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [교체 코드 ①·②](../../03_Firmware/tests/duty_bench_candidate/SENSOR_LINK_59.md) · [PC 확인 결과와 한계](../../assets/logs/sensor_design/2026-12-16_sensor_link_59/README.md)

[왼쪽 전진 1초 실측](../../assets/logs/sensor_design/2026-12-16_sensor_link_59/left_forward/README.md)에서 ESP32 진단 기록을 확인했다. 화면과 종료 보고 18건 모두 PASS·2/2였다. 왼쪽 +592, 오른쪽 0카운트였다.

## 12/16 · SENSOR-LINK-58 · 당시 기록 · 출발·정지 시각 기록 PC 검증

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [모의 시험 원리 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_58/how_pc_test_ko.pdf) · [기록 형식과 검사 결과](../../assets/logs/sensor_design/2026-12-16_sensor_link_58/README.md)

설치판은 ESP32 55회차와 STM32 54회차다. 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·BX100과 보드용 2핀 분리, JP5 U5V, 두 보드 USB 전원·양쪽 정지다. 58회차는 PC 모의 시험만 했다.

## 12/16 · SENSOR-LINK-57 · 당시 기록 · 첫 출력 전 중단과 정지 미확인

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [다음 세션](NEXT_SESSION_START_PROMPT.md) · [6건 분석과 한계](../../assets/logs/sensor_design/2026-12-16_sensor_link_57/README.md) · [한 장 요약](../../assets/logs/sensor_design/2026-12-16_sensor_link_57/timing_57_ko.pdf)

설치판은 ESP32 55회차와 STM32 54회차다. 마지막 사용자 확인은 S0 잠금·S1 OFF, LiPo·BX100과 보드용 2핀 둘 다 분리, JP5 U5V, 두 보드 USB 전원·양쪽 정지다. 이번 작업은 저장 기록만 사용했다.

## 12/16 · SENSOR-LINK-54 · 당시 기록 · [다음 세션](NEXT_SESSION_START_PROMPT.md)

두 보드에 54회차 설치, 전진·후진 감속 각 4회 종료. S0 잠금·S1 OFF, LiPo·BX100 분리, 두 보드는 USB 전원만 유지하고 양쪽 궤도는 정지했다. JP5 U5V, XL4015 #1 보드용 2핀 두 개 분리. 다음은 조종 탭에서 요청 번호와 응답·종료 상태의 수신 순서를 기록할 방법을 점검한다. 정지 조건과 100‰ 상한을 유지한다.

[실측 비교 PDF](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/duty_54_board_ko.pdf) · [시험별 원본과 분석](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/board/README.md)

[검증 56](../verification/56_Reverse_Search_2026-12-16_ko.md) · [PC 검사 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_54/README.md) · [판정 그림 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_54_ko.pdf)

## 12/16 · SENSOR-LINK-53 · 당시 기록 · 현재 공중 구동 시험판

[현재 상태](CURRENT_SESSION_CONTEXT.md) · [재개 지시](NEXT_SESSION_START_PROMPT.md)　브라우저 재연결과 ARM 직후 무효 표본, 정지 확인 지연부터 PC에서 점검한다. 실물은 오른쪽 전진 100→45‰ 단계별 감소가 남았다.

[검증 55](../verification/55_Lifted_Duty_2026-12-16_ko.md) · [실측 기록](../../assets/logs/sensor_design/2026-12-16_sensor_link_53/README.md) · [좌우 비교 PDF](../../07_Embedded_Learning_Notes/06_STM32_ESP32_Firmware_Textbook/Duty_53_ko.pdf)

## 이전 회차 기록

**12/15 마감**　SENSOR-LINK-35 빌드 완료, 플래시 전이다. 전원은 분리한 채 실제 USB 전원 경로부터 확인한다.

[21~35회차 결과와 한계](../verification/54_ROOM02_and_Low_Speed_Build_2026-12-15_ko.md) · [PCB 수령·검수](../verification/51_RevA3_First_Board_Inspection_ko.md) · [일정](../plans/2026-11-27_TMR_Daily_Plan_ko.md)

### 회차별 기록

**12/15 새벽 · [SENSOR-LINK-35](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/README.md)**　[ESP32 저속 시험 화면](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/preview.png) · [교체 코드](../../assets/logs/sensor_design/2026-12-15_sensor_link_35/PAGE.c.txt)　PC에서 정상 24개 조합과 중단·오류 45개를 확인했다. 사용자가 PAGE를 반영했고 저장본 PC 검사를 통과했다. ESP-IDF 빌드 성공, 앱 파티션 12% 여유. 플래시와 실물 시험은 남았다.

**12/15 새벽 · [SENSOR-LINK-34](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/README.md)**　[모의 화면](../../assets/logs/sensor_design/2026-12-15_sensor_link_34/preview.png)　정지 출발·출력 하향의 정상 24개 조합과 예외 29개를 PC에서 검증했다. 이 모형을 바탕으로 35회차 조종 화면을 설계했다.

**12/14 밤 · [SENSOR-LINK-33](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/README.md)**　[출발과 회전 유지 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_33/speed.png)　5%에서 정지 후 출발한 근거가 부족하다. 기존 직진 입력의 좌우 출력을 양방향 100단계씩 계산했다. 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-32](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/README.md)**　[궤도와 차체 속도 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_32/compare.html)　전진 100 mm/s 요청에서 엔코더 81.5, LiDAR 80.9 mm/s가 중앙값이었다. 회전 중 밀림과 안쪽 궤도 카운트 정체를 구분했다. PC 후보의 실물 적용은 보류한다.

**12/14 밤 · [SENSOR-LINK-31](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/README.md)**　[Nav2 입력과 PWM 방향 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_31/compare.html)　PC에서 7회 주행의 이동 입력 844개를 530개 CMD로 변환하고 취소·갱신 중단·재연결을 모사했다. 일부 조합에서 궤도 목표와 PWM 부호가 반대여서 PC 후보에서 차단했다. 실물 전송은 보류한다.

**12/14 밤 · [SENSOR-LINK-30](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/README.md)**　[취소 전후 비교](../../assets/logs/sensor_design/2026-12-14_sensor_link_30/compare.html)　가상 주행 6회 중 2회에서 취소 후 전진 값이 다시 나왔다. 최종 출력을 먼저 닫아 Gazebo 쪽에서 받은 취소 후 명령 549개 모두 0을 확인했다.

**12/14 밤 · [ROOM-02 비교 화면](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/compare.html)**　[밀림 보정 후보](../../assets/logs/sensor_design/2026-12-14_room_02_slip/README.md)로 회전 구간 SLAM과 AMCL 간 최대 차이가 18.63 → 2.80 cm로 줄었다. [29회차 Nav2 가상 주행](../../assets/logs/sensor_design/2026-12-14_sensor_link_29/README.md)은 별도로 3회 도착, 평균 오차 2.85 cm였다. 취소 직후 전진 명령 1건이 더 관측됐다. 실물 적용은 보류한다.

**12/14**　[인수인계](CURRENT_SESSION_CONTEXT.md) · [다음 세션 시작](NEXT_SESSION_START_PROMPT.md) · [확인 범위](../verification/53_Room_Map_and_WiFi_2026-12-14_ko.md)

[ROOM-02 재매핑과 통신 분석](../../assets/logs/sensor_design/2026-12-14_room_02/README.md)　사용자가 거울과 가림막 위치를 표시했다. 주행 중 414 ms 수신 공백을 두 경로로 보완했다. [새 지도 AMCL 재생](../../assets/logs/sensor_design/2026-12-14_room_02_amcl/README.md)에서 회전 중 밀림을 확인했다. [Space 해제 경로](../../assets/logs/sensor_design/2026-12-14_space/README.md)를 PC에서 검증했다. 사용자 설명에 따라 Space 재시험을 생략한다.

### 이전 기록

**12/13 재개점**　두 보드와 배터리는 분리했다. 전원 없이 [다음 세션](NEXT_SESSION_START_PROMPT.md)에서 SENSOR-LINK-03 시간 처리를 먼저 확인한다. [인수인계](CURRENT_SESSION_CONTEXT.md)

### 앞선 기록

**12/12 재개점.** C1 공유기 경유 스캔·차체 왼쪽 방향 확인을 마쳤다. [다음 세션](NEXT_SESSION_START_PROMPT.md)은 기존 NUCLEO에서 BNO085 냉기동 응답을 추적한다. [12/12 기록](../progress/2026-12-12_progress.md)

**12/08 주문 완료.** PCB·부품 주문 완료. 기존 NUCLEO 60.2초 수집과 복구를 완료했다. 다음 세션은 [IMU 냉기동 설정 응답 추적](NEXT_SESSION_START_PROMPT.md)에서 재개한다. [12/08 발주 기록](../progress/2026-12-08_progress.md)

**12/01 재개점.** J9 전원·역급전과 버스 하네스를 검토한 뒤 제조사 외곽 규칙을 정식 PCB에 적용한다. [12/01 실측과 다음 작업](../progress/2026-12-01_progress.md)

**12/02 발주 준비 재개점.** [RevA.3 마감과 남은 작업](../progress/2026-12-02_progress.md) · [발주 수량표](../../09_Electrical_Design/KiCAD/TMR_Monitor_Shield_RevA/RevA3_Order_BOM_2026-12-01.xlsx)

**11/28 당시 쉴드 재개점.** RevA 회로 부품 40개 풋프린트 지정·배치와 양면 배선, 필터 13개 부품 재배치, 아랫면 GND 면을 마쳤다. 최종 PCB의 DRC·미배선·회로도 대조 오류가 각각 0건이다. ChatGPT 검토 자료를 준비했고 답변 수신을 기다린다. 보호 분기 결정, 1:1 적층·하네스 확인과 제조 파일 대조가 발주 전에 남아 있다. [현재 인수인계](CURRENT_SESSION_CONTEXT.md) · [11/27~28 쉴드 마감](../progress/2026-11-28_progress.md#112728-마감)

**11/27 · 실물 계측과 시뮬레이션.** TMR이 Gazebo에서 벽 뒤 목표 P05에 도착했다. Nav2는 4.30 cm, A* 경로·AMCL 위치 보정·PPO 속도 제어는 두 번 실행해 8.49 cm와 8.10 cm 오차였다. 세 회차 모두 장애물 접촉 0회와 2초 이상 정지를 확인했다. 기본 주행은 Nav2다. 노트북에서는 ELEC-01 보호 회로를 검토한다. 외부 입력 여섯 핀과 VREFINT의 7채널 DMA 출력을 확인했다. 12/08에 상태 B의 60.2초 연속 수신과 TIM2 중단·복구를 확인했다. [측정 기록](../progress/2026-12-08_progress.md) [7채널 벤치 실측](../verification/50_ADC_DMA_7_Channel_Bench_2026-11-27_ko.md) [결과·실패 회차·재현 명령](../verification/48_Simulation_Gate02_2026-11-24_ko.md)

**11/20 비실물 대조:** [결과46](../verification/46_MVP_Nonphysical_Closeout_2026-11-20_ko.md) — 부품/선재 기록과 계산·기존 시험 대조 완료. 현재 남은 설계/기록 수용과 실물 증거를 구분하며 이전 날짜의 다음 작업을 재실행하지 않는다.


**MVP 수용 기록 · 2026-11-20:** [수용 변경안 채택44 §10](../verification/44_EStop_Acceptance_Proposal_2026-11-19_ko.md)으로 **T005A PASS — 모터 분리·시험한 정상 전원 구성의 공급 차단/PWM 정지/무자동 재출발 기능 범위**. 수치 잔류 전압/에너지·전체 역급전 수용은 OPEN이다. 상위9 PASS·4 PARTIAL, T007 나머지 선행/정량 실측은 BLOCKED. 120fps 촬영 설정 보고를 확보했다. 수시로 바뀌는 모터 연결 상태와 다음 무전원 준비는 현재 인수인계/결정44의 최신 실물 기록을 따른다. 잔여 선행 수용과 정지 측정 준비가 남아 있다. K1 양쪽12AWG 확인으로14AWG 기반 교체/공구 구매 요구는 철회됐다. 새 회로/실물/빌드·플래시/외부 게시 없음. 아래 날짜별 판정은 당시 이력이다.

**이전 · 2026-11-17 마감:** 보호 저항의 목적은 합선 판별이 아닌 전류 제한이다. 지속 단락 정격/설치 조건을 확인하고 TCR는 오차 상한 비교로 검토 깊이를 제한한다. 보유24AWG는 실리콘 피복 연선이라는 사용자 보고를 반영했다. 내부1TB SSD 절반을 Ubuntu 듀얼부팅에 배정할 계획이며11/19 백업·점검→조건 충족 시11/20 전환을 권고한다. PCB와 가상 IMU/LiDAR·odom/TF·Nav2를 병행하고 RL은 기준선 이후 선택적으로 비교한다. 새 설치/구현·실측 완료는 아니다. [새 단계·일자별 계획](../plans/2026-11-17_Ubuntu_Nav2_Simulation_and_RL_Roadmap_ko.md) · [11/17 기록](../progress/2026-11-17_progress.md) · [검증/게시](../../assets/logs/planning/2026-11-17_ubuntu_nav2_closeout/README.md). 아래 날짜별 설명은 당시 범위다.

**이전 · 2026-11-15 마감:** B Retry01의 평균 효과와5mV 편향 잔류를 확인했고 사용자는 편향이 평균으로 제거되지 않음을 이해했다고 보고했다. C는 사용자 선택으로 실행 생략.03_15 감지선 단락의 R7 유무 비교 회로·CSV·워크북을 확보했다(공급7.266mA 대8.000A). 실제 ADC 잡음/보호/열 검증이나 제작 CAD 반영은 아니다. 다음은 J7/J8 하네스·설치 조건 → 보호 저항 정격 대조이며 새 감지선 사양은 미정이다. 수기 전체 완료는 미보고, NotebookLM 별도. [진행·근거](../progress/2026-11-15_progress.md) · [배터리 ADC 제조사 근거](../../09_Electrical_Design/31_Battery_Voltage_ADC_Reference_Basis_2026-11-15_ko.md).

**이전 · 2026-11-14 마감:** 실습 A·B의 사용자 KiCad 원본과 CSV 후처리 결과를 확보했다. B는 VADC 뒤에 가상 잡음을 더해 평균의 효과를 관찰한 학습 모델이며, 실제 RC 잡음 억제·ADC 잡음 예산 검증이 아니다. 사용자가 B의 의미가 불분명하다고 밝혀 목적을 다시 설명했으며 수기·이해 완료는 미보고다. 다음은 B의 목적·결론을 짧게 연결해 확인한 뒤 기존 C(주기성 성분·alias) → 03_15 감지선 단락 실습 → 하네스·보호 정격 검토다. B 반복 실행이나 새 HTML/FFT 실습을 자동 추가하지 않는다.  [마감·재개 근거](../progress/2026-11-14_progress.md).

**이전 · 2026-11-13 마감:** 41-1~41-5 포트·정상조건·전원 전이·고장/오접속 설명 자료와 기본 도면·보고서/자료 최신화 누락 수정을 마감한다. 사용자 수기/이해 완료는 미보고이며 ADC 구현·실측/보호 PASS와 구분한다. 다음은41-6 보호 경로·검증 기준이다. [마감 기록](../progress/2026-11-13_progress.md). 아래는 당시 이력이며 실제 게시 상태는 마감 영수증을 따른다.

[현재 맥락](CURRENT_SESSION_CONTEXT.md) · [시작 프롬프트](NEXT_SESSION_START_PROMPT.md) · [11/12 마감](../progress/2026-11-12_progress.md). 아래 재개점은 이전 이력이다.

## 현재 위치 — 11/8 실습·필기 마감

14장 방전과37-2 입력 정착 관측을 마쳤고 사용자 위임으로 Notion37-2 필기를 완성했다. 이해 완료와 구분하며 다음은 C2 제외 근사/포함 모델 → VADC 전류식 하나부터 복습이다. [11/8 기록](../progress/2026-11-08_progress.md) · [현재 맥락](CURRENT_SESSION_CONTEXT.md) · [시작 프롬프트](NEXT_SESSION_START_PROMPT.md).

11/9·10휴무·기존MVP판정·실물전원분리·NotebookLM별도 유지. 아래 CAD 재개점은 이전 이력이다.

## 현재 위치 — 11/6 CAD 완료·11/7 마감

Shield 전압2채널·공통 제어는40부품+PWR_FLAG2개로 연결 대조/ERC0/0까지 완료했다. MVP 도면의 실제 부품 표기·K2 핀 대응을 갱신했고 기능 연결/ERC0/0을 보존했다. **다음은 수면 후11/7 수집·필터 표 → 포트·전원 조건표**다. 기본 구조를 유지하고 필요한 회로 변경을 정한 뒤 기구/풋프린트/PCB로 진행한다.

자료39-3 / 필기 보고36-19 / ADC 구현·정확도·보호 실측은 별도다. 실물 전원 분리·MVP PARTIAL/OPEN·11/9·10휴무·NotebookLM 별도를 유지한다.

[마감·게시 근거](../progress/2026-11-07_progress.md) · [현재 인수인계](CURRENT_SESSION_CONTEXT.md) · [다음 시작 프롬프트](NEXT_SESSION_START_PROMPT.md).

## 이전 재개점 — 2026-10-28 설계 문서 마감

[전류22](../../09_Electrical_Design/22_Current_Channel_Verification_Spec_2026-10-27_ko.md)·[온도23](../../09_Electrical_Design/23_Temperature_Channel_Verification_Spec_2026-10-27_ko.md) 시험 설계 v0.1을 작성했다. 입력계·센서 단독·전체계의 정확도 범위와 미결을 구분한다. 실제 측정은 NOT_RUN이며 센서 단독 상세 실행 명세도 남았다.

다음은 **NTC 여기 전원/ADC 기준·무전원 보호의 남은 선택 → 전압2채널 설계**다. [현재 인수인계](CURRENT_SESSION_CONTEXT.md), [다음 프롬프트](NEXT_SESSION_START_PROMPT.md), [10/28 마감](../progress/2026-10-28_progress.md)을 따른다. 학습3-1 반복이나 AI 구현을 자동 시작하지 않는다. CAD·MCU·실물 변경 없음, 기존 MVP 인수 경계 유지. 아래 다음 작업은 당시 이력이다.

## 직전 세션 마감 — 2026-10-23 전원 조정

전원 재설정 뒤 보드연결5.02V·최종중량3.25kg, 새153초/16동작에서 지연성 DISARM0건을 관측했다. 원인 인과/전체MVP는미확정이며 다음은 통신 미결·잔여 인수 대조다. [오늘 최신 기록](../progress/2026-10-23_progress.md#전원-재설정중량-정정-후-최종-마감), [현재 인수인계](CURRENT_SESSION_CONTEXT.md), [다음 프롬프트](NEXT_SESSION_START_PROMPT.md)를 따른다. 정리는 문서·진행상황·Git·Calendar·Notion 전체다. 전원 분리는 미보고이며 실제 게시 결과는 최신 기록/영수증을 따른다.

## 이전 준비 기록 — 2026-10-22

10/22 사용자 보고로 온도센서 2개·전류센서 2개·GM-1312·UT210E 구매 완료. 수령·주문 SKU·구성·최종 납기는 미확인이다. 모터별 전류/케이스 온도 각 2채널을 우선하며, 외부 계측과 후속 ADC 연속 모니터링을 구분한다. 오늘 새 실측·펌웨어 변경은 없다. [최신 기록](../progress/2026-10-22_progress.md)과 [현재 인수인계](CURRENT_SESSION_CONTEXT.md)를 따른다. 다음은 수령 상태와 모델/구성 확인·계측 준비다.

## 이전 실물 마감 — 2026-10-21

10/21 공중 목표 거리5·10·15cm의 단일 회차 실측을 마감했다. 좌/우 실측은5cm=52/52mm, 10cm=102/101~102mm, 15cm=151~152/151~152mm다. 10·15cm JSON에서 목표 도달→DISARMED·요청/PWM/CPS0·drop/err0과 정지 후 count 유지를 확인했다. 20cm는 사용자 요청으로 미실시다. 현재 k=1687/19500mm/count와 출력/gain을 유지한다. 반복 정밀도·지상 차체 거리/직진성·외부 온도·전체 MVP 수용은 미완료다. 10/20 공중 UART 단절/timeout 정지·복구 기능 근거는 보존하며, 이번 거리 변경 후 실행 이미지 신원/변경 영향은 별도로 연결한다. [오늘 기록](../progress/2026-10-21_progress.md)과 [현재 인수인계](CURRENT_SESSION_CONTEXT.md)를 따른다. 다음은 현재 source/증거 기준점과 변경 영향 정리, GM-1312 수령/프로브·외부 온도 준비이며 지상1m는 선행 조건 충족 후다.20cm 재안내·완료 시험의 무근거 반복은 하지 않는다. 종료 전원 분리는 미보고다.

[프로젝트 파일 관리 기준](PROJECT_FILE_MANAGEMENT_ko.md)에 소스·원본·학습 모델·생성 산출물의 위치, 과거 보관본 링크 탐색표와 남은 정리 항목을 모았다.

## How To Use

새 대화창에서는 작은 현재상태 문서에서 시작한다.

1. [`CURRENT_SESSION_CONTEXT.md`](CURRENT_SESSION_CONTEXT.md)
2. [`../progress/README.md`](../progress/README.md)와 최신 progress 1개
3. 현재 gate에 직접 필요한 plan/report/source 1개

`PROJECT_MEMORY.md`, 이 전체 index, 과거 handoff/progress와 architecture tree는 현재 문서로
해결되지 않는 사실이나 충돌이 있을 때만 읽는다. 복사용 프롬프트는
[`NEXT_SESSION_START_PROMPT.md`](NEXT_SESSION_START_PROMPT.md)다.
세션과 외부 대화 아카이브 운용은 [`CODEX_CONTEXT_WORKFLOW.md`](CODEX_CONTEXT_WORKFLOW.md)를 따른다.

ChatGPT Pro에서 Plus로 전환할 때만 [`2026-07-29_codex_plus_transition_handoff.md`](2026-07-29_codex_plus_transition_handoff.md)를 사용한다. 일반 프로젝트 세션의 필수 읽기 문서에는 포함하지 않는다.

## Current Continuation Sources

| Date | File | Use |
| --- | --- | --- |
| Current | [현재 작업 현황](CURRENT_SESSION_CONTEXT.md) | RevA.3 주문 확인, 입고 추적과 기존 보드 7채널 벤치 재개점. |
| 2026-10-17 | [최신 진행 기록](../progress/2026-10-17_progress.md) / [보고서37](../verification/37_Zero_Only_ACS_Bench_Closeout_2026-10-17_ko.md) | AC-S01~08 선택 zero-only 마감·Git/Notion 최신화·미해결 관측 |
| 2026-10-16 | [진행 기록](../progress/2026-10-16_progress.md) / [보고서36](../verification/36_UART_Line_Cancel_Recovery_2026-10-16_ko.md) | UART 줄 취소·부분 CMD/ARM 실물 검증과 mode0 복원 이력 |
| 2026-10-15 | [실물 기록](../progress/2026-10-15_progress.md) / [보고서35](../verification/35_WiFi_Zero_Control_Fault_Recovery_2026-10-15_ko.md) | zero-only 정지·리셋·S0·두 연결·UART 단절 기능과 AC-S 미완료 조건 |
| 2026-10-13 | [이전 진행 기록](../progress/2026-10-13_progress.md) | zero-only 관측과 증거 한계·교과서·Git 정리 |
| 2026-10-11 | [당시 구현·문서 마감 기록](../progress/2026-10-11_progress.md) / [ARM/CMD 초기 계약](../plans/2026-10-10_WiFi_ARM_CMD_Control_Contract_ko.md) | 기초 모듈·사용자 빌드와 아직 미연결인 실행 경로, 안내 문서 상태 대조·증거 보존 절차 |
| Current | [`CODEX_CONTEXT_WORKFLOW.md`](CODEX_CONTEXT_WORKFLOW.md) | 작은 컨텍스트, bench 한 단계 진행, closeout와 D: archive lookup 규칙 |
| 2026-10-10 | [W5 마감 기록](../progress/2026-10-10_progress.md) / [W5 보고서34](../verification/34_W5_PING_DISARM_WebSocket_and_Response_Matching_2026-10-10_ko.md) | 실제 요청/결과·버튼·거부·timeout/재접속, JS57·C21과 증거 경계 |
| 2026-10-08 | [W4 마감 기록](../progress/2026-10-08_progress.md) / [W4 보고서33](../verification/33_W4_STM_UART_WebSocket_and_Startup_Status_2026-10-08_ko.md) | 실제 TEL·WS·부팅 상태·리셋 err 근거와 당시 W5 시작점 |
| 2026-10-06 | [학습·준비 기록](../progress/2026-10-06_progress.md) / [W4 재개 계획](../plans/2026-10-06_ESP32_WiFi_Learning_and_Integration_Plan_ko.md) | 예제 완료 범위, 기존 TEL/타이밍 대조, 모의 제안과 실제 UART 연동 순서 |
| 2026-10-01 | [최신 마감 기록](../progress/2026-10-01_progress.md) / [report32](../verification/32_Single_Motor_Run_DISARM_S0_and_Encoder_Evidence_2026-09-30_ko.md) | 단일 모터 증거·계측 한계·PCB 검토 의견 |
| 2026-09-30 | [문서 작업 기록](../progress/2026-09-30_progress.md) / [공통 작성 형식](../progress/README.md#공통-템플릿) | 문서 개편 4단계 마감, 과거 본문 보존과 새 진행 기록 형식 |
| 2026-09-29 | [모터 시험·문서 기록](../progress/2026-09-29_progress.md) / [다음 계획](../plans/2026-09-29_Next_Session_M1_Direction_and_Bench_Closeout_ko.md) | 단일 모터 교차시험·DIR 보정·B 양방향 완료와 남은 방향/통신 관측 |
| 2026-09-28~29 | [report31](../verification/31_Single_Motor_Pulse_Cross_Test_and_Right_DIR_Correction_2026-09-29_ko.md) | 원본12개·실제 회전·timeout·오류 카운터와 증거 경계 |
| 2026-09-27 / 이력 | [당시 진행 기록](../progress/2026-09-27_progress.md) / [M1 코드 안내](../plans/2026-09-27_M1_One_Shot_Console_Code_Guide_ko.md) | 당시 입력 WIP. 완성과 실제 구동은9/28~29 기록을 따름 |
| 2026-09-27 | [검사 마감 report 30](../verification/30_Actual_Encoder_and_Power_Bench_Closeout_2026-09-27_ko.md) | 실제 엔코더·warm reset·전압·배터리·S1 순간 CPS 결과 |
| 2026-09-23 | [이전 진행 기록](../progress/2026-09-23_progress.md) / [report 28](../verification/28_Encoder_Conditioning_Assembly_and_Electrical_Check_Report_2026-09-23_ko.md) | 1kΩ+15kΩ 네 채널 납땜/전기 검사 PASS, 두 +5.05V; 실제 엔코더 전압/수동 회전 다음 |
| 2026-09-23 | [report 27](../verification/27_T_ESTOP_005A_Motor_Disconnected_Rail_and_Safe_Restore_Report_2026-09-23_ko.md) | 9/22 재개 T005A run01~06·버튼 정정·default-off 복구 증거; 전체 PARTIAL |
| 2026-09-22 / historical plan | [당시 휴식 후 작업 계획](../plans/2026-09-22_Next_Session_Power_Path_and_T_ESTOP_005A_Plan_ko.md) | 당시 T005A 진입 계획. 현재 시작점은 위 최신 기록으로 대체 |
| 2026-09-22 | [이전 진행 기록](../progress/2026-09-22_progress.md) / [report 26](../verification/26_T_ESTOP_004_Conditioned_PWM_Latch_Reset_and_Safe_Restore_Test_Report_2026-09-22_ko.md) | T004 firmware/PWM PASS와 safe restore 이력 |
| 2026-09-19 | [이전 진행 기록](../progress/2026-09-19_progress.md) | 측정 배선·무전원 검사·마감 사용자 보고 PASS; 다음은 T004 BUILD-01 사용자 빌드 |
| 2026-09-19 / current bench record | [납땜 체크리스트](../plans/2026-09-16_UART_Debug_IMU_Soldering_Sequence_ko.md) | 현재 CTRL/ENC 3핀 두 개 배정과 9/17~19 검사 지점·결과; 전원 인가·T004 미실행 |
| 2026-09-11 / drawing history | [UART·측정 헤더 계획](../plans/2026-09-11_UART_Debug_Header_and_T004_Continuation_Plan_ko.md) | 날짜별 도면 검토와 후속 배선 기록; 최신 PDF 재출력 완료는 미확인 |
| 2026-09-10 | [`../progress/2026-09-10_progress.md`](../progress/2026-09-10_progress.md) | Firmware baseline: scheduler 교정 완료, hook-0 30/30; T004-only 1U 소스와 미보고 build/flash/runtime 경계 |
| 2026-09-09 | [`../progress/2026-09-09_progress.md`](../progress/2026-09-09_progress.md) | Historical initial pause; scheduler 교정과 후속 기준선은 9/10 기록으로 대체됨 |
| 2026-09-08 / current runtime procedure | [`../plans/2026-09-08_T_ESTOP_004_Firmware_PWM_Integration_Runbook_ko.md`](../plans/2026-09-08_T_ESTOP_004_Firmware_PWM_Integration_Runbook_ko.md) | Scheduler 교정 완료; same-boot P-03/P-04B coordinator, Saleae oracle와 safe restore 절차 |
| 2026-09-08 | [`../progress/2026-09-08_progress.md`](../progress/2026-09-08_progress.md) | Previous hardware result baseline: wire-open, XL4015 #1/#2 power와 conditioned sense 기능 subset PASS; T004 NOT RUN |
| 2026-09-08 | [report 25](../verification/25_XL4015_Logic_Power_and_Physical_EStop_Conditioned_Sense_Test_Report_2026-09-08_ko.md) | **Previous powered evidence**: bounded logic-power/conditioned-sense result와 미완료 evidence |
| 2026-09-07 | [`2026-09-07_session_recovery_handoff.md`](2026-09-07_session_recovery_handoff.md) | Recovery checkpoint: 중단된 문서/Git 작업 복원과 9/8 결과로 이어지는 기준 |
| 2026-09-07 | [`../progress/2026-09-07_progress.md`](../progress/2026-09-07_progress.md) | 문서 상태·artifact hash 정정과 host/static 29/29 재확인; 새 hardware evidence 없음 |
| 2026-09-05 | [`../plans/2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md`](../plans/2026-09-05_Physical_EStop_Remaining_Bench_Gates_ko.md) | Historical predecessor: Gates 1~4 baseline; Gate 5 moved to the 2026-09-08 T-ESTOP-004 runbook |
| 2026-09-05 | [`../progress/2026-09-05_progress.md`](../progress/2026-09-05_progress.md) | Previous control-only baseline: RevC/6P/K1 assembly, K2 polarity correction and 12.24 V subset |
| 2026-09-05 | [`../verification/24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md`](../verification/24_Physical_EStop_RevC_Assembly_and_Control_Path_Bench_Test_Report_2026-09-05_ko.md) | Previous control-only Physical E-stop evidence and full-gate exclusions |
| 2026-09-03 | [`../plans/2026-09-03_RevC_Unpowered_Photo_Hole_DMM_Inspection_Plan_ko.md`](../plans/2026-09-03_RevC_Unpowered_Photo_Hole_DMM_Inspection_Plan_ko.md) | Historical RevC local unpowered runbook; K2 bottom-view erratum added |
| 2026-09-03 | [`../progress/2026-09-03_progress.md`](../progress/2026-09-03_progress.md) | Historical partial-assembly rail/U1/K2 unpowered checkpoint |
| 2026-09-01 | [`../progress/2026-09-01_progress.md`](../progress/2026-09-01_progress.md) | Previous RevC FINAL/PDF and partial-solder baseline; actual continuity/isolation remained OPEN |
| 2026-08-30 | [`../progress/2026-08-30_progress.md`](../progress/2026-08-30_progress.md) | **Previous continuation**: P-04B default-`0U` reset harness, current `29/29`과 ESP isolated build PASS; reset target runtime OPEN; crimp tool user-reported arrived/unverified, 6P unassembled |
| 2026-08-29 | [`../progress/2026-08-29_progress.md`](../progress/2026-08-29_progress.md) | **Previous firmware checkpoint**: P-04A COMPLETE, P-04B reason/command-age PARTIAL, historical `28/28`와 hook-0 isolated build PASS, reset/target reflash-runtime OPEN |
| 2026-08-29 | [`../verification/23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md`](../verification/23_P04B_Stop_Reason_and_Command_Age_Telemetry_Runtime_Test_Report_2026-08-29_ko.md) | **Current firmware evidence**: reason/age와 direct-PC7 active/latch UART subset 및 hook-0 isolated build; reset 및 target reflash/runtime 경계 |
| 2026-08-29 | [`../verification/22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md`](../verification/22_P04A_Applied_PWM_Telemetry_Target_Runtime_Test_Report_2026-08-29_ko.md) | **Previous firmware baseline**: positive symmetric/zero-state applied-output telemetry와 measured-output boundary |
| 2026-08-28 | [`../progress/2026-08-28_progress.md`](../progress/2026-08-28_progress.md) | Historical P-03/REQ-SAFE-004 runtime, incoming-screen and 6P/tooling checkpoint |
| 2026-08-28 | [`../verification/19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md`](../verification/19_Physical_EStop_Received_Component_Incoming_Precheck_2026-08-28_ko.md) | **Current incoming evidence**: received component-level unpowered PASS와 powered/integrated NOT PASS 경계 |
| 2026-08-27 | [`../progress/2026-08-27_progress.md`](../progress/2026-08-27_progress.md) | Historical P-02B~P-02C-2와 P-03A/P-03B source/static/full-build completion and partial-arrival transition |
| 2026-08-26 | [`../progress/2026-08-26_progress.md`](../progress/2026-08-26_progress.md) | Previous schedule baseline: P-01/P-02A completion, received-plate correction and evidence boundary |
| 2026-08-26 | [`../plans/2026-08-26_Pre_Arrival_Schedule_ko.md`](../plans/2026-08-26_Pre_Arrival_Schedule_ko.md) | Historical dated schedule: P-01~P-09 milestones and buffers |
| 2026-08-25 | [`../progress/2026-08-25_progress.md`](../progress/2026-08-25_progress.md) | Current scope baseline: final remaining-work audit, evidence boundary and `005A/005B` split |
| 2026-08-25 | [`../plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md`](../plans/2026-08-25_Final_MVP_Remaining_Work_and_Pre_Arrival_Plan_ko.md) | **Authoritative scope/sequence**: final critical path, pre-arrival `P-01~P-09`, post-arrival gates and stop rules |
| 2026-08-24 | [`../progress/2026-08-24_progress.md`](../progress/2026-08-24_progress.md) | Historical direct-PC7 runtime, F1/K2 incoming precheck and initial `FM-ESTOP-014` finding |
| 2026-08-24 | [`../verification/18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md`](../verification/18_Physical_EStop_PC7_Direct_Runtime_and_Component_Incoming_Precheck_2026-08-24_ko.md) | Historical direct-PC7 firmware/runtime and F1/K2/resistor unpowered subset; 전체 Physical E-stop은 NOT PASS |
| 2026-08-18 | [`2026-08-18_k1_order_and_physical_estop_continuation_ko.md`](2026-08-18_k1_order_and_physical_estop_continuation_ko.md) | Historical K1 order/F1 planning handoff; 2026-08-25 progress/plan이 supersede |
| 2026-08-18 | [`../progress/2026-08-18_progress.md`](../progress/2026-08-18_progress.md) | Historical MG540 vendor data, final perfboard 19 kHz/safe restore, K1 catalog numerical PASS와 주문 |
| 2026-08-18 | [`../verification/17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md`](../verification/17_Final_Perfboard_Active_DIR_PWM_and_Safe_Restore_Test_Report_2026-08-18_ko.md) | Final perfboard MDD10A-input active DIR/PWM, direction margin, hook-0 all-LOW report |
| 2026-08-16 | [`../plans/2026-08-16_next_session_perfboard_active_dir_pwm_plan_ko.md`](../plans/2026-08-16_next_session_perfboard_active_dir_pwm_plan_ko.md) | Completed runbook: final perfboard active DIR/PWM 6-step, hook-`0U` restore와 all-LOW closeout |
| 2026-08-13 | [`2026-08-13_power_and_physical_estop_session_ko.md`](2026-08-13_power_and_physical_estop_session_ko.md) | Historical RevB/permanent `10 kΩ` pull-down, board power/back-power와 초기 Physical E-stop baseline; 2026-08-18 handoff가 supersede |
| 2026-08-13 | [`2026-08-13_motor_output_safety_and_perfboard_planning_session_ko.md`](2026-08-13_motor_output_safety_and_perfboard_planning_session_ko.md) | Completed historical runbook; required timeout/fault/reset scope PASS, optional perfboard work deferred |
| 2026-08-12 | [`../progress/2026-08-12_progress.md`](../progress/2026-08-12_progress.md) | UART Gate C와 motor-disconnected MCU low-level chapter PASS; external 10 kΩ 결정과 다음 power/E-stop gate |
| 2026-08-12 | [`../verification/16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md`](../verification/16_STM32_Timeout_Fault_And_Reset_Boot_Safety_Test_Report_2026-08-12_ko.md) | Timeout/fault/reset FAIL→10 kΩ PASS, raw hashes, evidence boundary와 final safe restore 정본 |
| 2026-08-12 | [`../verification/15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md`](../verification/15_UART_Gate_C_Invalid_Control_And_STM32_Command_Recovery_Test_Report_2026-08-12_ko.md) | T-BRIDGE-008A remaining response vectors, T-BRIDGE-008B 8-vector와 safe closeout 판정·evidence boundary |
| 2026-08-12 | [`2026-08-12_focused_uart_gate_c_session_plan_ko.md`](2026-08-12_focused_uart_gate_c_session_plan_ko.md) | Completed historical runbook; current 작업 지시로 사용하지 않음 |
| 2026-08-11 | [`../progress/2026-08-11_progress.md`](../progress/2026-08-11_progress.md) | Partial-frame-name까지 4개 T-BRIDGE-008A subvector PASS, all-hooks-`0U`/`15/15`/safe full-build/flash와 post-READY TEL 164 회귀; invalid terminator/control next |
| 2026-08-11 | [`../verification/14_ESP32_Partial_Frame_Name_ACK_Recovery_Test_Report_2026-08-11_ko.md`](../verification/14_ESP32_Partial_Frame_Name_ACK_Recovery_Test_Report_2026-08-11_ko.md) | T-BRIDGE-008A partial-frame-name rejection/recovery와 current safe closeout report |
| 2026-08-07 | [`../progress/2026-08-07_progress.md`](../progress/2026-08-07_progress.md) | Required-`seq` uint32-overflow까지 3개 T-BRIDGE-008A subvector PASS, all-hooks-`0U`/`15/15`/protocol recompile+relink `0/0`/safe flash와 READY 후 14.43 s/TEL 145 회귀; partial frame-name vector next |
| 2026-08-07 | [`../verification/13_ESP32_Required_Seq_Uint32_Overflow_ACK_Recovery_Test_Report_2026-08-07_ko.md`](../verification/13_ESP32_Required_Seq_Uint32_Overflow_ACK_Recovery_Test_Report_2026-08-07_ko.md) | T-BRIDGE-008A required-`seq` uint32-overflow rejection/recovery와 current safe restore report |
| 2026-08-07 | [`../verification/12_ESP32_Trailing_Comma_ACK_Recovery_Test_Report_2026-08-07_ko.md`](../verification/12_ESP32_Trailing_Comma_ACK_Recovery_Test_Report_2026-08-07_ko.md) | T-BRIDGE-008A trailing-comma rejection/recovery와 historical post-trailing safe full-build/artifact reproduction report |
| 2026-08-06 | [`2026-08-06_safe_uart_baseline_handoff.md`](2026-08-06_safe_uart_baseline_handoff.md) | Historical pre-partial-name checkpoint; 2026-08-11 progress/report가 current continuation |
| 2026-08-06 | [`../progress/2026-08-06_progress.md`](../progress/2026-08-06_progress.md) | Duplicate-seq subvector PASS (008A overall PARTIAL), all-hooks-`0U`/`15/15`/safe build와 session-observed flash verify, READY 후 14.42 s/TEL 150 회귀 및 provenance 한계 |
| 2026-08-06 | [`../verification/11_ESP32_Duplicate_Required_Seq_ACK_Recovery_Test_Report_2026-08-06_ko.md`](../verification/11_ESP32_Duplicate_Required_Seq_ACK_Recovery_Test_Report_2026-08-06_ko.md) | T-BRIDGE-008A duplicate required `seq` rejection/recovery subvector와 safe restore report |
| 2026-08-04 | [`2026-08-04_uart_runtime_and_active_disarm_handoff.md`](2026-08-04_uart_runtime_and_active_disarm_handoff.md) | Historical controlled-test checkpoint; current 작업 지시로 사용하지 않음 |
| 2026-08-04 | [`../progress/2026-08-04_progress.md`](../progress/2026-08-04_progress.md) | Historical Gate A/B, active DISARM과 wrong-ACK controlled-test progress |
| 2026-08-04 | [`../verification/10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md`](../verification/10_STM32_Active_DISARM_Shutdown_Latency_Test_Report_2026-08-04_ko.md) | UART RX end to PWM last-edge MCU-pin first baseline과 scope limit |
| 2026-08-03 | [`../verification/09_ESP32_STM32_UART_Response_Gated_Startup_Test_Report_2026-08-03_ko.md`](../verification/09_ESP32_STM32_UART_Response_Gated_Startup_Test_Report_2026-08-03_ko.md) | Gate A/B raw runtime 판정, wrong ACK type와 physical provenance gap |
| 2026-08-03 | [`2026-08-03_uart_response_gated_startup_implementation_handoff.md`](2026-08-03_uart_response_gated_startup_implementation_handoff.md) | Historical implementation checkpoint; current 작업 지시로 사용하지 않음 |
| 2026-08-03 | [`2026-08-03_uart_strict_parser_regression_handoff.md`](2026-08-03_uart_strict_parser_regression_handoff.md) | 구현 전 strict-parser 정상 시퀀스 PASS와 startup 문제를 남긴 역사 baseline; 현재 작업 지시로 사용하지 않음 |
| 2026-08-03 | [`../verification/08_ESP32_STM32_UART_Strict_Parser_Normal_Sequence_Test_Report_2026-08-03_ko.md`](../verification/08_ESP32_STM32_UART_Strict_Parser_Normal_Sequence_Test_Report_2026-08-03_ko.md) | PING/PONG부터 final DISARMED까지 current parser controlled-run 결과, 근거와 release 범위 제한 |
| 2026-08-03 | [`../progress/2026-08-03_progress.md`](../progress/2026-08-03_progress.md) | USART1 decode, dual PWM/direction timing PASS와 current UART normal-sequence PASS; 남은 startup/malformed·active safety gate |
| 2026-08-03 | [`../verification/07_STM32_Motor_Output_Waveform_and_Direction_Timing_Test_Report_2026-08-03_ko.md`](../verification/07_STM32_Motor_Output_Waveform_and_Direction_Timing_Test_Report_2026-08-03_ko.md) | Raw capture에 연결된 PWM/DIR 측정 보고서, 계측 범위와 안전 gate 판정 |
| 2026-07-31 | [`../progress/2026-07-31_progress.md`](../progress/2026-07-31_progress.md) | Strict UART parser fail-closed/recovery와 startup PING/desynchronization 한계 |
| 2026-07-30 | [`../progress/2026-07-30_progress.md`](../progress/2026-07-30_progress.md) | 50회전 `1560 counts/output rev` 확정과 signed CPS-to-mRPM self-test·dynamic log PASS; next physical sign/powered-noise/safety gates |
| 2026-07-29 | [`../progress/2026-07-29_progress.md`](../progress/2026-07-29_progress.md) | Dual encoder production TEL -> ESP32 CW/CCW PASS, direction regression와 active timeout/DISARM LED functional PASS; next physical sign/powered-noise/safety gates |
| 2026-07-29 | [`2026-07-29_codex_plus_transition_handoff.md`](2026-07-29_codex_plus_transition_handoff.md) | Pro 종료 후 Plus용 Codex 설정, 사용량 절약 규칙, smoke test와 rollback 절차 |
| 2026-07-28 | [`2026-07-28_kicad_reva_wiring_handoff.md`](2026-07-28_kicad_reva_wiring_handoff.md) | RevA wiring baseline, verified/TBD boundary, safety constraints and exact next work |
| 2026-07-28 | [`../progress/2026-07-28_progress.md`](../progress/2026-07-28_progress.md) | KiCad RevA functional wiring draft, dated ERC/PDF evidence and verified/TBD boundary |
| 2026-07-28 | [`../../09_Electrical_Design/README.md`](../../09_Electrical_Design/README.md) | Electrical source/evidence index and permanent-wiring release blockers |
| 2026-07-27 | [`../progress/2026-07-27_progress.md`](../progress/2026-07-27_progress.md) | TIM3/TIM5 dual motor-off independent hand-count and next speed-module work |
| 2026-07-27 | [`../../02_Hardware_Validation/04_Encoder_Signal_Safety_Test.md`](../../02_Hardware_Validation/04_Encoder_Signal_Safety_Test.md) | Encoder pin map, conditioning, TIM3/TIM5 count evidence and powered-noise gate |
| 2026-07-26 | [`../progress/2026-07-26_progress.md`](../progress/2026-07-26_progress.md) | STM32/MDD10A static routing, direction-sequence open item와 MG540 TIM3 motor-power-off encoder 결과 |
| 2026-07-24 | [`../progress/2026-07-24_progress.md`](../progress/2026-07-24_progress.md) | 아크릴 3T 어댑터 플레이트 Rev A 제조 파일 검증, 업체 서버 업로드 차단 상태와 다음 주문 작업 |
| 2026-07-24 | [`../../08_Mechanical_Design/02_Adapter_Plate_RevA_Manufacturing_Preflight_ko.md`](../../08_Mechanical_Design/02_Adapter_Plate_RevA_Manufacturing_Preflight_ko.md) | 주문 정본, 치수·벡터 검증 결과와 제작 전 확인 항목 |
| 2026-07-20 | [`2026-07-20_esp32_stm32_uart_bridge_closeout_handoff.md`](2026-07-20_esp32_stm32_uart_bridge_closeout_handoff.md) | ESP32 scripted command와 timeout-zero까지 PASS한 bridge closeout 및 MDD10A logic test 시작점 |

## Historical Handoff

| Date | File | Note |
| --- | --- | --- |
| 2026-07-14 | [`2026-07-14_esp32_stm32_uart_bridge_handoff.md`](2026-07-14_esp32_stm32_uart_bridge_handoff.md) | structured TEL parser 이전의 UART bridge handoff |
| 2026-06-22 | [`2026-06-22_tracked_mobile_robot_handoff.md`](2026-06-22_tracked_mobile_robot_handoff.md) | STM32CubeMX-first UART MVP 구현 전후 상태 |
| 2026-06-04 | [`2026-06-04_tracked_mobile_robot_handoff.md`](2026-06-04_tracked_mobile_robot_handoff.md) | 초기 프로젝트 상태, 현재와 다른 결정이 포함될 수 있음 |

## Rules For Future Handoff

- 새 handoff는 날짜 prefix를 붙인다: `YYYY-MM-DD_topic_handoff.md`.
- 최신 handoff는 이 README의 `Current Continuation Sources`에 추가한다.
- handoff에는 반드시 다음을 포함한다.
  - 현재 목표
  - 완료된 것
  - 다음 작업
  - 건드리면 안 되는 파일/결정
  - hardware wiring safety
  - evidence 위치
  - 첫 번째로 실행할 확인 명령
- 새 세션은 `git status --short Projects/Tracked_Mobile_Robot`를 먼저 실행한 뒤 작업한다.
