# Power Bring-up Photos

[12/09 실물 사진](2026-12-09_ltc3780_module.jpg) · LTC3780 모듈의 각인과 단자 표기. 출력과 전류 제한은 별도 시험한다.

이 폴더는 3S LiPo, fuse, main switch, switched battery rail 검증 사진을 저장한다.

## Files

| File | Purpose |
| --- | --- |
| `2026-07-10_01_power_path_switch_off_0v.jpg` | No-load switched positive rail measured 0.00 V with main switch OFF |
| `2026-07-10_02_power_path_switch_on_12v49.jpg` | No-load switched positive rail measured 12.49 V with main switch ON |
| `2026-07-10_03_xl4015_01_input_12v34.jpg` | XL4015 #1 input measured 12.34 V from switched battery rail |
| `2026-07-10_04_xl4015_01_output_5v03.jpg` | XL4015 #1 output adjusted to 5.03 V with no load |
| `2026-07-10_05_xl4015_01_repower_output_5v03.jpg` | XL4015 #1 output rechecked at 5.03 V after switch OFF/ON |
| `2026-07-10_06_xl4015_02_input_12v15.jpg` | XL4015 #2 input measured 12.15 V from switched battery rail |
| `2026-07-10_07_xl4015_02_output_5v03.jpg` | XL4015 #2 output adjusted to 5.03 V with no load |
| `2026-07-10_08_xl4015_02_repower_output_5v03.jpg` | XL4015 #2 output rechecked at 5.03 V after switch OFF/ON |
| `2026-07-18_09_xl4015_02_096a_load_4v81.jpg` | XL4015 #2 at 0.96 A: USB-side 4.81 V; terminal 4.92 V recorded separately |
| `2026-07-18_10_xl4015_02_172a_load_4v64.jpg` | XL4015 #2 at 1.72 A: USB-side 4.64 V; terminal 4.84 V recorded separately |
| `2026-07-18_11_xl4015_01_1a_load_test.jpg` | XL4015 #1 nominal 1 A load setup; terminal voltage 4.93 V recorded separately |
| `2026-07-18_12_xl4015_01_2a_load_test.jpg` | XL4015 #1 nominal 2 A load setup; terminal voltage 4.88 V recorded separately |

## Linked Documents

- [`../../../02_Hardware_Validation/01_Power_Bringup_Checklist.md`](../../../02_Hardware_Validation/01_Power_Bringup_Checklist.md)
- [`../../../02_Hardware_Validation/02_Buck_Converter_Calibration_Log.md`](../../../02_Hardware_Validation/02_Buck_Converter_Calibration_Log.md)
