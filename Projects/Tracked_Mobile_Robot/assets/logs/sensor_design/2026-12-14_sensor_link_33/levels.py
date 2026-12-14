"""Offline values only. No network, command serialization or board changes."""
import csv
import sys
from sources import HERE

previous = HERE.parent / '2026-12-14_sensor_link_31'
sys.path.insert(0,str(previous))
from bridge import mapped

project = HERE.parents[3]
esp=project/'03_Firmware/esp32_wifi_link/main/wifi_link_main.c'
stm=project/'03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c'
assert 'forward:[100,0],reverse:[-100,0]' in esp.read_text()
assert "const vx=w?100:s?-100:0" in esp.read_text()
assert '#define CMD_OUTPUT_DUTY_CAP_PERMILLE       150U' in stm.read_text()
with (HERE/'levels.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['request_abs_mm_s','forward_L_permille','forward_R_permille',
                'reverse_L_permille','reverse_R_permille'])
    for v in range(1,101):
        l,r=mapped(v,0)
        a,b=mapped(-v,0)
        # Check signed left trim and integer truncation against the saved constants.
        assert r==v*150//100 and b==-r
        assert l==(r*960+500)//1000 and a==-((r*930+500)//1000)
        w.writerow([v,l,r,a,b])
