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

FLAG = "-DTMR_GROUND179_ENABLED=1"
TAG = "G179D12040005S"
SELECT = "BV,GD1_D,b=99,s=1,q=1,k=1,p=" + TAG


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
    for name in ("AIR48", "ADC_QUALITY", "ADC_RAW", "ADC_CAPTURE88"):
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
    assert(value <= 100 || value==120);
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
        exe = root/"gd1"
        subprocess.run([*c25.FLAGS, FLAG, "-I", root, "-I", TESTS, "-I", TESTS/"k1_voltage_c24",
                        "-I", core/"Src", HERE/"stm.c", core/"Src/k1_voltage.c", "-o", exe], check=True)
        yield exe


@pytest.fixture(scope="module")
def bridge(gate):
    unit = (gate.parent/"gate.c").read_text().split("#define main read_c25")[0]
    esp = c25.pc.ESP.parent
    src = gate.parent/"gd1.c"
    src.write_text(unit + (old.HERE/"esp.c").read_text().replace("json[640]", "json[736]"))
    exe = gate.parent/"gd1"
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
                    assert reply.startswith("E41,GND179,")
                    stm(t+10, reply)
        snap = old.snapshot(esp, 860)
        assert snap["drive"] and snap["k44"] == 1, snap
        yield stm, esp


def exercise(boards, fault="", browser=None, settling=None):
    stm, esp = boards
    pending, feedback, q = None, [], 1
    writes, pwm = [], []
    for t in range(320, 9100, 10):
        now, outputs = t+550, []
        if fault == "poll" and t in (1380, 1390):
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
                    assert cmd.startswith("BV,GD1_HOLD")
                    outputs += esp(now, cmd)
                    q += 1
                    browser[0](t, dict(kind="pv_ack", boot=99, session=1, q=q, accepted=True))
            if sample["phase"] in ("LINK_OK", "LINK_ABORTED", "LINK_UNCONFIRMED"):
                assert stm.status[2:4] == ["0", "0"], stm.status
                row, = stm(9200, "?")
                assert row.startswith("GND179,")
                log = dict(x.split("=") for x in row.split(",")[1:])
                reader = Monitor()
                reader.usb("test", (row+"\r\n").encode())
                assert reader.issues == 0 and reader.ground_end["gd_reason"] == log["reason"], row
                return sample, pwm, writes, log
            if not browser and sample["phase"] == "LINK" and sample.get("k44") and not t % 100:
                q += 1
                if fault == "release" and t >= 1400:
                    outputs += esp(now, f"BV,RELEASE,b=99,s=1,q={q},sel=1")
                elif not (fault == "expire" and t >= 1400):
                    outputs += esp(now, f"BV,GD1_HOLD,b=99,s=1,q={q},k={sample['k44']},sel=1")
        for line in feedback:
            if fault == "drop" and t >= 1400 and line.startswith("ECHO,"):
                continue
            if fault == "stop_ack" and line.startswith("ACK,"):
                continue
            if fault == "stop_tel" and old.STOP in writes and line.startswith("TEL,"):
                continue
            outputs += esp(now, line)
        outputs += esp(now)
        step = (4, 4)
        if fault == "no_start" or (fault == "stall" and t >= 1400):
            step = (0, 0)
        if fault == "skew" or (fault == "stall_R" and t >= 1400): step = (4, 0)
        if fault == "fast": step = (10, 10)
        if fault == "distance": step = (5, 5)
        if stm.status[0] == "5":
            first = (int(stm.status[5])//100 + 4)*100
            if fault == "trace177":
                # Reuse only the two speed pairs, not the original starting duty or counts.
                if first-100 < t <= first:
                    step = (7, 4 + (t == first))
                elif first < t <= first+100:
                    step = (int(t < first+100), int(t % 20 == 0))
                elif t > first+100:
                    step = (0, 0)
            if fault == "partial" and t == first:
                assert not stm(t-1, "c")
        feedback = []
        if settling and stm.status[0] == "6":
            offset = t - int(stm.status[6])
            if offset in settling:
                feedback.extend(stm(t-1, settling[offset]))
        feedback += stm(t, ("#" if t%100 == 0 else ".") + "%u,%u" % step)
        if t == 1400 and len(fault) == 1:
            feedback += stm(t+1, fault)
        if t == 600 and fault == "write":
            feedback += stm(t+1, "w")
        if pending and not pending.startswith("E41,"):
            if fault == "wire" and t >= 1400:
                pass
            elif pending == old.STOP:
                feedback += stm(t, "$")
            elif fault == "replay" and t >= 1400 and pending.startswith("KEEP"):
                feedback += stm(t, pending) + stm(t, pending)
            elif fault == "lost_rest" and pending.startswith("REST,"):
                pass
            else:
                feedback += stm(t, pending)
        assert "WS 0" not in outputs, (t, outputs, stm.status, esp.status)
        wire = [x for x in outputs if x != "\x18" and not x.startswith("WS ")]
        assert len(wire) <= 1
        pending = wire[0] if wire else None
        if pending and not pending.startswith("E41,"):
            writes.append(pending)
        l, r = map(int, stm.status[2:4])
        if l or r:
            assert (l, r) == (120, -120) or (0 < l <= 100 and -100 <= r < 0)
            pwm.append((t, l, r))
    raise AssertionError((stm.status, esp.status, sample, writes[-2:]))


def test_full(boards):
    result, pwm, writes, log = exercise(boards)
    assert result["phase"] == "LINK_OK", (result, pwm[-2:], log)
    assert log["reason"] == "done" and writes[-1] == old.STOP and result["proof47"]["stage"] == 3
    assert len(pwm) == 500 and int(log["off"])-int(log["on"]) == 5000
    assert [x for i, (_, *x) in enumerate(pwm) if not i or x != list(pwm[i-1][1:])] == [
        [120,-120], [100,-100], [90,-90], [79,-79]]
    assert 300 <= int(log["first"]) < 500


@pytest.mark.parametrize("fault,reason", [
    ("!", "estop"), ("r", "reverse"), ("o", "reverse"), ("u", "usb_loss"),
    ("g", "gyro_fault"), ("e", "uart"), ("x", "adc_channel"), ("b", "adc_hw"),
    ("p", "output"), ("write", "output"), ("v", "voltage"), ("n", "encoder"),
    ("no_start", "no_start"), ("stall", "stalled"), ("stall_R", "stalled"), ("skew", "skew"), ("fast", "speed"),
    ("distance", "distance"), ("poll", "poll_gap"), ("wire", "lease"), ("replay", "request"),
    ("release", "cancel"), ("expire", None), ("drop", None), ("lost_rest", None),
    ("stop_ack", "done"), ("stop_tel", "done"),
])
def test_cancel(boards, fault, reason):
    result, pwm, writes, log = exercise(boards, fault)
    assert result["phase"] in ("LINK_ABORTED", "LINK_UNCONFIRMED"), (log, result)
    if fault in ("wire", "stop_ack", "stop_tel"):
        assert result["phase"] == "LINK_UNCONFIRMED"
    if reason:
        assert log["reason"] == reason, (fault, log)
    assert writes.count(old.STOP) == 1
    if fault in ("skew", "no_start", "fast"):
        assert int(log["off"])-int(log["on"]) <= 500 and log["updates"] == "0"
    if fault == "wire":
        assert 1400 <= int(log["off"]) < 1700
    if fault in ("stall", "stall_R"):
        assert log["updates"] != "0" and int(log["off"]) <= 1600
    if fault == "release":
        assert int(log["off"]) <= 1450
    if fault == "distance":
        assert int(log["off"])-int(log["on"]) == 4200
    if len(fault) == 1:
        assert pwm and int(log["off"]) == 1401


@pytest.mark.parametrize("cmd", [air.select(), old.select(), "BV,GROUND", "BV,AIR",
    SELECT.replace(TAG,"MXULF090050143"), SELECT.replace("D120","D200"),
    SELECT.replace("D120","A120"), SELECT.replace("q=1","q=3"), SELECT+",D"])
def test_wrong_browser(boards, cmd):
    stm, esp = boards
    assert esp(861, cmd) == ["WS 0"]
    assert stm.status[1:4] == ["0", "0", "0"]


@pytest.mark.parametrize("a,b", [("GD1","AS1"),("GD1","DS1"),("D120","D200"),("D120","A120"),
                                  ("GD1","GD2"),(TAG,"MXULF090050143")])
def test_wrong_wire(boards, a, b):
    stm, esp = boards
    accepted, line = esp(861, SELECT)
    assert accepted == "WS 1" and a in line
    assert not any(s.startswith("ECHO") for s in stm(320, line.replace(a,b)))
    assert stm.status[1:4] == ["0", "0", "0"]


@pytest.mark.parametrize("mode", ["full", "keyup", "blur", "space", "stale", "proof", "old_page"])
def test_page(boards, bridge, tmp_path, mode):
    stm, esp = boards
    page = c25.invoke(bridge, "", "page")
    assert "지면 179" in page and "GND179" in page and "AS1_W" not in page and "KeyW" not in page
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
        assert snap["gd1"] is True
        if mode=="old_page":
            del snap["gd1"]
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
        if mode in ("full","proof"):
            def browser(t,x):
                if x.get("phase")=="LINK_OK" and mode=="proof":
                    x["proof47"]["second"]+=1
                return js(f"clock={t};feed({json.dumps(x)});sent.pop()||null")
            result, pwm, writes, log=exercise(boards,browser=(browser,choice))
            assert result["phase"]=="LINK_OK"
            assert js("result.textContent")==("완료 · 정지 확인" if mode=="full" else "정지 미확인")
            assert js("record.schema===179 && !save.disabled && record.events.length>20 && arm.disabled")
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

def test_measured_speeds(boards):
    result, pwm, _, log = exercise(boards, "trace177")
    first_delay = 400 - int(log["on"]) % 100
    assert (int(log["first"]), log["l"], log["r"]) == (first_delay, "64", "99")
    assert [x for i, (_, *x) in enumerate(pwm) if not i or x != list(pwm[i-1][1:])] == [
        [120, -120], [64, -99], [100, -100]]
    assert log["updates"] == "2" and log["reason"] == "stalled"
    assert result["phase"] != "LINK_OK"


def test_incomplete_frame_prevents_pi(boards):
    result, pwm, _, log = exercise(boards, "partial")
    assert pwm and log["updates"] == "0" and log["reason"] == "rx_timeout", log
    assert result["phase"] != "LINK_OK"


@pytest.mark.parametrize("edge", ["r", "o"])
@pytest.mark.parametrize("times,why", [
    ([40, 60, 80, 160], "done"), ([40, 60, 80, 160, 180], "reverse"),
    ([120], "reverse"), ([40, 210], "reverse")])
def test_settling(boards, edge, times, why):
    result, pwm, _, log = exercise(boards, settling=dict.fromkeys(times, edge))
    assert log["reason"] == why, log
    assert len(pwm) == 500
    assert (result["phase"] == "LINK_OK") == (why == "done")
    if why == "reverse":
        assert int(log["end"]) - int(log["off"]) == times[-1] - 1
    else:
        assert abs(int(log["dl"]) - int(log["dr"])) == 4
        assert int(log["end"]) - int(log["off"]) >= 559
        assert result["proof47"]["stage"] == 3
