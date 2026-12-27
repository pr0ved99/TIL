# Shield 검사·계산 보고서 안내

**12/28 · [검증 68](../../../../docs/verification/68_RevA3_ADC_C88_2026-12-28_ko.md)**　설계·제조 보고서의 입력 12건과 제조 ZIP 및 내부 9개 파일의 해시가 일치했다. 기본 exports PDF 13개가 열렸다. CAD 변경이 없어 재출력하지 않았다. [실측 원시값](../../../../assets/logs/pcb_design/2026-12-22_first_board/adc_raw_c78/result/review.html)은 1호의 정지 조건에 한정된다.

**12/27 · [검증 67](../../../../docs/verification/67_RevA3_C69_2026-12-27_ko.md)**　설계 원본 8개를 포함한 입력 12개와 제조 ZIP·내부 9개 파일의 SHA-256을 대조했다. 기본 exports PDF 13개가 모두 열렸다. [차체 연결도](../exports/RevA3_K1_preflight.html#mount)만 갱신했다.

**12/24 대조**　설계 원본 8개, 제조 ZIP과 내부 9개 파일의 SHA-256이 기존 보고서와 일치했다. 기본 exports PDF 13개의 열림을 확인했다. [장착 후 실측](../../../../docs/verification/65_RevA3_C49_2026-12-24_ko.md)은 차체 배선과 펌웨어에 관한 기록이다. 이번에 CAD와 제조 원본은 변경하지 않았다.

**12/23 확인**　설계 보고서의 원본 8개와 제조 ZIP 및 내부 9개 파일의 SHA-256을 대조했다. [1호의 실제 측정 결과](../../../../docs/verification/60_RevA3_Board1_C31_2026-12-23_ko.md)는 아래 설계·제조 검사와 별도로 관리한다.

**12/14 수령**　RevA.3 미실장 PCB 5장. 외관 이상 없음, 외곽 약 70 × 57 mm 관측. 1호 식별과 접점별 검사 결과는 [입고 시험표](../../../../docs/verification/51_RevA3_First_Board_Inspection_ko.md)에서 관리한다. 설계·제조 검토와 실물 합격 판정은 구분한다.

**12/08 발주 상태.** RevA.3 미실장 PCB 5장은 주문 완료다. 아래 검사 보고서는 당시 제조 데이터 검토 결과다. [12/08 발주 기록](../../../../docs/progress/2026-12-08_progress.md)

**12/03 제조업체 대조.** JLCPCB 뷰어의 147개 홀 중심과 제조 드릴 좌표를 일대일로 대조했다. [12/03 마감 기록](../../../../docs/progress/2026-12-03_progress.md)

## 2026-12-01 쉴드 회로도와 PCB 검사

| 파일 | 적용 범위 |
| --- | --- |
| [fabrication_cam.json](fabrication_cam.json) | 제조 ZIP의 파일별 SHA-256, 외곽 70.00 × 57.50 mm, 왼쪽 GND 이격 0.5005 mm, KiCad 원본과 147개 홀 대조. [양면 그림](../exports/TMR_Monitor_Shield_RevA_fabrication_review.pdf) |
| [netlist.xml](netlist.xml) | 43부품, 전체 93개 네트 중 활성 26개. 센서 회로와 J9·J10·C9 포함 |
| [erc.json](erc.json) | 현재 회로도 오류0/경고0, 기존 무시 규칙4개 유지 |
| [drc_unrouted.json](drc_unrouted.json) | 회로 부품 43개와 기구 홀 3개. 배치·배선 위반 0건, 회로도 대조 오류 0건, 미배선 0건 |
| [design_review.json](design_review.json) | 회로도·BOM·풋프린트·헤더 및 기구 홀 대조. 활성 26개 네트의 107개 패드 전부에 대한 구리 연결, 네트별 층별 길이·비아 수, 프로젝트 규칙 검사와 원본 해시 |
| [design_parts.json](design_parts.json) | schema v2: 현재 43부품의 식별/값/풋프린트/핀-net 목록. 예전22부품의 배치 좌표표를 대체 |

쉴드 프로젝트 폴더에서 Ubuntu의 `/usr/bin/python3 check_design.py` 또는 Windows의 KiCad 번들 Python으로 다시 검사할 수 있다. 12/01에 KiCad 10.0.8로 검사했다. 11/7 검토본에서 C7을 220 nF로 바꾸고 J7·J8, C1~C8, R7~R16의 풋프린트를 변경했다. C1~C8과 R7~R16에는 제조사·품번·데이터시트도 기록했다. 기존 연결과 12/01 CAN 핀 계약을 합쳐 대조하고 43행 BOM을 확인했다. [검사 스크립트](../check_design.py) · [11/22 당시 검사](../../../../docs/progress/2026-11-22_progress.md#프로젝트-자료-점검)

11/28 당시 [58개 패드 쌍의 측정표](functional_placement_paths.csv)에서 `copper_path_mm`는 패드 중심 사이의 배선 중심선 길이이며 층 전환의 수직 길이를 제외한다. 접지면으로 이어져 이 열이 비는 경우 `bottom_ground_grid_mm`에 B.Cu 구리 위에서 계산한 0.0625 mm 격자 최단 경로가 있다. `straight_line_mm`는 패드 중심 사이 직선거리다. 실제 전류 분포와 ADC 오차는 시제품에서 확인한다.

## 당시 조건을 보존하는 계산·템플릿 자료

| 파일 | 해석 기준 |
| --- | --- |
| [current_circuit_walkthrough.json](current_circuit_walkthrough.json) | 10/23의 전류·NTC 초기22부품 설명/계산. 전체 최신 연결 목록은 위 netlist 사용 |
| [current_adc_acquisition.json](current_adc_acquisition.json) | 전류 채널 취득 시간의 명목 비교 계산. 실제 ADC 설정/성능 검증 아님 |
| [current_sampling_cadence_review.json](current_sampling_cadence_review.json) | 10/25의 DC 시험 수집률 비교. 이후 2kHz/평균 A/B 비교는 학습21의40장과11/12 기록 참고 |
| [template_provenance.json](template_provenance.json) | 초기 Morpho 템플릿·22풋프린트 배치의 출처. 40부품 PCB 구현 근거 아님 |

[전체 자료 감사](../../../../assets/logs/pcb_design/2026-11-12_material_freshness_audit/README.md)에 교체 전 보고서를 보존했다. 현재 BOM 43행은 회로도와 일치한다. 회로 부품 43개와 기구 홀 3개를 배치했고, 활성 26개 네트의 모든 패드를 배선했다. 공통 GND의 31개 패드와 STM_3V3의 8개 패드도 각각 하나로 이어진다. J9 전원용 C9 추가 후 구리 선분은 213개, 관통 비아는 12개다. B.Cu의 GND 영역 1개와 장착 홀 금지 영역 3개는 별도로 센다. 다음은 제작 전 검토이며 보호 동작, ADC 성능과 기구 실측은 별도로 검증한다. [전체 배선 검토 PDF](../exports/TMR_Monitor_Shield_RevA_routing_review.pdf) · [BOM](../bom_candidates.csv)
