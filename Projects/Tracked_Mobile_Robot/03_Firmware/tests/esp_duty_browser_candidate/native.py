"""Build the PC-only bridge using the 46 UART owner and 44 saved STM32 source."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
sys.path.insert(0, str(TESTS))
from esp_duty_owner_candidate import prepare as owner
from duty_uart_candidate.check import change, FLAGS
from test_sensor_link_wifi import ESP, c_function


def build(w):
    src = ESP.read_text()
    assert '#define WS_PERIOD_MS 50U' in src
    assert '#define WIFI_COMMAND_MAX_FRAME_SIZE 128U' in src
    assert '#define WIFI_UART_PARTIAL_TEST_MODE 0U' in src
    control, tx = owner.control(src)
    ws = c_function(control, 'ws_receive')
    hello = 'if (frame.len == 5U && memcmp(payload, "HELLO", 5U) == 0) return ESP_OK;'
    wrapped = '''static esp_err_t pv_receive(httpd_req_t *,wifi_ws_session_t *,const uint8_t *,size_t);
''' + change(ws, hello, hello+'''
    if (frame.len>=3 && !memcmp(payload,"PV,",3))
        return pv_receive(req, session, payload, frame.len);''')
    control = change(control, ws, wrapped)
    esp = owner.native_esp(src, control, tx)
    # Publish while the same lock still protects acceptance/finish, including
    # the narrow interval between dp_begin() and the first UART write.
    fn = 'static void preview_finish_locked(void)\n{'
    esp = change(esp, fn, '#include "preview_wire.inc"\n'+fn+'\n    pv_publish_locked();')
    anchor = '    xSemaphoreGive(s_stm_lock);\n    dp_step(wifi_control_now(), permitted);'
    esp = change(esp, anchor, '    pv_publish_locked();\n'+anchor)
    esp = change(esp, '#include "pc_owner.inc"', '#include "pc_web.inc"')
    esp = change(esp, '#include "pc_platform.inc"',
                 (owner.HERE/'pc_platform.inc').read_text()
                 .replace('cutoff, revoked_at, stop_at, injected, normal_frames',
                          'revoked_at, stop_at, normal_frames')
                 .replace('static bool after_commit;', ''))
    (w/'esp.c').write_text(esp)
    (w/'stm.c').write_text(owner.native_stm(w))
    subprocess.run(FLAGS+['-D'+owner.MODE+'=1','-I.', '-I'+str(HERE), '-I'+str(owner.HERE),
                          '-I'+str(ESP.parent), 'esp.c','stm.c','core/Src/duty_trial.c',
                          *sorted(ESP.parent.glob('wifi_control_*.c')), '-o','pair'],
                   cwd=w,check=True,timeout=20)
