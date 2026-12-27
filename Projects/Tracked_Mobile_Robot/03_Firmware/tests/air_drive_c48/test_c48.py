"""Native firmware with RAM register stubs. No device access or target toolchain."""
from contextlib import contextmanager
from pathlib import Path
import os
import sys
import subprocess
import json
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "air_link_c44"))
import test_c44 as old
from test_c44 import c25, gate, process, vector
from test_sensor_link_bench import native_fixture

FLAG = "-DTMR_AIR48_ENABLED=1"


@pytest.fixture(scope="module")
def driver():
    yield from build_driver(Path(os.environ.get("TMR_AIR_TEST_CORE", c25.CORE)))


def build_driver(core):
    args = ["cc", FLAG, "-std=gnu11", "-fsyntax-only", "-Wall", "-Werror",
            "-DUSE_HAL_DRIVER", "-DSTM32F446xx", "-I", core / "Inc"]
    for folder in ("STM32F4xx_HAL_Driver/Inc", "STM32F4xx_HAL_Driver/Inc/Legacy",
                   "CMSIS/Device/ST/STM32F4xx/Include", "CMSIS/Include"):
        args += ["-isystem", core.parent / "Drivers" / folder]
    subprocess.run([*args, core/"Src/main.c", core/"Src/uart_mvp_protocol.c"], check=True)
    with native_fixture(core, "cc") as base:
        root = base.parent
        hal = (HERE.parent / "sensor_link_host_fixture.c").read_text()
        hal = hal.replace("#include \"main.h\"", """#include "main.h"
static TIM_HandleTypeDef htim4={.Instance=TIM4};
static unsigned compare[3], inject_write;
static int freeze;
static void inject_dma(void);
static void set_pwm(unsigned ch, unsigned value)
{
    assert(ch==1 || ch==2);
    assert(value==0 || value==90);
    compare[ch]=value;
    assert(!compare[1] || !compare[2]);
    if (value && inject_write==1) ++compare[ch];
    if (value && inject_write==2) inject_dma();
}
#define __HAL_TIM_GET_COMPARE(t,c) compare[c]
""")
        hal = hal.replace("assert((v) == 0U)", "set_pwm(c,v)")
        hal = hal.replace("assert(0); return HAL_ERROR;", "assert(t==&htim4); return HAL_OK;")
        hal = hal.replace("assert(level == GPIO_PIN_RESET);", "(void)level;")
        hal = hal.replace("assert(!running);\n    ms +=", "assert(!running || delay==1);\n    ms +=")
        (root/"air_hal.c").write_text(hal + "\nstatic void inject_dma(void){++s_adc_dma_completed_blocks;}\n")
        adc = (HERE.parent/"k1_voltage_c24/cases.inc").read_text()
        (root/"cases.inc").write_text(adc.replace("111100, 222200, 333300, 409500",
                                                 "204900, 204800, 209000, 210000"))
        exe = root/"driver"
        subprocess.run(["cc", FLAG, "-std=c11", "-Wall", "-Werror", "-O1", "-fsanitize=undefined",
                        "-fno-sanitize-recover=all", "-I", root, "-I", HERE.parent,
                        "-I", HERE.parent/"k1_voltage_c24", "-I", core/"Src",
                        HERE/"stm.c", core/"Src/k1_voltage.c", "-o", exe], check=True)
        yield exe


@pytest.fixture(scope="module")
def bridge(gate):
    return build_bridge(gate, 99)


@pytest.fixture(scope="module")
def next_bridge(gate):
    return build_bridge(gate, 100)


def build_bridge(gate, boot):
    root = gate.parent
    unit = (root/"gate.c").read_text().split("#define main read_c25")[0]
    esp = c25.pc.ESP.parent
    main = (old.HERE/"esp.c").read_text()
    assert main.count("s_boot_id = 99;") == 1
    main = main.replace("s_boot_id = 99;", f"s_boot_id = {boot};")
    # Keep the C-44 UART fixture, with a read-only probe for the restart latch.
    probe = "if (*op == '?') {"
    assert main.count(probe) == 1
    main = main.replace(probe, """if (*op == '=') {
            printf("%s %u %u\\n", pair41.state ? pair41.state : "-",
                   (unsigned)pair41.stm, (unsigned)s_boot_id);
        } else if (*op == '~') {
            puts(pair41.restart ? "RESTART" : "NO_RESTART");
        } else """ + probe)
    exe = root / f"air_{boot}"
    source = exe.with_suffix(".c")
    source.write_text(unit + main)
    subprocess.run([*c25.FLAGS, FLAG, "-Wno-unused-function", "-I", esp, "-I", c25.HERE,
                    source, *sorted(esp.glob("wifi_control_*.c")), "-o", exe],
                   check=True, timeout=25)
    return exe


@pytest.fixture
def boards(driver, bridge, request):
    with session(driver, bridge, getattr(request, "param", None) == "c51") as pair:
        yield pair


@contextmanager
def session(driver, bridge, edge=False):
    """Use the same pairing handshake for both sides of a host comparison."""
    with process(driver) as stm, process(bridge) as esp:
        assert esp(500) == ["\x18"]
        assert esp(600) == ["\x18", "DISARM,seq=70"]
        ack, = stm(50,"DISARM,seq=70")
        assert esp(610,ack) == ["PING,seq=71"]
        pong, = stm(70,"PING,seq=71")
        assert not esp(630,pong)
        if edge:
            # Two forward left counts and one reverse right count on the J7 edge.
            for tick, op in enumerate("mmq", 80):
                assert not stm(tick, op)
        for t in (100,200,300):
            rows = stm(t,"#")
            for line in rows:
                for reply in esp(t+550,line):
                    assert reply.startswith("E41,AIR048,")
                    stm(t+10,reply)
        if edge:
            assert any("left_count=2,right_count=-1," in line and
                       "left_cps=0,right_cps=0," in line for line in rows)
        snap = old.snapshot(esp,860)
        assert snap.get("drive") and snap["k44"]==1, snap
        yield stm, esp


def select(side="L",ticket=1):
    return old.select(side,ticket).replace("BV,LINK","BV,AS1_W")


def test_pair(boards):
    stm, esp = boards
    ok, line = esp(862, select())
    assert ok == "WS 1" and line.startswith("SEL,AS1,")
    echo, = stm(320,line)
    assert echo.startswith("ECHO,AS1,")


def exercise(boards, side="L", fault="", browser=None, arm_boundary=None):
    stm, esp = boards
    on = []
    pending = None
    feedback = []
    steps = []
    q = 1
    sample = None
    adc_at, order = arm_boundary or (None, None)
    select_at = {None: 320, 400: 360, 500: 380}[adc_at]
    for t in range(320, 9200, 10):
        if fault=="poll" and t in (1380,1390):
            continue
        now = t+550
        outputs = []
        if t == select_at:
            outputs += esp(now, browser[1] if browser else select(side))
            if browser:
                browser[0](t,dict(kind='pv_ack',boot=99,session=1,q=1,accepted=True))
        if t % 50 == 0:
            sample = old.snapshot(esp,now)
            if browser:
                cmd = browser[0](t,sample)
                if cmd:
                    assert cmd.startswith("BV,AS1_HOLD"),cmd
                    q+=1
                    outputs += esp(now,cmd)
                    browser[0](t,dict(kind='pv_ack',boot=99,session=1,q=q,accepted=True))
            if sample["phase"] in ("LINK_OK","LINK_ABORTED","LINK_UNCONFIRMED"):
                return sample,on,steps,stm.status
            if not browser and sample["phase"]=="LINK" and sample.get("k44") and t%100==0:
                if t >= 1400 and fault=="release":
                    q+=1
                    outputs += esp(now,f"BV,RELEASE,b=99,s=1,q={q},sel=1")
                elif not (t>=1400 and fault=="expire"):
                    q+=1
                    outputs += esp(now,f"BV,AS1_HOLD,b=99,s=1,q={q},k={sample['k44']},sel=1")
        for line in feedback:
            if fault=="drop" and line.startswith("ECHO,") and t>=1400:
                continue
            if fault=="stop_ack" and line.startswith("ACK,"):
                continue
            if fault=="stop_tel" and old.STOP in steps and line.startswith("TEL,"):
                continue
            outputs += esp(now,line)
        outputs += esp(now)
        if fault=="after_rest" and pending and pending.startswith("REST,"):
            feedback = stm(t,"m")
        elif t == 1400 and fault.startswith("run:"):
            feedback = stm(t, fault[4:])
        elif t == adc_at:
            assert stm.status[:2] == ["2", "1"]  # active ARM
            feedback = stm(t, order)
            assert any(line.startswith(f"TEL,t_ms={t},state=ARMED,") for line in feedback)
        else:
            feedback = stm(t, "#" if t%100 == 0 else ".")
        if t==600 and fault in ("w","z","f"):
            feedback += stm(t+1,fault)
        if t==780 and fault=="partial":
            feedback += stm(t+1,"c")
        if t==1400 and fault=="stall":
            feedback += stm(t+1,"f")
        if t==1400 and len(fault)==1 and fault not in ("w", "z", "c"):
            feedback += stm(t+1,fault)
        # Delay delivery of ARM. Place the next S41 opportunity before a
        # post-trip DISARMED TEL, as observed on the C-54 capture.
        if adc_at == 500 and pending and pending.startswith("ARM,") and t < 490:
            assert not outputs and stm.status[2:4] == ["0", "0"]
            continue
        if pending and not pending.startswith("E41,"):
            if t>=1400 and fault=="lost_wire":
                pass
            elif pending==old.STOP:
                feedback += stm(t,"$")
            elif t>=1400 and fault=="replay" and pending.startswith("KEEP"):
                feedback += stm(t,pending)
                feedback += stm(t,pending)
            elif fault=="lost_rest" and pending.startswith("REST,"):
                pass
            else:
                feedback += stm(t,pending)
        assert "WS 0" not in outputs, (t, outputs, stm.status,esp.status,sample)
        writes=[o for o in outputs if o!="\x18" and not o.startswith("WS ")]
        assert len(writes)<=1
        pending = writes[0] if writes else None
        if pending and not pending.startswith("E41,"):
            steps.append(pending)
        if stm.status[2:4] != ["0","0"]:
            assert stm.status[2:4] == (["90","0"] if side=="L" else ["0","90"])
            on.append(t)
    raise AssertionError((stm.status,esp.status,sample,steps[-2:]))


def end_fields(stm):
    row, = stm(9000, "?")
    assert row.startswith("AIR48,")
    fields = dict(field.split("=") for field in row.split(",")[1:])
    # The PC reader must accept exactly what the C logger produced.
    sys.path.insert(0, str(HERE.parents[2] / "04_PC_Serial_Control/tools"))
    try:
        from monitor_c46 import Monitor
    finally:
        sys.path.pop(0)
    reader = Monitor()
    reader.usb("2026-12-26T00:00:00.000+09:00", (row + "\r\n").encode())
    assert reader.issues == 0
    assert {k: str(reader.air_end["air_" + k]) for k in fields} == fields
    return fields


@pytest.mark.parametrize("adc_at", [500, 400])
@pytest.mark.parametrize("order", ["=", "%", "@"], ids=["published", "irq", "ndtr"])
def test_c54_arm_adc_boundary(boards, adc_at, order):
    """The old C-54 replay (9dac9fe0) aborted before PWM on % and @."""
    result, on, steps, status = exercise(boards, arm_boundary=(adc_at, order))
    assert result["proof47"]["stage"] == 3 and steps.count(old.STOP) == 1
    assert result["phase"] == "LINK_OK" and len(on) == 500
    assert int(status[6]) - int(status[5]) == 5000 and status[2:4] == ["0", "0"]
    log = end_fields(boards[0])
    assert log["sync"] == ("0" if order == "=" else "1")
    assert log["reason"] == "done" and log["pub"] == log["dma"]


@pytest.mark.parametrize("order,reason", [
    ("%V", "voltage"), ("%R", "adc_invalid"), ("%X", "adc_channel"), ("%D", "dma_gap"),
    ("%C", "block_changed"), ("%T", "adc_gap"), ("@M", "dma_pending"),
])
def test_c55_bad_boundary(boards, order, reason):
    result, on, steps, status = exercise(boards, arm_boundary=(400, order))
    assert not on and status[1:7] == ["0", "0", "0", reason, "0", "0"]
    assert result["phase"] == "LINK_ABORTED" and steps.count(old.STOP) == 1
    log = end_fields(boards[0])
    assert log["phase"] == "2" and log["end"] == "400" and log["reason"] == reason
    assert log["sync"] == "0" and log["on"] == log["off"] == "0"
    assert log["pub"] == ("4" if order == "%X" else "3")
    assert log["dma"] == {"%D": "5", "@M": "3"}.get(order, "4")
    assert log["ndtr"] == ("1400" if order == "%C" else "2800")


@pytest.mark.parametrize("order,reason", [("%", "done"), ("@", "dma_pending"), ("%X", "adc_channel")])
def test_c55_running_boundary(boards, order, reason):
    result, on, steps, status = exercise(boards, fault="run:" + order)
    assert on and status[1:5] == ["0", "0", "0", reason]
    assert result["proof47"]["stage"] == 3 and steps.count(old.STOP) == 1
    log = end_fields(boards[0])
    if reason == "done":
        assert log["sync"] == "1" and result["phase"] == "LINK_OK" and len(on) == 500
    else:
        assert log["sync"] == "0" and result["phase"] == "LINK_ABORTED"
        assert max(on) < 1400 and log["off"] == log["end"] == "1400"


@pytest.mark.parametrize("side", ["L","R"])
def test_forward(boards,side):
    result,on,steps,status=exercise(boards,side)
    assert result["phase"]=="LINK_OK", (result["reason"],result["echoes"],status,steps[-2:])
    assert result["proof47"]["stage"]==3 and steps[-1]==old.STOP
    assert any(row.startswith("REST,AS1,") for row in steps)
    assert len(on)==500 and on[-1]-on[0]==4990
    assert int(status[6])-int(status[5])==5000 and status[2:4]==["0","0"]


@pytest.mark.parametrize("boards", ["c51"], indirect=True)
@pytest.mark.parametrize("fault", ["", "o", "q"])
def test_left_after_c51_power_edge(boards, fault):
    """A settled +2/-1 is a valid baseline. Any new right count must stop the trial."""
    result, on, steps, status = exercise(boards, "L", fault=fault)
    assert on and status[1:4] == ["0", "0", "0"]
    assert result["proof47"]["stage"] == 3 and steps.count(old.STOP) == 1
    if fault:
        assert result["phase"] == "LINK_ABORTED" and status[4] == "idle_moved"
        assert max(on) <= 1400
    else:
        assert result["phase"] == "LINK_OK"
        assert int(status[6]) - int(status[5]) == 5000


@pytest.mark.parametrize("fault,reason", [
    ("!", "estop"), ("r", "reverse"), ("o", "idle_moved"), ("u", "usb_loss"),
    ("v", "voltage"), ("g","gyro_fault"), ("p","output"), ("x","adc_channel"),
    ("n","encoder"), ("d","dma_half"), ("e","uart"), ("s","speed"),
    ("a","arm"), ("b","adc_hw"), ("w","output"), ("z","dma_half"), ("f","no_start"),
    ("t","dma_range"), ("k","dma_range"), ("l","adc_age"), ("2","gyro_age"), ("y","dma_pending"),
    ("stall","stalled"), ("j","distance"), ("h","voltage"), ("i","adc_gap"),
    ("poll","poll_gap"), ("partial","first_keep"), ("replay","request"),
    ("expire","cancel"), ("release","cancel"), ("drop","cancel"),
])
def test_abort(boards,fault,reason):
    result,on,steps,status=exercise(boards,fault=fault)
    assert result["phase"]=="LINK_ABORTED", (result["reason"],status)
    assert status[4]==reason and status[1:4]==["0","0","0"], status
    assert steps.count(old.STOP)==1
    assert not on or max(on)<=1700
    if fault in ("w","z"):
        assert not on
    if fault=="f":
        assert len(on)==50


@pytest.mark.parametrize("fault", ["stop_ack","stop_tel"])
def test_no_false_confirmation(boards,fault):
    result,_,_,status=exercise(boards,fault=fault)
    assert result["phase"]=="LINK_UNCONFIRMED"
    assert result["proof47"]["stage"]<3
    assert status[2:4]==["0","0"]


@pytest.mark.parametrize("verb", ["LINK","AIR","GROUND","HOLD","AS1_HOLD","AS1_WX"])
def test_no_legacy_or_unguarded(boards,verb):
    stm,esp=boards
    assert esp(862,select().replace("AS1_W",verb)) == ["WS 0"]
    assert esp.status[0]=="0" and stm.status[2:4]==["0","0"]


@pytest.mark.parametrize("change", ["esp","stm","tag","tick","session","mode","reverse","both","raw","cut"])
def test_corrupt_first_ticket(boards,change):
    stm,esp=boards
    _,line=esp(862,select())
    fields=line.split(",")
    col={"esp":2,"stm":3,"tick":-1,"session":4}
    if change in col:
        fields[col[change]]="00000000"
    line=",".join(fields)
    if change=="tag":
        line=line.replace("0143","0144")
    if change=="mode":
        line=line.replace("AS1","DS1")
    if change=="reverse":
        line=line.replace("LF090","LR090")
    if change=="both":
        line=line.replace("LF090","BF090")
    if change=="raw":
        line="ARM,seq=72"
    if change=="cut":
        line=line[:-1]
    assert not any(x.startswith("ECHO") for x in stm(320,line))
    assert stm.status[1:4]==["0","0","0"]


def test_prior_stm_never_accepts_air(old_driver,bridge):
    with process(old_driver) as stm,process(bridge) as esp:
        assert esp(500)==["\x18"]
        esp(600)
        ack,=stm(50,"DISARM,seq=70")
        esp(610,ack)
        pong,=stm(70,"PING,seq=71")
        esp(630,pong)
        for t in (100,200,300):
            for line in stm(t,"#"):
                assert not esp(t+550,line)
        assert not old.snapshot(esp,860).get("k44")
        assert esp(862,select())==["WS 0"]


@pytest.fixture(scope="module")
def old_driver():
    with old.prior.adc_host(c25.CORE, old.HERE / "stm.c") as exe:
        yield exe


def offline_page(bridge):
    page=c25.invoke(bridge,"","page")
    assert "C-48" in page and "test44L" not in page
    mock="""<script>
    window.clock=320;
    Object.defineProperty(performance,'now',{value:()=>clock});
    window.sent=[];
    window.WebSocket=class{
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){this.readyState=3}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    </script>"""
    return page.replace("<script>", mock+"<script>", 1)


@pytest.mark.parametrize("mode", ["release","space","blur","stale","full","proof"])
def test_live_browser(boards,bridge,tmp_path,mode):
    stm,esp=boards
    with c25.Chrome(tmp_path) as c:
        c.page(offline_page(bridge))
        c.resize(360,820)
        js=c.evaluate
        def key(event,code="KeyW"):
            c.call("Input.dispatchKeyEvent",type=event,code=code,key="w" if code=="KeyW" else " ")
        assert js("peer.onopen();sent.pop()")=="HELLO"
        assert js("document.documentElement.scrollWidth<=innerWidth")
        snap=old.snapshot(esp,861)
        js(f"feed({json.dumps(snap)});air.click();side.value='L';side.onchange()")
        assert js("!arm.disabled && !sent.length"),snap
        key("keyDown")
        assert js("arm.click();arm.disabled && !sent.length")
        key("keyUp")
        js("arm.click();window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW'}))")
        assert not js("sent.length")
        key("keyDown")
        choice=js("sent.pop()")
        assert choice==select(ticket=snap["k44"]),js("[result.textContent,document.hasFocus(),pressed,held,document.hidden,ready()]")
        if mode in ("full","proof"):
            def browser(t,x):
                if x and x.get("phase")=="LINK_OK" and mode=="proof":
                    x["proof47"]["second"]+=1
                return js(f"clock={t};feed({json.dumps(x)});sent.pop()||null")
            result,on,steps,status=exercise(boards,browser=(browser,choice))
            assert result["phase"]=="LINK_OK" and len(on)==500, (result,status)
            expected="완료 · 정지 확인" if mode=="full" else "정지 미확인"
            assert js("result.textContent")==expected
            assert js("!save.disabled && record.events.length>20 && arm.disabled")
            return
        if mode=="release":
            key("keyUp")
        if mode=="space":
            key("keyDown","Space")
        if mode=="blur":
            js("window.dispatchEvent(new Event('blur'))")
        if mode=="stale":
            js("clock+=201;tick()")
        assert js("sent.splice(0)") == ["BV,RELEASE,b=99,s=1,q=2,sel=1"]
        key("keyDown")
        assert not js("sent.length")


def test_lost_wire_after_output(boards):
    result,on,steps,status=exercise(boards, fault="lost_wire")
    assert result["phase"]=="LINK_UNCONFIRMED"
    assert status[4]=="lease" and status[1:4]==["0","0","0"]
    assert 1400 < max(on) < 1700 and steps.count(old.STOP)==1


def test_missing_rest_echo_is_not_success(boards):
    result,on,steps,status=exercise(boards,fault="lost_rest")
    assert len(on)==500 and any(s.startswith("REST,") for s in steps)
    assert result["phase"]=="LINK_ABORTED" and status[2:4]==["0","0"]


@pytest.mark.parametrize("fault", ["!","x","v","g","b","p"])
def test_gate_before_select(boards,fault):
    stm,esp=boards
    _,line=esp(862,select())
    stm(320,fault)
    assert not any(s.startswith("ECHO") for s in stm(330,line))
    assert stm.status[1:4]==["0","0","0"]


def test_disarm_in_same_poll(boards):
    stm,esp=boards
    _,line=esp(862,select())
    lines=stm(320,"&"+line)
    assert not any(s.startswith("ECHO") for s in lines)
    assert any(s.startswith("ACK,seq=4167,type=DISARM") for s in lines)
    assert stm.status[1:4]==["0","0","0"]


def test_movement_after_rest_vetoes_done(boards):
    result,on,steps,status=exercise(boards,fault="after_rest")
    assert result["phase"]=="LINK_ABORTED" and len(on)==500
    assert status[4]=="moved_after_rest" and status[1:4]==["0","0","0"]
    assert steps.count(old.STOP)==1

def test_s0_release_keeps_latch_without_reset(boards):
    stm, esp = boards
    stm(320, "!")
    stm(330, "~")
    reply = stm(340, "ESTOP_RESET,seq=72")
    assert any("type=ESTOP_RESET,code=SENSOR_LINK_ONLY" in line for line in reply)
    reply = stm(400, "#")
    assert any("ESTOP_LATCHED" in line for line in reply)
    for line in reply:
        esp(950, line)
    assert not old.snapshot(esp,951).get("k44")
    assert stm.status[1:4] == ["0","0","0"]


@pytest.mark.parametrize("event", ["changed_boot", "time_backwards"])
def test_single_board_restart_inhibits_selection(boards,event):
    stm, esp = boards
    assert esp(861, "~") == ["NO_RESTART"]
    if event == "changed_boot":
        esp(862, old.prior.msg(315,12).replace("SENSOR", "AIR048"))
    else:
        tel, = (r for r in stm(400, "#") if r.startswith("TEL,"))
        assert "t_ms=400," in tel
        esp(950, tel.replace("t_ms=400,", "t_ms=100,"))
    assert esp(955, "~") == ["RESTART"]
    # Even the previous peer cannot re-open a session through another S41.
    esp(956, old.prior.msg(330,11).replace("SENSOR","AIR048"))
    assert esp(957, "~") == ["RESTART"]
    assert not old.snapshot(esp,958).get("k44")
    assert esp(959, select()) == ["WS 0"]
    assert stm.status[1:4] == ["0","0","0"]
