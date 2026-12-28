"""PC only. Drive the two C state machines with RAM registers and artificial encoder counts."""
from pathlib import Path
import json
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
sys.path[:0] = [str(TESTS), str(TESTS/"air_drive_c48")]
sys.path.insert(0, str(HERE.parents[2]/"04_PC_Serial_Control"/"tools"))
from monitor_c46 import Monitor
import test_c48 as air
from test_c48 import c25, gate, process, old, native_fixture

FLAG = "-DTMR_GROUND180_ENABLED=1"
# check.py --from-guide reconstructs the archived Z50 sources.
M50 = '"G180D120200M50"' in (TESTS.parent/"shared/air48.h").read_text()
TAG = "G180D120200M50" if M50 else "G180D120200Z50"
SELECT = "BV,GD2_D,b=99,s=1,q=1,k=1,p=" + TAG


def syntax(extra=()):
    core = c25.CORE
    args = ["cc", FLAG, *extra, "-std=gnu11", "-Wall", "-Werror", "-fsyntax-only",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", core/"Inc"]
    for name in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                 "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args.extend(["-isystem", core.parent/"Drivers"/name])
    return subprocess.run([*args, core/"Src/main.c", core/"Src/uart_mvp_protocol.c"],
                          capture_output=True, text=True)


def test_mode_exclusive():
    for name in ("GROUND179", "AIR48", "ADC_QUALITY", "ADC_RAW", "ADC_CAPTURE88"):
        r = syntax([f"-DTMR_{name}_ENABLED=1"])
        assert r.returncode and "error:" in r.stderr


@pytest.fixture(scope="module")
def driver():
    r = syntax()
    assert not r.returncode, r.stderr
    core = c25.CORE
    with native_fixture(core, "cc") as base:
        root = base.parent
        hal = (TESTS/"sensor_link_host_fixture.c").read_text()
        hal = hal.replace('#include "main.h"', '''#include "main.h"
static TIM_HandleTypeDef htim4 = {.Instance=TIM4};
static unsigned compare[3], inject;
static void set_pwm(unsigned ch, unsigned value) {
    assert(ch==1 || ch==2);
    assert(!value || (120 <= value && value <= 200 && value%10 == 0));
    compare[ch]=value + (value && inject);
}
#define __HAL_TIM_GET_COMPARE(t,c) compare[c]
''')
        hal = hal.replace("assert((v) == 0U)", "set_pwm(c,v)")
        hal = hal.replace("assert(0); return HAL_ERROR;", "assert(t==&htim4); return HAL_OK;")
        (root/"ground_hal.c").write_text(hal)
        adc = (TESTS/"k1_voltage_c24/cases.inc").read_text()
        (root/"cases.inc").write_text(adc.replace("111100, 222200, 333300, 409500",
                                                  "204900, 204800, 209000, 210000"))
        exe = root/"gd2"
        subprocess.run([*c25.FLAGS, FLAG, "-I", root, "-I", TESTS, "-I", TESTS/"k1_voltage_c24",
                        "-I", core/"Src", TESTS/"ground_pi_179/stm.c", core/"Src/k1_voltage.c", "-o", exe], check=True)
        yield exe


@pytest.fixture(scope="module")
def bridge(gate):
    unit = (gate.parent/"gate.c").read_text().split("#define main read_c25")[0]
    esp = c25.pc.ESP.parent
    src = gate.parent/"gd2.c"
    src.write_text(unit + (old.HERE/"esp.c").read_text().replace("json[640]", "json[736]"))
    exe = gate.parent/"gd2"
    subprocess.run([*c25.FLAGS, FLAG, "-Wno-unused-function", "-I", esp, "-I", c25.HERE,
                    src, *sorted(esp.glob("wifi_control_*.c")), "-o", exe], check=True)
    return exe


@pytest.fixture
def boards(driver, bridge):
    with process(driver) as stm, process(bridge) as esp:
        assert esp(500) == ["\x18"]
        assert esp(600) == ["\x18", "DISARM,seq=70"]
        ack, = stm(50, "DISARM,seq=70")
        assert esp(610, ack) == ["PING,seq=71"]
        pong, = stm(70, "PING,seq=71")
        assert not esp(630, pong)
        for t in (100, 200, 300):
            for line in stm(t, "#"):
                for reply in esp(t+550, line):
                    assert reply.startswith("E41,GND180,")
                    stm(t+10, reply)
        snap = old.snapshot(esp, 860)
        assert snap["drive"] and snap["k44"] == 1, snap
        yield stm, esp


def exercise(boards, fault="", browser=None, settling=None):
    stm, esp = boards
    pending, feedback, q = None, [], 1
    writes, pwm = [], []
    half_start = None
    for t in range(320, 4100, 5):
        now, outputs = t+550, []
        if fault == "late" and stm.status[0] == "5":
            # Delay each half by one poll. A mandatory 100 ms ADC/TEL tick
            # shifts the following boundary, so rebase on the actual sample.
            if half_start is None:
                half_start = int(stm.status[5])
            # Service the deadline itself. The timeout runs in the foreground.
            if t - half_start == 25 and t % 100 and t - int(stm.status[5]) < 500:
                continue
            if t - half_start >= 25:
                half_start = t
        if fault == "poll" and t in (880, 885, 890, 895):
            continue
        if t == 320:
            outputs += esp(now, browser[1] if browser else SELECT)
            if browser:
                browser[0](t, dict(kind="pv_ack", boot=99, session=1, q=1, accepted=True))
        if not t % 50:
            sample = old.snapshot(esp, now)
            if browser:
                cmd = browser[0](t, sample)
                if cmd:
                    assert cmd.startswith("BV,GD2_HOLD")
                    outputs += esp(now, cmd)
                    q += 1
                    browser[0](t, dict(kind="pv_ack", boot=99, session=1, q=q, accepted=True))
            if sample["phase"] in ("LINK_OK", "LINK_LIMIT", "LINK_ABORTED", "LINK_UNCONFIRMED"):
                assert stm.status[2:4] == ["0", "0"], stm.status
                row, = stm(9200, "?")
                assert row.startswith("GND180,") and ",step_ms=50,cut=1," in row
                log = dict(x.split("=") for x in row.split(",")[1:])
                reader = Monitor()
                reader.usb("test", (row+"\r\n").encode())
                assert reader.issues == 0 and reader.ground_end["gd_reason"] == log["reason"], row
                return sample, pwm, writes, log
            if not browser and sample["phase"] == "LINK" and sample.get("k44") and not t % 100:
                q += 1
                if fault == "release" and t >= 900:
                    outputs += esp(now, f"BV,RELEASE,b=99,s=1,q={q},sel=1")
                elif not (fault == "expire" and t >= 900):
                    outputs += esp(now, f"BV,GD2_HOLD,b=99,s=1,q={q},k={sample['k44']},sel=1")
        for line in feedback:
            if fault == "drop" and t >= 900 and line.startswith("ECHO,"):
                continue
            if fault == "stop_ack" and line.startswith("ACK,"):
                continue
            if fault == "stop_tel" and old.STOP in writes and line.startswith("TEL,"):
                continue
            if fault == "corrupt" and ",R00N," in line:
                line = line.replace(",R00N,", ",R90N,")
            outputs += esp(now, line)
        outputs += esp(now)
        step = (0, 0) if fault else (2, 2)
        if stm.status[0] == "5":
            elapsed = t - int(stm.status[5])
            if callable(fault): step = fault(elapsed, *map(int, stm.status[2:4]))
            if fault == "partial" and elapsed == 50:
                assert not stm(t-1, "c")
        feedback = []
        if settling and stm.status[0] == "6":
            offset = t - int(stm.status[6])
            if offset in settling:
                feedback.extend(stm(t-1, settling[offset]))
        feedback += stm(t, ("#" if t%100 == 0 else ".") + "%u,%u" % step)
        if t == 900 and isinstance(fault, str) and len(fault) == 1:
            feedback += stm(t+1, fault)
        if t == 600 and fault == "write":
            feedback += stm(t+1, "w")
        if pending and not pending.startswith("E41,"):
            if fault == "wire" and t >= 900:
                pass
            elif pending == old.STOP:
                feedback += stm(t, "$")
            elif fault == "replay" and t >= 900 and pending.startswith("KEEP"):
                feedback += stm(t, pending) + stm(t, pending)
            elif fault == "lost_rest" and pending.startswith("REST,"):
                pass
            else:
                feedback += stm(t, pending)
        assert "WS 0" not in outputs, (t, outputs, stm.status, esp.status)
        wire = [x for x in outputs if x != "\x18" and not x.startswith("WS ")]
        if len(wire) == 2:
            # A TEL can cancel after KEEP was sent during the same host tick.
            assert wire[0].startswith("KEEP,GD2,") and wire[1] == old.STOP
            writes.append(wire[0])
            feedback += stm(t, wire.pop(0))
        assert len(wire) <= 1
        pending = wire[0] if wire else None
        if pending and not pending.startswith("E41,"):
            writes.append(pending)
        l, r = map(int, stm.status[2:4])
        if l or r:
            assert (l == 0 or 120 <= l <= 200) and (r == 0 or -200 <= r <= -120)
            assert not l % 10 and not r % 10
            if pwm:
                assert not (pwm[-1][1] == 0 and l or pwm[-1][2] == 0 and r)
            pwm.append((t, l, r))
    raise AssertionError((stm.status, esp.status, sample, writes[-2:]))


def test_full(boards):
    result, pwm, writes, log = exercise(boards)
    assert result["phase"] == "LINK_OK", (result, pwm[-2:], log)
    assert log["reason"] == "done" and writes[-1] == old.STOP and result["proof47"]["stage"] == 3
    assert len(pwm) == 10 and int(log["off"])-int(log["on"]) == 50
    assert result["hit"] == [1, 1] and log["windows"] == "25:10:10/25:10:10"


@pytest.mark.parametrize("cmd", [air.select(), old.select(), "BV,GROUND", "BV,AIR",
    SELECT.replace(TAG,"G180D120200Z50" if M50 else "G180D120200M50"),
    SELECT.replace(TAG,"G180D120200050"),
    SELECT.replace(TAG,"G180D120150120"), SELECT.replace(TAG,"MXULF090050143"), SELECT.replace("D120","D200"),
    SELECT.replace("D120","A120"), SELECT.replace("q=1","q=3"), SELECT+",D"])
def test_wrong_browser(boards, cmd):
    stm, esp = boards
    assert esp(861, cmd) == ["WS 0"]
    assert stm.status[1:4] == ["0", "0", "0"]


@pytest.mark.parametrize("a,b", [("GD2","AS1"),("GD2","DS1"),("D120","D200"),("D120","A120"),
                                  (TAG,"G180D120200Z50" if M50 else "G180D120200M50"),
                                  (TAG,"G180D120200050"),
                                  ("GD2","GD1"),(TAG,"MXULF090050143")])
def test_wrong_wire(boards, a, b):
    stm, esp = boards
    accepted, line = esp(861, SELECT)
    assert accepted == "WS 1" and a in line
    assert not any(s.startswith("ECHO") for s in stm(320, line.replace(a,b)))
    assert stm.status[1:4] == ["0", "0", "0"]


@pytest.mark.parametrize("mode", ["full", "limit", "asymmetric", "keyup", "blur", "space", "stale", "proof", "old_page"])
def test_page(boards, bridge, tmp_path, mode):
    stm, esp = boards
    page = c25.invoke(bridge, "", "page")
    assert "지면 180" in page and "GND180" in page and "AS1_W" not in page and "KeyW" not in page
    mock = """<script>
    window.clock=320;Object.defineProperty(performance,'now',{value:()=>clock});
    window.sent=[];window.WebSocket=class{
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){this.readyState=3}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    </script>"""
    with c25.Chrome(tmp_path) as c:
        c.page(page.replace("<script>", mock+"<script>", 1))
        c.resize(360,820)
        js=c.evaluate
        def key(event,code="KeyD"):
            c.call("Input.dispatchKeyEvent",type=event,code=code,key=code[-1].lower())
        assert js("peer.onopen();sent.pop()")=="HELLO"
        assert js("document.documentElement.scrollWidth<=innerWidth")
        snap=old.snapshot(esp,861)
        flag = "gd2m" if M50 else "gd2z"
        assert snap[flag] is True
        if mode=="old_page":
            snap["gd2z" if M50 else "gd2"] = snap.pop(flag)
            js("air.click();side.value='D';side.onchange()")
            js(f"feed({json.dumps(snap)})")
            assert js("arm.disabled && !sent.length")
            return
        js(f"feed({json.dumps(snap)})")
        assert js("arm.disabled && !sent.length")
        js("air.click();side.value='D';side.onchange()")
        assert js("!arm.disabled && !sent.length")
        key("keyDown")
        assert js("arm.click();arm.disabled && !sent.length")
        key("keyUp")
        js("arm.click();window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyD'}))")
        key("keyDown","KeyW")
        key("keyUp","KeyW")
        assert not js("sent.length")
        key("keyDown")
        choice=js("sent.pop()")
        assert choice == SELECT.replace('k=1,', f"k={snap['k44']},")
        if mode in ("full","proof","limit","asymmetric"):
            def browser(t,x):
                if x.get("phase")=="LINK_OK" and mode=="proof":
                    x["proof47"]["second"]+=1
                return js(f"clock={t};feed({json.dumps(x)});sent.pop()||null")
            load = {"limit": "none", "asymmetric": lambda t,l,r: (1, 1 if r<=-200 else 0)}.get(mode, "")
            result, pwm, writes, log=exercise(boards,load,browser=(browser,choice))
            assert result["phase"] == ("LINK_LIMIT" if mode=="limit" else "LINK_OK")
            if mode=="limit":
                assert js("result.textContent")=="상한 도달 · 좌 미확인 / 우 미확인 · 정지 확인"
                assert js("record.hitPct")==[None,None]
            elif mode=="asymmetric":
                assert js("result.textContent")=="개별 기동 확인 · 좌 12% / 우 20% · 정지 확인"
                assert js("record.hitPct")==[12,20]
            else:
                assert js("result.textContent")==("개별 기동 확인 · 좌 12% / 우 12% · 정지 확인" if mode=="full" else "정지 미확인")
            assert js("record.schema===180 && record.cutOnHit && !save.disabled && record.events.length>20 && arm.disabled")
            return
        if mode=="keyup": key("keyUp")
        if mode=="space": key("keyDown","Space")
        if mode=="blur": js("window.dispatchEvent(new Event('blur'))")
        if mode=="stale": js("clock+=201;tick()")
        assert js("sent.splice(0)") == ["BV,RELEASE,b=99,s=1,q=2,sel=1"]
        key("keyDown")
        assert not js("sent.length")


@pytest.fixture(scope="module")
def air_driver():
    yield from air.build_driver(c25.CORE)


@pytest.fixture(scope="module")
def air_bridge(gate):
    return air.build_bridge(gate, 99)


@pytest.mark.parametrize("old_stm", [True, False])
def test_mixed_versions(air_driver, air_bridge, driver, bridge, old_stm):
    with process(air_driver if old_stm else driver) as stm, process(bridge if old_stm else air_bridge) as esp:
        assert esp(500) == ["\x18"]
        esp(600)
        ack, = stm(50, "DISARM,seq=70")
        esp(610, ack)
        pong, = stm(70, "PING,seq=71")
        esp(630, pong)
        for t in (100, 200, 300):
            for line in stm(t, "#"):
                assert not esp(t+550, line)
        assert not old.snapshot(esp, 860).get("k44")
        assert esp(862, SELECT if old_stm else air.select()) == ["WS 0"]
        assert stm.status[1:4] == ["0", "0", "0"]


@pytest.mark.parametrize("lhs", range(10))
@pytest.mark.parametrize("rhs", range(10))
def test_all_onsets(boards, lhs, rhs):
    # 0 never starts. 1..9 require the actual applied PWM, not elapsed time.
    def load(t, l, r):
        return tuple(1 if h and pm >= 110 + h * 10 else 0
                     for h, pm in ((lhs, l), (rhs, -r)))
    x, pwm, writes, log = exercise(boards, load)
    end = max(lhs or 9, rhs or 9)
    assert x["phase"] == ("LINK_OK" if lhs and rhs else "LINK_LIMIT"), (log, x)
    assert x["hit"] == [lhs, rhs] and x["proof47"]["stage"] == 3
    assert log["reason"] == "done" and int(log["steps"]) == end
    assert [int(log["l"]), int(log["r"])] == [lhs, rhs]
    assert int(log["off"]) - int(log["on"]) == end * 50
    expect = [(0 if lhs and i > lhs else 110+10*i, 0 if rhs and i > rhs else -110-10*i)
              for i in range(1, end+1) for _ in range(10)]
    assert [(l, r) for _, l, r in pwm] == expect
    assert writes[-1] == old.STOP and writes.count(old.STOP) == 1


@pytest.mark.parametrize("fault,reason", [
    ("!", "estop"), ("u", "usb_loss"),
    *([] if M50 else [("r", "reverse"), ("o", "reverse")]),
    ("g", "gyro_fault"), ("e", "uart"), ("x", "adc_channel"), ("b", "adc_hw"),
    ("p", "output"), ("write", "output"), ("v", "voltage"), ("n", "encoder"),
    ("late", "ramp_timeout"), ("poll", "poll_gap"), ("wire", None if M50 else "ramp_keep"), ("replay", "request"),
    ("release", "cancel"), ("expire", None), ("drop", None), ("lost_rest", None),
    ("stop_ack", "done"), ("stop_tel", "done"), ("partial", None if M50 else "rx_timeout"), ("corrupt", None),
])
def test_cancel(boards, fault, reason):
    x, pwm, writes, log = exercise(boards, fault)
    assert x["phase"] in ("LINK_ABORTED", "LINK_UNCONFIRMED"), (log, x)
    if fault in ("wire", "stop_ack", "stop_tel"):
        assert x["phase"] == "LINK_UNCONFIRMED"
    if reason:
        assert log["reason"] == reason, (fault, log)
    assert writes.count(old.STOP) == 1 and int(log["off"]) - int(log["on"]) <= 500
    if fault == "late":
        assert int(log["off"]) - int(log["on"]) == 500
    if fault == "wire":
        assert pwm and int(log["steps"]) < 9
    if M50 and fault == "partial":
        assert log["reason"] not in ("done", "rx_timeout") and log["steps"] == "1"
    if len(fault) == 1:
        assert pwm and int(log["off"]) == 901


@pytest.mark.parametrize("load,reason", [
    (lambda t,l,r: (5,5), "speed"),
    # Repeated half-window twitches never qualify, but still add up to 100.
    (lambda t,l,r: (4 if (t - 1) % 50 < 25 else 0, 0), "skew"),
])
def test_guard(boards, load, reason):
    x, pwm, _, log = exercise(boards, load)
    assert log["reason"] == reason and x["phase"] not in ("LINK_OK", "LINK_LIMIT"), (log,x)
    assert len(pwm) <= 45


def test_short_twitch(boards):
    x, _, _, log = exercise(boards, lambda t,l,r: (2, 2 if t<=25 or t>50 else 0))
    assert x["hit"] == [1, 2] and log["windows"] == "25:10:10/25:10:0/25:0:10/25:0:10"


@pytest.mark.parametrize("first", [0, 1])
def test_leading_track_goes_to_zero(boards, first):
    # At 400 CPS, holding the first track would trip skew before step 9.
    def load(t, l, r):
        left, right = (l, -r) if first == 0 else (-r, l)
        deltas = (2 if left >= 130 else 0, 1 if right == 200 else 0)
        return deltas if first == 0 else deltas[::-1]
    x, pwm, _, log = exercise(boards, load)
    assert x["phase"] == "LINK_OK" and x["hit"] == ([2, 9] if first == 0 else [9, 2])
    assert len(pwm) == 90 and log["steps"] == "9"
    assert all(pair[1 + first] == 0 for pair in pwm[20:])
    assert log["dl" if first == 0 else "dr"] == "20"


@pytest.mark.parametrize("edge", ["r", "o"])
@pytest.mark.parametrize("times,why", [
    ([40, 60, 80, 160], "done"), ([40, 60, 80, 160, 180], "reverse"),
    ([120], "reverse"), ([40, 210], "reverse")])
def test_settling(boards, edge, times, why):
    result, pwm, _, log = exercise(boards, settling=dict.fromkeys(times, edge))
    if M50:
        why = "done"
    assert log["reason"] == why, log
    assert len(pwm) == 10
    assert (result["phase"] == "LINK_OK") == (why == "done")


@pytest.mark.skipif(not M50, reason="signed M50 intervals")
@pytest.mark.parametrize("side", [0, 1])
def test_signed_travel_does_not_qualify(boards, side):
    def load(t, l, r):
        step = (1 if t <= 50 else -1, -1 if t <= 100 else 1)
        return step if side == 0 else step[::-1]
    result, pwm, _, log = exercise(boards, load)
    assert result["phase"] == "LINK_OK" and log["reason"] == "done"
    assert result["hit"] == ([1, 3] if side == 0 else [3, 1])
    assert all(pair[1 + side] == 0 for pair in pwm[10:])
    assert log["m50"] == "1" and "-" in log["windows"]
    assert int(log["dl"]) < 0 and int(log["dr"]) < 0
