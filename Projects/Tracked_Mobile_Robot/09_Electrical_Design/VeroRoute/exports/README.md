# Rev C 만능기판 배선도

**[현재 배선도 열기 · A4 가로 3쪽](TMR_Perfboard_RevC_CURRENT.pdf)**

[12/13 VeroRoute 원본](../TMR_Perfboard_RevC_LiDAR_Power_UART_2026-12-13.vrt)에서 기판 양면을 출력했다. **JLIDAR 4번의 GND 점퍼는 JENC_1 1번에만 연결한다.** JDBG_UART 3번은 공통 GND를 쓰며 별도 직결선은 없다. [핀별 좌표와 실측 근거](../README.md)

| 쪽 | 보는 방향 | 별도 PDF |
| --- | --- | --- |
| 1 | 부품면 전체. JLIDAR는 왼쪽부터 1~5번 | [부품면 원본 출력](2026-12-13_TMR_Perfboard_RevC_LiDAR_Power_UART_component_side_reference.pdf) |
| 2 | 기판을 좌우로 뒤집은 납땜면 전체. 왼쪽부터 5~1번 | [납땜면 원본 출력](2026-12-13_TMR_Perfboard_RevC_LiDAR_Power_UART_solder_side_mirrored.pdf) |
| 3 | JLIDAR 전원과 UART 양 끝을 확대한 양면 대조도 | [12/11 핀별 상세](TMR_Perfboard_RevC_LiDAR_Power_UART_2026-12-11.pdf) |

좌표는 부품면 기준이다. 1~2쪽을 종이로 대조할 때는 A4 가로, 실제 크기 100%로 인쇄하고 눈금 10칸이 25.4 mm인지 확인한다. 2쪽은 이미 좌우 반전돼 있다. 3쪽은 확대도다. 12/11 파일 중 `power_jumpers`는 전원만 연결한 중간 기록이다.

## 대조 범위

- VRT에서 JLIDAR 1~4번의 Net 13·30·31·5를 반대편 핀과 대조했다. +5 V와 UART는 점퍼 표시 6곳을 확인했다. GND는 자동 점선이 생기던 두 표시를 없애고 두 핀을 잇는 Net 5 경로로 표현했다. Pad17~19는 유지했다. VeroRoute에서 다시 열었을 때 `Broken Nets`는 0개였고 다시 저장한 파일의 기판 격자도 일치했다. 5번은 미할당이다. IMU 전원도 양 끝이 Net 11이다.
- VeroRoute의 부품면 출력과 수평 반전 출력을 원래 크기로 합쳤다. 두 면에서 55개 열의 좌표가 좌우 대칭이고 이웃한 열 간격은 7.2 pt(2.54 mm)다. 3쪽은 기존 확대도와 같은 해상도로 렌더링해 일치함을 확인했다. 종이 출력은 미검증이다.
- JDBG_IMU 실물은 6핀(5번 미사용, 6번 GND)이고 VRT는 5핀이다. 점퍼 선은 연결 관계를 표시한다. 기판 밖 배선, 전선의 실제 굴곡과 기판 전체의 실물 일치 여부는 이번 점검 범위에 포함하지 않았다.

12/13 출력에 쓴 VRT의 SHA-256은 `9ae8cd47885808ed2662b0daa9031e9d83b4672fe8b95b88aa7e46ceb0238cfc`이다. 이후 배선이 바뀌면 날짜별 원본 출력은 보존하고 `TMR_Perfboard_RevC_CURRENT.pdf`와 이 표를 함께 갱신한다.
