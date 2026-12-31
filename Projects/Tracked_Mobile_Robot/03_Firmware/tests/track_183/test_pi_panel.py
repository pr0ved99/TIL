"""Host checks for the manual PI panel patch. No hardware or network access."""
from pathlib import Path
import json
import subprocess

import pytest

from test_track183 import (boards, bridge, c25, driver, gate, old, profile, run,
                           speed_plan, test_wireless_history as wireless_history)
from wifi183 import crc, settings

FW = Path(__file__).resolve().parents[2]
SHARED = FW / "shared" / "track_control_config.h"
PANEL = FW / "esp32_wifi_link" / "main" / "ui" / "pi183.inc"
pytestmark = pytest.mark.skipif(not PANEL.exists() and "trk_pi_fields" not in SHARED.read_text(),
                                 reason="PI panel guide has not been entered in firmware yet")
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"


def pack(n, width):
    assert 0 <= n < 64**width
    return "".join(ALPHABET[(n >> (6*i)) & 63] for i in reversed(range(width)))


def wire(dirs="FR", kp=(100, 100), ki=(200, 200), ff=(150, 150), goals=(500, 500),
         limit=(1023, 1023), ms=250, seconds=0, launch=(150, 150), cap=(900, 900)):
    text = "WGI" + dirs
    for i, d in enumerate(dirs):
        text += "00000000" if d == "X" else (
            pack(launch[i] << 20 | cap[i] << 10 | ff[i], 5) + pack(kp[i] << 9 | ki[i], 3))
    text += pack(limit[0], 2) + pack(limit[1], 2) + pack(ms << 6 | seconds, 3)
    text += "".join(f"{v//10:03d}" if d != "X" else "000" for d, v in zip(dirs, goals))
    return text + crc(text)


def test_both_controllers(boards):
    v = wire(kp=(0, 0), ki=(0, 0), ff=(137, 149))
    result, pwm, writes, _ = run(boards, v, motion=(1, 2))
    assert result['reason'] == 'released'
    assert pwm[0][1:] == (150, -150) and pwm[-1][1:] == (137, -149)
    assert any("T183GIFRV3" in line and v in line for line in writes)
    assert max(map(len, writes)) < 128


def test_wireless_pi(boards, tmp_path):
    v = wire(kp=(80, 121), ki=(140, 300), ff=(1023, 180), limit=(30, 40))
    wireless_history(boards, tmp_path, v, (1, 2), [500, 500])
    path, = tmp_path.glob("trial-*.json")
    assert json.loads(path.read_text())["esp_result"]["requested"] == settings(v)


@pytest.mark.parametrize('bad', [
    wire(ms=99), wire(ms=501), wire(seconds=61), wire(limit=(1023, 18)),
    wire(limit=(901, 0)), wire(launch=(901, 2)), wire(cap=(500, 901)),
    wire(kp=(301, 0)), wire(ki=(0, 501)), wire(ff=(159, 901)),
    wire(ff=(120, 121), cap=(120, 120)), wire(goals=(8010, 500)),
    wire(goals=(90, 500)), wire(dirs="XX"),
    "WGP"+wire()[3:34], "WGIX"+wire()[4:34], wire()[:21]+"!"+wire()[22:34],
    wire()[:33]+"!", wire()[:34],  # broken CRC below
])
def test_reject(boards, bad):
    body = bad[:34]
    v = body + ("FFFF" if bad == wire()[:34] else crc(body))
    with pytest.raises(ValueError):
        settings(v)
    assert boards[1](870, 'BV,TX1_RUN,b=99,s=1,q=1,k=1,v='+v) == ['WS 0']
    assert boards[0].status[2:4] == ['0', '0']


@pytest.mark.parametrize('new', [
    wire(kp=(101, 100)), wire(ki=(200, 201)), wire(limit=(10, 10)),
    wire(ff=(151, 150)), wire(ms=255), wire(seconds=5), wire(dirs='RF'),
    speed_plan("I", (500, 500)), wire(goals=(500, 610)),
])
def test_frozen_during_run(boards, new):
    with pytest.raises(AssertionError, match="WS 0"):
        run(boards, wire(), motion=(1, 2), changes={1300: new})


def test_only_targets_change(boards):
    result, pwm, _, _ = run(boards, wire(), motion=(1, 2),
                            changes={1300: wire(goals=(510, 400))})
    assert result['reason'] == 'released' and pwm[-1][1] > 150


@pytest.mark.parametrize('step,why', [(5, 'speed'), (4, 'distance'), (0, 'feedback')])
def test_pi_stops(boards, step, why):
    _, pwm, _, row = run(boards, wire(), motion=(step,step), stop=3800)
    assert pwm and "reason="+why+"," in row


@pytest.mark.parametrize('fault', ['!','b','x','p','e','u','drop','expire','v'])
def test_pi_fault(boards, fault):
    _, pwm, _, _ = run(boards, wire(), motion=(1, 2), fault=fault)
    assert pwm and pwm[-1][0] < 1260


@pytest.mark.parametrize('dirs,motion,last', [('XR', (0,1), (0,-150)), ('FX', (1,0), (150,0))])
def test_idle_side(boards, dirs, motion, last):
    result, pwm, _, _ = run(boards, wire(dirs=dirs, kp=(0, 0), ki=(0, 0)), motion=motion)
    assert result['reason'] == 'released' and pwm[-1][1:] == last


@pytest.fixture(scope="module")
def calc(tmp_path_factory):
    root = tmp_path_factory.mktemp("pi_calc")
    src = (FW/"stm32_uart_mvp/Core/Src/track_controller.inc").read_text()
    # Extract just the two pure arithmetic functions, including the actual FF table.
    unit = """
#include "track_control_config.h"
static struct {track_control_plan_t plan; int integral[2];} trk;
static int ground_base_milli(int n) {
    switch (n) {
#define GROUND_SPEED(c, val) case c: return val;
#define GROUND_TIME(a,b,c)
#include "ground_pi.def"
    default: return -1;
    }
}
""" + src[src.index("static int trk_base_milli"):src.index("static const char *track_update_output")] + """
int main(int argc, char **argv) {
    if (argc!=2 || !trk_decode(argv[1], strlen(argv[1]), &trk.plan)) return 2;
    int l,r;
    unsigned dt;
    while(scanf("%d%d%u",&l,&r,&dt)==3) {
        int a=track_compute_duty_permille(0,l,dt), b=track_compute_duty_permille(1,r,dt);
        printf("%d %d %d %d\\n",a,b,trk.integral[0],trk.integral[1]);
    }
}
"""
    exe = root/"controller"
    subprocess.run(["cc", "-DTMR_TRACK183_ENABLED=1", "-std=c11", "-Wall", "-Werror", "-fsanitize=undefined",
                    "-fno-sanitize-recover=all", "-I", FW/"shared", "-x", "c",
                    "-o", exe, "-"], check=True, input=unit, text=True)

    def calculate(v, *rows):
        data = "".join(f"{l} {r} {dt}\n" for l,r,dt in rows)
        out = subprocess.check_output([exe,v], text=True, input=data)
        return [tuple(map(int, x.split())) for x in out.splitlines()]
    return calculate


def test_carpet_13(calc):
    rows = [(670,520,100), (160,200,100), (130,50,100)]
    old_plan = speed_plan("I", (500,500))
    ref = calc(old_plan, *rows)
    assert [p[:2] for p in ref] == [(70,88),(127,126),(137,145)]
    assert calc(wire(ff=(1023, 1023)), *rows) == ref
    assert calc(wire(), rows[0])[0][:2] == (130,148)


def test_pi_extremes(calc):
    v = wire(ff=(0,0), kp=(0,0), ki=(500,500), goals=(8000,8000), limit=(900,900))
    assert calc(v,(1,1,120))[0] == (480,480,479940000,479940000)
    v = wire(kp=(300,300), ki=(500,500), goals=(8000,8000), limit=(900,900))
    assert calc(v,(1,1,120))[0] == (900,900,0,0)
    v = wire(ki=(500,500), kp=(0,0), limit=(3,5))
    assert calc(v,(900,100,100))[0] == (147,155,-3000000,5000000)
    assert calc(wire(ff=(0,0)),(900,900,100))[0] == (0,0,0,0)
    assert calc(wire(goals=(400,500),kp=(0,0),ki=(500,500)),(1,1,120))[0][:2] == (162,160)


INIT = """el('mode').value='I';el('surface').value='G';el('boost').value=250;
axes(s=>{el('speed'+s).value=500;el('launch'+s).value=15});
el('dirs').children[3].click();el('piOpen').click();
el('piCpsL').value=670;el('piCpsR').value=520;piPreview();"""
MOCK = """<script>
window.sent=[];window.WebSocket=class{send(s){sent.push(s)}};
window.saved={};Object.defineProperty(window,'localStorage',{value:{
  setItem(k,v){saved[k]=v},getItem(k){return saved[k]}}});
</script>"""


def test_dialog(bridge, tmp_path):
    with c25.Chrome(tmp_path) as c:
        c.page(c25.invoke(bridge, "", "page").replace("<script>", MOCK+"<script>", 1))
        js=c.evaluate
        js(INIT)
        for width in [360, 768, 1280]:
            c.resize(width, 760)
            assert js("piBox.open && piBox.scrollWidth<=piBox.clientWidth && arm.disabled")
        assert js("axes(s=>el('piOut'+s).querySelector('b').textContent)")==['+7.0%','−8.8%']
        js("axes(s=>{el('piBase'+s).value='fixed';el('piFixed'+s).value=15});piPreview()")
        assert js("axes(s=>el('piOut'+s).querySelector('b').textContent)")==['+13.0%','−14.8%']
        js("el('piCpsR').value=0;piPreview()")
        assert js("axes(s=>el('piOut'+s).querySelector('b').textContent)")==['정지','정지']
        js("el('piCapL').value=14;piPreview()")
        assert js("el('piApply').disabled")
        js("el('piCancel').click()")
        assert js("!piBox.open && !tuning && el('capL').value==='90' && !check.checked")
        js(INIT)
        js("""el('piBaseR').value='fixed';el('piFixedR').value='15';
        el('piPL').value=.08;el('piIR').value=.3;
        el('piLimit').value='manual';el('piMinus').value=3;el('piPlus').value=4;
        piPreview();el('piApply').click();el('store').click()""")
        v=wire(kp=(80,100),ki=(200,300),ff=(1023,150),limit=(30,40))
        assert js("encode(plan)")==v
        assert js("!sent.length && !check.checked && !settings().piCpsR")
        js("el('piOpen').click();el('piReset').click();el('piApply').click()")
        assert js("!tuning && encode(plan)[0]==='V'")
        js("el('load').click()")
        assert js("encode(plan)")==v
        js("el('capR').value=14;sync()")
        assert js("!plan && arm.disabled")
        js("const legacy=JSON.parse(saved.TRK183);delete legacy.tuning;saved.TRK183=JSON.stringify(legacy);el('load').click()")
        assert js("!tuning && encode(plan)[0]==='V'")


def test_browser_matches_controller(bridge, calc, tmp_path):
    """Use real browser plan bytes as the input to the native calculation."""
    with c25.Chrome(tmp_path) as c:
        c.page(c25.invoke(bridge, "", "page").replace("<script>", MOCK+"<script>", 1))
        js = c.evaluate
        js(INIT)
        js("el('piBoost').value=99;piPreview()")
        assert js("el('piApply').disabled")
        for goal in (100, 290, 300, 340, 400, 460, 500, 510, 8000):
            js(f"""el('piBoost').value=320;el('piPL').value=.137;el('piIR').value=.249;
                 el('piLimit').value='manual';el('piMinus').value=.4;el('piPlus').value=1.2;
                 axes(s=>el('piTarget'+s).value={goal});el('piCpsL').value=350;
                 el('piCpsR').value=250;piPreview()""")
            preview = js("axes(s=>el('piOut'+s).querySelector('b').textContent)")
            v = js("el('piApply').click();encode(plan)")
            assert settings(v)['boost_ms'] == 320
            l,r = calc(v,(350,250,100))[0][:2]
            expected = [f"+{l/10:.1f}%",f"−{r/10:.1f}%"] if l and r else ["정지"]*2
            assert preview == expected
            js("el('piOpen').click()")


def test_pi_browser_run_and_release(bridge, boards, tmp_path):
    """Trusted G edges through the real page, both native state machines and stop proof."""
    mock = """<script>
    window.clock=320;Object.defineProperty(performance,'now',{value:()=>clock});
    window.sent=[];window.WebSocket=class{
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){this.readyState=3}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    </script>"""
    with c25.Chrome(tmp_path) as c:
        c.page(c25.invoke(bridge, "", "page").replace("<script>", mock+"<script>", 1))
        js = c.evaluate
        snap = old.snapshot(boards[1], 861)
        js(f"feed({json.dumps(snap)})")
        js(INIT)
        c.key("KeyG")
        c.key("KeyG", down=False)
        js("""axes(s=>{el('piBase'+s).value='fixed';el('piFixed'+s).value=15});
              piPreview();el('piApply').click()""")
        assert js("!sent.length && arm.disabled && !check.checked")
        js("check.click();arm.click();piOpen()")
        assert js("!piBox.open && el('piOpen').matches(':disabled')")
        c.key("KeyG")
        cmd = js('sent.pop()')
        v = wire()
        assert cmd.endswith(",v="+v)
        assert cmd.startswith("BV,DV1_RUN,")

        def browser(t, x):
            js(f"clock={t};feed({json.dumps(x)})")
            if x.get('kind')=='pv_state' and t==1600:
                c.key('KeyG', down=False)
            return js('sent.shift()||null')

        _, pwm, _, _ = run(boards, v, motion=(1, 2), browser=(browser,cmd))
        assert pwm[0][1:] == (150,-150) and pwm[-1][1] > 150
        assert js("record.stopConfirmed && record.stopInput==='keyup'")
        assert js("record.wire==='DV1' && record.feedback.state==='STOPPED'")
        assert js("record.planWire")==v
        assert js("record.initial.pi.ff")==[150,150]
        assert js("record.settings.tuning.ki")==[200,200]


def test_carpet_apply_late_values(calc):
    # Same speed windows as the interrupted turn. Only the first pair reached PWM.
    windows = [(490, 430, 100), (350, 370, 100)]
    for cap in (180, 480):
        v = wire(cap=(cap, cap), seconds=2)
        assert [p[:2] for p in calc(v, *windows)] == [(151, 158), (168, 167)]


@pytest.mark.parametrize("busy_ms", [19, 20])
def test_keep_crossing_pi_window(boards, busy_ms):
    """A possible timing collision, not a reconstruction of hardware IRQ times."""
    stm, esp = boards
    held = []
    suffix = None

    def overlap(t, op):
        nonlocal suffix
        rows = []
        if t == 1195 and op.startswith("W"):
            # First bytes of the real frame precede the second PI correction.
            op, suffix = "[" + op[:55], "]" + op[55:]
        if t == 1220 and held:
            rows.extend(held)
            held.clear()
            rows.extend(stm(1200 + busy_ms, "~"))
        reply = stm(t, op)
        for line in reply:
            if t == 1200 and line.startswith("TEL,"):
                held.append(line)
            else:
                rows.append(line)
        if t == 1205 and suffix:
            rows.extend(stm(t, suffix))
            suffix = None
        overlap.status = stm.status
        return rows

    overlap.status = stm.status
    result, pwm, _, end = run((overlap, esp), wire(cap=(480, 480), seconds=2),
                               stop=3050, motion=(2, 2))
    assert result["reason"] == "new_offer"
    if busy_ms == 20:
        assert "off=1220," in end and "reason=apply_late,changes=1," in end
        assert pwm[-1][0] == 1215
    else:
        assert "reason=time," in end and pwm[-1][0] > 2700
