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
from test_c48 import c25, gate, process, old, native_fixture

assert c25.CORE.resolve() == (TESTS.parent / "stm32_uart_mvp/Core").resolve()
FLAG = "-DTMR_GROUND181_ENABLED=1"
TAG = "G181D120200MAN"
SELECT = "BV,GD4_D,b=99,s=1,q=1,k=1,p=" + TAG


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
    for name in ("GROUND179","GROUND180", "AIR48", "ADC_QUALITY", "ADC_RAW", "ADC_CAPTURE88"):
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
        exe = root/"manual"
        subprocess.run([*c25.FLAGS, FLAG, "-I", root, "-I", TESTS, "-I", TESTS/"k1_voltage_c24",
                        "-I", core/"Src", TESTS/"ground_pi_179/stm.c", core/"Src/k1_voltage.c", "-o", exe], check=True)
        yield exe


@pytest.fixture(scope="module")
def bridge(gate):
    unit = (gate.parent/"gate.c").read_text().split("#define main read_c25")[0]
    esp = c25.pc.ESP.parent
    src = gate.parent/"manual.c"
    src.write_text(unit + (old.HERE/"esp.c").read_text().replace("json[640]", "json[736]"))
    exe = gate.parent/"manual"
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
                    assert reply.startswith("E41,MAN181,")
                    stm(t+10, reply)
        snap = old.snapshot(esp, 860)
        assert snap["drive"] and snap["k44"] == 1, snap
        yield stm, esp


def exercise(boards, fault="", browser=None, stop=3500, changes=None):
    stm, esp = boards
    pending, feedback, q = None, [], 1
    writes, pwm = [], []
    pct = 12
    for t in range(320, stop + 2000, 5):
        now, outputs = t+550, []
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
                while cmd:
                    assert cmd.startswith(("BV,GD4_HOLD", "BV,RELEASE"))
                    outputs += esp(now, cmd)
                    q += 1
                    cmd = browser[0](t, dict(kind="pv_ack", boot=99, session=1, q=q, accepted=True))
            if sample["phase"] in ("LINK_OK", "LINK_LIMIT", "LINK_ABORTED", "LINK_UNCONFIRMED"):
                assert stm.status[2:4] == ["0", "0"], stm.status
                row, = stm(t+5, "?")
                assert row.startswith("MAN181,")
                log = dict(x.split("=") for x in row.split(",")[1:])
                reader = Monitor()
                reader.usb("test", (row+"\r\n").encode())
                assert reader.issues == 0 and reader.ground_end["gd_reason"] == log["reason"], row
                return sample, pwm, writes, log
            if not browser and sample["phase"] == "LINK" and sample.get("k44") and not t % 100:
                q += 1
                if changes and t in changes:
                    pct = changes[t]
                if t >= stop or (fault == "release" and t >= 900):
                    outputs += esp(now, f"BV,RELEASE,b=99,s=1,q={q},sel=1")
                elif not (fault == "expire" and t >= 900):
                    outputs += esp(now, f"BV,GD4_HOLD,b=99,s=1,q={q},k={sample['k44']},sel=1,pct={pct}")
        for line in feedback:
            if fault == "drop" and t >= 900 and line.startswith("ECHO,"):
                continue
            if fault == "stop_ack" and line.startswith("ACK,"):
                continue
            if fault == "stop_tel" and old.STOP in writes and line.startswith("TEL,"):
                continue
            if fault == "corrupt" and ",D12A," in line:
                line = line.replace(",D12A,", ",D13B,")
            outputs += esp(now, line)
        outputs += esp(now)
        step = (0, 0)
        if stm.status[:2] == ["5", "1"]:
            elapsed = t - int(stm.status[5])
            step = (2, 2)
            if callable(fault): step = fault(elapsed, *map(int, stm.status[2:4]))
            if fault == "partial" and elapsed == 50:
                assert not stm(t-1, "c")
        feedback = []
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
            elif fault == "replay" and t >= 900 and pending.startswith("D12A"):
                feedback += stm(t, pending) + stm(t, pending)
            else:
                feedback += stm(t, pending)
        assert "WS 0" not in outputs, (t, outputs, stm.status, esp.status)
        wire = [x for x in outputs if x != "\x18" and not x.startswith("WS ")]
        if len(wire) == 2:
            # A TEL can cancel after KEEP was sent during the same host tick.
            assert wire[0].startswith("D") and wire[1] == old.STOP
            writes.append(wire[0])
            feedback += stm(t, wire.pop(0))
        assert len(wire) <= 1
        pending = wire[0] if wire else None
        if pending and not pending.startswith("E41,"):
            writes.append(pending)
        l, r = map(int, stm.status[2:4])
        if l or r:
            assert 120 <= l <= 200 and l == -r and l % 10 == 0
            if pwm:
                assert t == pwm[-1][0]+5 and abs(pwm[-1][1]-l)<=10
            pwm.append((t, l, r))
    raise AssertionError((stm.status, esp.status, sample, writes[-2:]))




@pytest.mark.parametrize("step", [(0,0),(1,0),(0,1),(1,-1),(1,1)])
def test_manual(boards, step):
    changes = {1000+300*i:13+i for i in range(8)}
    changes[3400] = 19
    x, p, writes, log = exercise(boards, lambda t,l,r: step, stop=3800, changes=changes)
    assert x["reason"] == "released" and x["proof47"]["stage"] == 3, (x, log)
    assert writes[-1] == old.STOP and log["reason"] == "cancel"
    assert p[-1][0] >= 3795 and log["changes"] == "9", (p[-1],log)
    assert [l for i,(t,l,r) in enumerate(p) if not i or l != p[i-1][1]] == [*range(120,201,10),190]


def test_idle(boards):
    x,p,w,log = exercise(boards,lambda t,l,r:(0,0),stop=14000)
    assert x["reason"]=="released" and int(log["off"])-int(log["on"])>13000,(x,log)
    assert {l for t,l,r in p} == {120} and x["echoes"]>96


@pytest.mark.parametrize("fault",list("!ugexbpvn")+["poll","wire","release","expire","drop","stop_ack","stop_tel","replay","write","partial","corrupt"])
def test_abort(boards,fault):
    x,p,w,log=exercise(boards,fault)
    assert x["phase"] in ("LINK_ABORTED","LINK_UNCONFIRMED"),(fault,x,log)
    assert w.count(old.STOP)==1
    if fault not in ("stop_ack","stop_tel"):
        assert not p or p[-1][0]<1550, (fault,log)
    else:
        assert x["phase"]=="LINK_UNCONFIRMED"


@pytest.mark.parametrize("cmd",[SELECT.replace("GD4",f"GD{n}") for n in (1,2,3)]+[
    SELECT.replace(TAG,"G181D120140500"),SELECT.replace(TAG,"G180D120200M50")])
def test_old(boards,cmd):
    stm,esp=boards
    assert esp(861,cmd)==["WS 0"]

@pytest.mark.parametrize("mode", ["keyup", "space", "button", "blur", "hidden", "stale", "old_page", "proof"])
def test_page(boards, bridge, tmp_path, mode):
    stm, esp = boards
    page = c25.invoke(bridge, "", "page")
    assert "MAN181" in page and "GD4" in page and "GD3_HOLD" not in page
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
        def key(code="KeyD", event="keyDown"):
            c.call("Input.dispatchKeyEvent",type=event,code=code,key=code[-1].lower())
        assert js("peer.onopen();sent.pop()")=="HELLO"
        assert js("document.documentElement.scrollWidth<=innerWidth")
        snap=old.snapshot(esp,861)
        assert snap["gd4"] is True
        if mode=="old_page":
            snap["gd3"]=snap.pop("gd4")
            js("air.click();side.value='D';side.onchange()")
            js(f"feed({json.dumps(snap)})")
            assert js("arm.disabled && !sent.length")
            return
        js(f"feed({json.dumps(snap)})")
        assert js("arm.disabled && !sent.length")
        js("air.click();side.value='D';side.onchange()")
        assert js("!arm.disabled && !sent.length")
        js("arm.click();window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyD'}))")
        key("KeyW")
        assert not js("sent.length")
        key()
        choice=js("sent.pop()")
        assert choice == SELECT.replace('k=1,', f"k={snap['k44']},")
        if mode in ("stale","blur","hidden"):
            if mode=="blur": js("window.dispatchEvent(new Event('blur'))")
            if mode=="hidden": js("Object.defineProperty(document,'hidden',{value:true});document.dispatchEvent(new Event('visibilitychange'))")
            if mode=="stale": js("clock+=201;tick()")
            assert js("sent.splice(0)") == ["BV,RELEASE,b=99,s=1,q=2,sel=1"]
            return

        def browser(t,x):
            if mode=="proof" and x.get("phase")=="LINK_ABORTED":
                x["proof47"]["second"] += 1
            js(f"clock={t};feed({json.dumps(x)})")
            if x.get("kind")=="pv_state":
                if t==500:
                    key("ArrowUp")
                    assert js("pct===12")
                if t in range(1000,3500,300):
                    key("ArrowUp")
                    key("ArrowUp")
                    assert js("pct")==min(13+(t-1000)//300,20)
                if t==3800:
                    key("ArrowDown")
                    assert js("pct===19")
                if t==4100:
                    if mode in ("keyup", "proof"): key("KeyD","keyUp")
                    if mode=="space": key("Space")
                    if mode=="button": js("document.getElementById('stop').click()")
            return js("sent.shift()||null")
        x,p,w,log=exercise(boards,lambda t,l,r:(0,0),browser=(browser,choice),stop=4100)
        assert x["phase"]=="LINK_ABORTED" and x["reason"]=="released", (x,log)
        assert int(log["changes"])==9 and p[-1][1:]==(190,-190)
        assert js("record.result")==("정지 미확인" if mode=="proof" else "수동 종료 · 정지 확인")
        assert js("record.pi===false&&record.events.some(z=>z.left===200&&z.right===-200&&z.counts.length===2)")
        assert js("!save.disabled&&arm.disabled&&get('more').disabled")
        key()
        assert js("!sent.length")


@pytest.mark.parametrize("value", ["", ",pct=012", ",pct=11", ",pct=21", ",pct=12x", ",pct=14"])
def test_refuse_bad_hold(boards, value):
    stm, esp = boards
    esp(870, SELECT)
    snap = old.snapshot(esp, 880)
    hold = f"BV,GD4_HOLD,b=99,s=1,q=2,k={snap['k44']},sel=1"
    assert snap["k44"] > 0
    assert "WS 0" in esp(881, hold + value)


@pytest.mark.parametrize("step,reason", [(5, "speed"), (4, "distance")])
def test_limits(boards, step, reason):
    x, p, writes, log = exercise(boards, lambda t,l,r: (step,step), stop=4500)
    assert p and p[-1][0] < 4500 and log["reason"] == reason
    assert writes[-1] == old.STOP


def test_prior_slow_right(boards):
    def observed(t,l,r):
        if t <= 100:
            return int(t<=80), int(t<=90)
        if t <= 200:
            return int(t<=125), int(t<=115)
        return 0,0
    x, p, writes, log = exercise(boards, observed, changes={1500:13})
    assert (log["dl"], log["dr"]) == ("21","21")
    assert p[-1][1:] == (130,-130) and x["reason"] == "released"
    assert x["proof47"]["stage"] == 3


def test_read_legacy():
    row = (b"GND181,base=397381383,phase=5,on=21943,off=22143,end=22143,"
           b"reason=slow_r,dl=21,dr=21,windows=99:16:18/199:5:3\r\n")
    reader = Monitor()
    reader.usb("test", row)
    assert reader.issues == 0 and reader.ground_end["gd_outcome"] == "fixed_abort"


def test_invalid_summary():
    row = (b"MAN181,base=72,phase=5,on=100,off=300,end=300,reason=cancel,"
           b"changes=1,last_pm=200,dl=0,dr=0\r\n")
    reader = Monitor()
    reader.usb("test", row)
    assert reader.issues == 1 and reader.ground_end is None
