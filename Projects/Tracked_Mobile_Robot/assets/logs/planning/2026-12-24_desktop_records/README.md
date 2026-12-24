# 2026-12-24 · 바탕화면에서 옮긴 로봇 기록

기록 66개를 확인했다. 27개는 새로 보관하고 39개는 프로젝트에 있던 동일한 원본을 유지했다. 바탕화면 사본은 파일 크기와 SHA-256, 바이트 일치를 대조한 뒤 휴지통으로 이동했다. 이번 작업에서 새 구동이나 측정은 없었다.

[보관 목록 63개](index.csv)에는 원래 파일명, 분류, 프로젝트 루트 기준 경로, 바탕화면의 최종 수정 시각(KST), 크기와 SHA-256이 있다. 개인 정보가 포함될 수 있는 견적 자료 2개와 입고 증빙 사진 1개는 이 목록에서 제외했다. 이 노트북의 전체 목록은 이 폴더 아래 `raw/index-local.csv`다.

## 모니터와 브라우저 기록

| 구간 | 재생 화면 | CSV | 당시 판정 |
|---|---|---|---|
| C-45 두 번째 기동 | [HTML](../../pcb_design/2026-12-22_first_board/imu_c45/run2/exports/C46_C45_run2.html) | [434행](../../pcb_design/2026-12-22_first_board/imu_c45/run2/exports/C46_C45_run2.csv) | [IMU](../../pcb_design/2026-12-22_first_board/imu_c45/README.md) |
| C-46 통합 모니터 | [HTML](../../pcb_design/2026-12-22_first_board/monitor_c46/exports/C46_20261224_1308.html) | [1,708행](../../pcb_design/2026-12-22_first_board/monitor_c46/exports/C46_20261224_1308.csv) · [자이로](../../pcb_design/2026-12-22_first_board/monitor_c46/exports/C46_20261224_1308_gyro.csv) | [센서 통합](../../pcb_design/2026-12-22_first_board/monitor_c46/README.md) |
| C-47 설치 직후 | [HTML](../../pcb_design/2026-12-22_first_board/history_c47/install/exports/C47_20261224_1331.html) | [1,193행](../../pcb_design/2026-12-22_first_board/history_c47/install/exports/C47_20261224_1331.csv) · [자이로](../../pcb_design/2026-12-22_first_board/history_c47/install/exports/C47_20261224_1331_gyro.csv) | [자동 중단](../../pcb_design/2026-12-22_first_board/history_c47/README.md) |
| C-47 동시 기동 | [HTML](../../pcb_design/2026-12-22_first_board/history_c47/cold/exports/C47_20261224_1336.html) | [328행](../../pcb_design/2026-12-22_first_board/history_c47/cold/exports/C47_20261224_1336.csv) · [자이로](../../pcb_design/2026-12-22_first_board/history_c47/cold/exports/C47_20261224_1336_gyro.csv) | [수동 중단](../../pcb_design/2026-12-22_first_board/history_c47/README.md) |
| C-48 설치 후 | [기존 HTML](../../pcb_design/2026-12-22_first_board/air_drive_c48/monitor.html) | [436행](../../pcb_design/2026-12-22_first_board/air_drive_c48/exports/sensor-c46.csv) | [저전압 준비 잠금](../../pcb_design/2026-12-22_first_board/air_drive_c48/README.md) |

다섯 CSV의 수신 시각·순번·보드 시각을 해당 HTML 데이터와 행별로 대조했다. `sensor-c46.csv`는 14시 11분 59초부터 14시 12분 42초까지 C-48 자료와 일치한다. 내보낸 파일은 당시 화면의 사본이다. 코드와 판정은 회차별 원본 자료와 함께 확인한다.

C-47 JSON은 [1건](../../pcb_design/2026-12-22_first_board/history_c47/install/exports/TMR_C47_1798086795207.json) → [2건](../../pcb_design/2026-12-22_first_board/history_c47/install/exports/TMR_C47_1798086804776.json) → [3건](../../pcb_design/2026-12-22_first_board/history_c47/install/history.json) → [4건](../../pcb_design/2026-12-22_first_board/history_c47/cold/history.json)으로 누적됐다. 앞의 파일들이 마지막 파일의 해당 구간과 일치한다. 시험 횟수는 총 4회다.

## 12월 21일 회전 JSON 28개

| 조건 | 회차별 보관 위치 | 수량 |
|---|---|---:|
| 공중 | [163](../../sensor_design/2026-12-21_sensor_link_163/) · [164](../../sensor_design/2026-12-21_sensor_link_164/) · [166](../../sensor_design/2026-12-21_sensor_link_166/) · [171](../../sensor_design/2026-12-21_sensor_link_171/) | 21 |
| 카펫 | [167](../../sensor_design/2026-12-21_sensor_link_167/) · [172](../../sensor_design/2026-12-21_sensor_link_172/) · [177](../../sensor_design/2026-12-21_sensor_link_177/) | 5 |
| 대리석 | [173](../../sensor_design/2026-12-21_sensor_link_173/) | 2 |

28개 모두 기존 회차별 파일과 Git 원본에 일치한다. [지면 7건 비교](../../sensor_design/2026-12-21_sensor_link_178/README.md) · [앞서 보관한 주행 기록 44개](../../sensor_design/2026-12-21_drive_records/README.md)

## 하드웨어와 촬영 원본

- 사진 11개, 영상 4개, 전송 ZIP 2개, 설계 검토 문서 1개, 장바구니 1개, 견적 PDF 3개를 확인했다. ZIP 두 개의 내부 사진·영상도 각각 개별 원본과 일치했다.
- [142](../../sensor_design/2026-12-21_sensor_link_142/README.md)·[143](../../sensor_design/2026-12-21_sensor_link_143/README.md)·[167](../../sensor_design/2026-12-21_sensor_link_167/README.md)의 영상은 각 회차의 로컬 전용 `raw/`에 있다. 167의 IMG_0454와 IMG_0455는 사용자가 알려 준 촬영 순서를 따른다. 영상을 추가 분석하지 않았다.
- 새 하드웨어 사진과 전송 ZIP 및 비공개 증빙은 이 폴더의 `raw/` 아래 날짜별로 보관했다. 전체 66개 중 Git에 들어 있는 파일은 50개이며 16개는 로컬 전용이다. 다른 컴퓨터에서는 로컬 원본을 별도로 복사해야 한다.
