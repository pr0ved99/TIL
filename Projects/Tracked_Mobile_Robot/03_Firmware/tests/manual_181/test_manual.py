"""PC only. Drive the two C state machines with RAM registers and artificial encoder counts."""
from pathlib import Path
from typing import NamedTuple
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


class Profile(NamedTuple):
    name: str
    wire: str
    key: str
    side: str
    tag: str
    flag: str

    @property
    def select(self):
        return f"BV,{self.wire}_{self.key},b=99,s=1,q=1,k=1,p={self.tag}"

    def left(self, pm):
        return 0 if self.side == "R" else pm


GROUND = Profile("MAN181", "GD4", "D", "D", "G181D120200MAN", "-DTMR_GROUND181_ENABLED=1")
AIR = Profile("AIR182", "AR1", "S", "R", "A182S120200RGT", "-DTMR_AIR182_ENABLED=1")


@pytest.fixture(scope="module", params=[GROUND, AIR], ids=["GD4", "AR1"])
def profile(request):
    return request.param


def syntax(profile, extra=()):
    core = c25.CORE
    args = ["cc", profile.flag, *extra, "-std=gnu11", "-Wall", "-Werror", "-fsyntax-only",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", core/"Inc"]
    for name in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                 "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args.extend(["-isystem", core.parent/"Drivers"/name])
    return subprocess.run([*args, core/"Src/main.c", core/"Src/uart_mvp_protocol.c"],
                          capture_output=True, text=True)


def test_mode_exclusive(profile):
    other = GROUND if profile == AIR else AIR
    assert "Select at most one" in syntax(profile, [other.flag]).stderr
    for name in ("GROUND179","GROUND180", "AIR48", "ADC_QUALITY", "ADC_RAW", "ADC_CAPTURE88"):
        r = syntax(profile, [f"-DTMR_{name}_ENABLED=1"])
        assert r.returncode and "error:" in r.stderr


@pytest.fixture(scope="module")
def driver(profile):
    r = syntax(profile)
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
#if TMR_AIR182_ENABLED
    assert(ch!=1 || value==0); /* Check every CCR1 write, even between polls. */
#endif
#if TMR_TRACK183_ENABLED
    assert(value<=900);
#else
    assert(!value || (120 <= value && value <= 200 && value%10 == 0));
#endif
    compare[ch]=value + (value && inject);
}
#define __HAL_TIM_GET_COMPARE(t,c) compare[c]
''')
        if profile.name == "TRK183":
            # Direction changes are allowed only with both simulated CCRs zero.
            hal = hal.replace("assert(!running);", "assert(!running || (delay==1 && !compare[1] && !compare[2]));")
            hal = hal.replace("assert(level == GPIO_PIN_RESET);", "assert(level == GPIO_PIN_RESET || level == GPIO_PIN_SET);")
        hal = hal.replace("assert((v) == 0U)", "set_pwm(c,v)")
        hal = hal.replace("assert(0); return HAL_ERROR;", "assert(t==&htim4); return HAL_OK;")
        (root/"ground_hal.c").write_text(hal)
        adc = (TESTS/"k1_voltage_c24/cases.inc").read_text()
        (root/"cases.inc").write_text(adc.replace("111100, 222200, 333300, 409500",
                                                  "204900, 204800, 209000, 210000"))
        exe = root/"manual"
        subprocess.run([*c25.FLAGS, profile.flag, "-I", root, "-I", TESTS, "-I", TESTS/"k1_voltage_c24",
                        "-I", core/"Src", TESTS/"ground_pi_179/stm.c", core/"Src/k1_voltage.c", "-o", exe], check=True)
        yield exe


@pytest.fixture(scope="module")
def bridge(gate, profile):
    unit = (gate.parent/"gate.c").read_text().split("#define main read_c25")[0]
    esp = c25.pc.ESP.parent
    src = gate.parent/"manual.c"
    host = (old.HERE/"esp.c").read_text().replace("json[640]", "json[736]")
    if profile.name == "TRK183":
        # Model wifi_ws_session_free after closing the owner, without freeing stack RAM.
        host = host.replace("preview_closed_locked(1);",
                            "preview_closed_locked(1); preview_owner.retired=true; s_sessions[0]=NULL;")
    src.write_text(unit + host)
    exe = gate.parent/"manual"
    subprocess.run([*c25.FLAGS, profile.flag, "-Wno-unused-function", "-I", esp, "-I", c25.HERE,
                    src, *sorted(esp.glob("wifi_control_*.c")), "-o", exe], check=True)
    return exe


@pytest.fixture
def boards(driver, bridge, profile):
    with process(driver) as stm, process(bridge) as esp:
        stm.profile = profile
        assert esp(500) == ["\x18"]
        assert esp(600) == ["\x18", "DISARM,seq=70"]
        ack, = stm(50, "DISARM,seq=70")
        assert esp(610, ack) == ["PING,seq=71"]
        pong, = stm(70, "PING,seq=71")
        assert not esp(630, pong)
        for t in (100, 200, 300):
            for line in stm(t, "#"):
                for reply in esp(t+550, line):
                    assert reply.startswith(f"E41,{profile.name},")
                    stm(t+10, reply)
        snap = old.snapshot(esp, 860)
        assert snap["drive"] and snap["k44"] == 1, snap
        yield stm, esp


def exercise(boards, fault="", browser=None, stop=3500, changes=None):
    stm, esp = boards
    profile = stm.profile
    pending, feedback, q = None, [], 1
    writes, pwm = [], []
    pct = 12
    for t in range(320, stop + 2000, 5):
        now, outputs = t+550, []
        if fault == "poll" and t in (880, 885, 890, 895):
            continue
        if t == 320:
            outputs += esp(now, browser[1] if browser else profile.select)
            if browser:
                browser[0](t, dict(kind="pv_ack", boot=99, session=1, q=1, accepted=True))
        if not t % 50:
            sample = old.snapshot(esp, now)
            if browser:
                cmd = browser[0](t, sample)
                while cmd:
                    assert cmd.startswith((f"BV,{profile.wire}_HOLD", "BV,RELEASE"))
                    outputs += esp(now, cmd)
                    q += 1
                    cmd = browser[0](t, dict(kind="pv_ack", boot=99, session=1, q=q, accepted=True))
            if sample["phase"] in ("LINK_OK", "LINK_LIMIT", "LINK_ABORTED", "LINK_UNCONFIRMED"):
                assert stm.status[2:4] == ["0", "0"], stm.status
                row, = stm(t+5, "?")
                assert row.startswith(profile.name+",")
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
                    outputs += esp(now, f"BV,{profile.wire}_HOLD,b=99,s=1,q={q},k={sample['k44']},sel=1,pct={pct}")
        for line in feedback:
            if fault == "drop" and t >= 900 and line.startswith("ECHO,"):
                continue
            if fault == "stop_ack" and line.startswith("ACK,"):
                continue
            if fault == "stop_tel" and old.STOP in writes and line.startswith("TEL,"):
                continue
            if fault == "corrupt" and f",{profile.key}12A," in line:
                line = line.replace(f",{profile.key}12A,", f",{profile.key}13B,")
            if t >= 900 and line.startswith("TEL,"):
                if fault == "wrong_left" and ",right_pwm=-120," in line:
                    line = line.replace(f",left_pwm={profile.left(120)},",
                                        f",left_pwm={120-profile.left(120)},")
                elif fault == "stuck_left":
                    line = line.replace(",left_pwm=0,", ",left_pwm=120,")
                elif fault == "wrong_sign":
                    line = line.replace(",right_pwm=-120,", ",right_pwm=120,")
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
            elif fault == "replay" and t >= 900 and pending.startswith(profile.key+"12A"):
                feedback += stm(t, pending) + stm(t, pending)
            else:
                feedback += stm(t, pending)
        assert "WS 0" not in outputs, (t, outputs, stm.status, esp.status)
        wire = [x for x in outputs if x != "\x18" and not x.startswith("WS ")]
        if len(wire) == 2:
            # A TEL can cancel after KEEP was sent during the same host tick.
            assert wire[0].startswith(profile.key) and wire[1] == old.STOP
            writes.append(wire[0])
            feedback += stm(t, wire.pop(0))
        assert len(wire) <= 1
        pending = wire[0] if wire else None
        if pending and not pending.startswith("E41,"):
            writes.append(pending)
        l, r = map(int, stm.status[2:4])
        if l or r:
            assert 120 <= -r <= 200 and l == profile.left(-r) and r % 10 == 0
            if pwm:
                assert t == pwm[-1][0]+5 and abs(pwm[-1][2]-r)<=10
            pwm.append((t, l, r))
    raise AssertionError((stm.status, esp.status, sample, writes[-2:]))




@pytest.mark.parametrize("step", [(0,0),(1,0),(0,1),(1,-1),(1,1)])
def test_manual(boards, step, profile):
    changes = {1000+300*i:13+i for i in range(8)}
    changes[3400] = 19
    x, p, writes, log = exercise(boards, lambda t,l,r: step, stop=3800, changes=changes)
    if profile == AIR:
        assert log["dl"] == "0"
        assert (int(log["dr"]) * step[1] > 0 if step[1] else log["dr"] == "0")
    assert x["reason"] == "released" and x["proof47"]["stage"] == 3, (x, log)
    assert writes[-1] == old.STOP and log["reason"] == "cancel"
    assert p[-1][0] >= 3795 and log["changes"] == "9", (p[-1],log)
    assert [-r for i,(t,l,r) in enumerate(p) if not i or r != p[i-1][2]] == [*range(120,201,10),190]


def test_idle(boards):
    x,p,w,log = exercise(boards,lambda t,l,r:(0,0),stop=14000)
    assert x["reason"]=="released" and int(log["off"])-int(log["on"])>13000,(x,log)
    assert {r for t,l,r in p} == {-120} and x["echoes"]>96


@pytest.mark.parametrize("fault",list("!ugexbpvn")+["poll","wire","release","expire","drop","stop_ack","stop_tel","replay","write","partial","corrupt"])
def test_abort(boards,fault):
    x,p,w,log=exercise(boards,fault)
    assert x["phase"] in ("LINK_ABORTED","LINK_UNCONFIRMED"),(fault,x,log)
    assert w.count(old.STOP)==1
    if fault not in ("stop_ack","stop_tel"):
        assert not p or p[-1][0]<1550, (fault,log)
    else:
        assert x["phase"]=="LINK_UNCONFIRMED"


@pytest.mark.parametrize("bad", ["GD1", "GD2", "GD3", "other", "tag", "fixed", "ramp", "forward"])
def test_old(boards, profile, bad):
    stm, esp = boards
    other = GROUND if profile == AIR else AIR
    cmd = {"other": other.select, "tag": profile.select.replace(profile.tag, other.tag),
           "fixed": profile.select.replace(profile.tag, "G181D120140500"),
           "ramp": profile.select.replace(profile.tag, "G180D120200M50"),
           "forward": "BV,AS1_W,b=99,s=1,q=1,k=1,p=MXURF090050167"}.get(
               bad, profile.select.replace(profile.wire, bad))
    assert esp(861, cmd) == ["WS 0"]


@pytest.mark.parametrize("mode", ["keyup", "space", "button", "blur", "hidden", "stale", "old_page", "proof"])
def test_page(boards, bridge, tmp_path, mode, profile):
    stm, esp = boards
    page = c25.invoke(bridge, "", "page")
    assert profile.name in page and profile.wire in page and "GD3_HOLD" not in page
    if profile == AIR:
        assert "GD4_D" not in page and "KeyW" not in page and "KeyD" not in page
        assert "오른쪽만 후진" in page and 'value="L"' not in page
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
        def key(code="Key"+profile.key, event="keyDown"):
            c.call("Input.dispatchKeyEvent",type=event,code=code,key=code[-1].lower())
        assert js("peer.onopen();sent.pop()")=="HELLO"
        assert js("document.documentElement.scrollWidth<=innerWidth")
        snap=old.snapshot(esp,861)
        assert snap[profile.wire.lower()] is True
        if mode=="old_page":
            snap["gd3"]=snap.pop(profile.wire.lower())
            js(f"air.click();side.value='{profile.side}';side.onchange()")
            js(f"feed({json.dumps(snap)})")
            assert js("arm.disabled && !sent.length")
            return
        js(f"feed({json.dumps(snap)})")
        assert js("arm.disabled && !sent.length")
        js(f"air.click();side.value='{profile.side}';side.onchange()")
        assert js("!arm.disabled && !sent.length")
        js(f"arm.click();window.dispatchEvent(new KeyboardEvent('keydown',{{code:'Key{profile.key}'}}))")
        key("KeyD" if profile == AIR else "KeyS")
        key("KeyW")
        assert not js("sent.length")
        key()
        choice=js("sent.pop()")
        assert choice == profile.select.replace('k=1,', f"k={snap['k44']},")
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
                    if mode in ("keyup", "proof"): key("Key"+profile.key,"keyUp")
                    if mode=="space": key("Space")
                    if mode=="button": js("document.getElementById('stop').click()")
            return js("sent.shift()||null")
        x,p,w,log=exercise(boards,lambda t,l,r:(0,0),browser=(browser,choice),stop=4100)
        assert x["phase"]=="LINK_ABORTED" and x["reason"]=="released", (x,log)
        assert int(log["changes"])==9 and p[-1][1:]==(profile.left(190),-190)
        assert js("record.result")==("정지 미확인" if mode=="proof" else "수동 종료 · 정지 확인")
        assert js(f"record.mode==='{profile.name}'&&record.pi===false&&record.events.some(z=>z.left==={profile.left(200)}&&z.right===-200&&z.counts.length===2)")
        assert js("!save.disabled&&arm.disabled&&get('more').disabled")
        key()
        assert js("!sent.length")


@pytest.mark.parametrize("value", ["", ",pct=012", ",pct=11", ",pct=21", ",pct=12x", ",pct=14"])
def test_refuse_bad_hold(boards, value, profile):
    stm, esp = boards
    esp(870, profile.select)
    snap = old.snapshot(esp, 880)
    hold = f"BV,{profile.wire}_HOLD,b=99,s=1,q=2,k={snap['k44']},sel=1"
    assert snap["k44"] > 0
    assert "WS 0" in esp(881, hold + value)


@pytest.mark.parametrize("step,reason", [(5, "speed"), (4, "distance")])
def test_limits(boards, step, reason):
    x, p, writes, log = exercise(boards, lambda t,l,r: (step,step), stop=4500)
    assert p and p[-1][0] < 4500 and log["reason"] == reason
    assert writes[-1] == old.STOP


def test_prior_slow_right(boards, profile):
    if profile == AIR:
        # Two counts come back to zero before an operator raises duty.
        def rebound(t, l, r):
            return 0, 2 if t == 5 else -2 if t == 15 else 0
        x, p, writes, log = exercise(boards, rebound, changes={1500:13})
        assert (log["dl"], log["dr"]) == ("0", "0")
        assert p[-1][1:] == (0, -130) and x["reason"] == "released"
        return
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

def test_unpowered_side(boards, profile):
    x, p, writes, log = exercise(boards, "r")
    if profile == AIR:
        assert log["reason"] == "idle_moved" and p[-1][0] <= 900
    else:
        assert log["reason"] == "cancel"
    assert writes[-1] == old.STOP


@pytest.mark.parametrize("fault", ["wrong_left", "wrong_sign"])
def test_misreported_pwm(boards, fault):
    x, p, writes, log = exercise(boards, fault)
    assert p and p[-1][0] < 1100 and x["phase"] == "LINK_ABORTED", (x, log)
    assert x["reason"] in ("link_inputs", "link_tel") and writes[-1] == old.STOP


def test_nonzero_left_cannot_confirm_stop(boards):
    x, _, writes, _ = exercise(boards, "stuck_left", stop=1500)
    assert x["phase"] == "LINK_UNCONFIRMED" and writes[-1] == old.STOP


def test_invalid_air_log():
    row = (b"AIR182,base=72,phase=5,on=100,off=300,end=300,reason=cancel,"
           b"changes=0,last_pm=120,dl=1,dr=0\r\n")
    reader = Monitor()
    reader.usb("test", row)
    assert reader.issues == 1 and reader.ground_end is None
