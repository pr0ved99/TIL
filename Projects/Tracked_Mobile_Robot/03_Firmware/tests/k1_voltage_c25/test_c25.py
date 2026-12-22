"""PC only. Use the recorded ADC means and the real USART1, ESP32 and browser code."""
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
DATA = TESTS.parents[1] / "assets/logs/pcb_design/2026-12-22_first_board"
sys.path[:0] = [str(TESTS), str(TESTS / "esp_duty_firmware_candidate"), str(DATA)]
from test_sensor_link_bench import CORE, native_fixture
from replay_k1_states import UP, DOWN, replay
from esp_duty_browser_candidate.browser import Chrome
import pc

FLAGS = ["cc", "-std=c11", "-O1", "-Wall", "-Werror",
         "-fsanitize=undefined", "-fno-sanitize-recover=all"]


@pytest.fixture(scope="module")
def stm():
    with native_fixture(CORE, "cc") as executable:
        root = executable.parent
        subprocess.run([*FLAGS, "-I", root, "-I", TESTS, "-I", TESTS/"k1_voltage_c24",
                        HERE/"stm_host.c", CORE/"Src/k1_voltage.c", "-o", root/"sender"],
                       check=True, timeout=20)
        yield root/"sender"


@pytest.fixture(scope="module")
def esp(tmp_path_factory):
    # Keep production tasks through the UART/HTTP boundary. Supply the existing
    # host adapter's clock, locks and HTTP stubs, not its historical test cases.
    root = tmp_path_factory.mktemp("c25")
    original = pc.ESP.read_text()
    for profile in (1, 0):
        src = original.replace("#define TMR_ESP_DUTY_BENCH_ENABLED 1U",
                               f"#define TMR_ESP_DUTY_BENCH_ENABLED {profile}U")
        unit = pc.native(src, pc.owner.host(src), preview=False)
        unit = unit[:unit.index("static void reset_fixture(void)")]
        unit = unit.replace("#define httpd_resp_set_type",
            "#define httpd_resp_send_chunk(a,b,c) ((void)(b), ESP_OK)\n#define httpd_resp_set_type")
        (root/"esp.c").write_text(unit + (HERE/"esp_host.c").read_text())
        subprocess.run([*FLAGS, "-Wno-unused-function", "-I", pc.ESP.parent, root/"esp.c",
                        *sorted(pc.ESP.parent.glob("wifi_control_*.c")), "-o", root/f"esp{profile}"],
                       check=True, timeout=25)
    return root/"esp1"


def invoke(program, text="", *args):
    return subprocess.check_output([program, *args], input=text, text=True, timeout=20)


def tel(ms=100):
    return (f"TEL,t_ms={ms},state=FAULT,reason=ESTOP_ACTIVE,command_age_ms=4294967295,"
            "last_seq=7,vx_mmps=0,w_mradps=0,left_pwm=0,right_pwm=0,left_cps=0,right_cps=0,"
            f"encoder_valid=1,encoder_t_ms={ms},left_count=0,right_count=0,encoder_arm_valid=0,"
            "encoder_arm_seq=0,batt_mv=0,drop=0,err=0")


def k1(seq=1, ms=100, up=12599611, down=11721, state="J7_ONLY", reason="-", valid=1):
    return (f"K1,seq={seq},ms={ms},valid={valid},j7_uv={up},j8_uv={down},"
            f"state={state},reason={reason}")


def snapshots(esp, *lines):
    return [json.loads(row) for row in invoke(esp, "\n".join(lines)+"\n").splitlines()]


def test_c22_through_both_boards(stm, esp):
    samples, expected, times = [], [], []
    for result, row in replay(DATA/"adc_k1_relay_202419.log"):
        fields = [int(Decimal(row[key])*100) for key in
                  ("pa4_counts", "vrefint_counts", "pb0_counts")]
        seq, ms = int(row["seq"]), int(row["board_ms"])
        samples.append(" ".join(map(str, (seq, ms, *fields))))
        times.append(ms)
        expected.append(dict(seq=seq, ms=ms, age_ms=0, valid=True,
                             j7_uv=int(Decimal(row[UP])*1000000),
                             j8_uv=int(Decimal(row[DOWN])*1000000),
                             state=result.state, reason=result.reason or "-"))
    wire = invoke(stm, "\n".join([str(times[0]-100), *samples])+"\n").splitlines()
    assert len(wire) == 5179 and max(map(len, wire)) + 2 < 128
    lines = [part for t, record in zip(times, wire, strict=True)
             for part in (f"@{t}", tel(t), record, "?")]
    statuses = snapshots(esp, *lines)
    assert [s["k1"] for s in statuses] == expected
    assert all(s["tel_count"] == n and s["batt_mv"] is None and not s["battery_available"]
               for n, s in enumerate(statuses, 1))


def test_between_two_trial_replies(esp):
    invoke(esp, "", "interleave")


@pytest.mark.parametrize("bad", [
    "K1", "K1,", k1()+",seq=9", k1()+",", k1().replace("ms=100", "ms=-2"),
    k1(seq=4294967296), k1(seq="01"), k1(state="NOT_A_STATE"),
    k1(state="INVALID"), k1(valid=2), k1(valid=0), k1(up=16000001),
    k1(reason='x"'), k1(reason="j8_only"), k1().replace("j7_uv", "j8_uv"),
    k1().replace("ms=100", "ms=1\x00"), "K1,"+"X"*520, "TEL,broken"
])
def test_corrupt_input_hides_previous_sample(esp, bad):
    before, after = snapshots(esp, tel(), k1(), "?", bad, "?")
    assert before["k1"]["valid"] and after["k1"] is None
    assert before["tel_count"] == after["tel_count"] == 1


def test_freshness_gap_reboot_and_wrap(esp):
    rows = snapshots(esp, "?", tel(), k1(), "?", "@299", "?", "@300", "?",
                     "@400", tel(300), k1(3,300), "?", k1(4,400), "?",
                     k1(4,400), "?", k1(3,300), "?", tel(11), "?",
                     k1(1,12), "?", "@901", "?", tel(42), "?")
    assert [x["k1"] is not None for x in rows] == [
        False, True, True, False, False, True, False, False, False, True, False, False]
    assert rows[2]["k1"]["age_ms"] == 299 and rows[-2]["stm_stale"]
    assert rows[8]["stm_t_ms"] == 11
    wrap = snapshots(esp, tel(4294967250), k1(4294967295,4294967250), "?",
                     tel(54), k1(0,54), "?")
    assert [s["k1"]["seq"] for s in wrap] == [4294967295, 0]


@pytest.mark.parametrize("scenario,reason", [
    ("zero_ref", "zero_vrefint"), ("missed", "missed_block"),
    ("timer_lost", "block_timeout"), ("stream_off", "adc_or_dma_error"),
    ("adc_start", "adc_dma_start"), ("timer_start", "tim2_start"),
    ("wrong_position", "block_changed"), ("delayed", "discontinuity")
])
def test_firmware_faults(stm, esp, scenario, reason):
    wire = invoke(stm, "", scenario).splitlines()
    line, = [r for r in wire if r.startswith("K1,") and r.endswith("reason="+reason)]
    assert "valid=0,j7_uv=4294967295,j8_uv=4294967295" in line
    ms = int(line.split(",")[2].split("=")[1])
    invalid, expired = snapshots(esp, tel(ms), line, "?", "@300", "?")
    data = invalid["k1"]
    assert not data["valid"] and data["reason"] == reason
    assert data["j7_uv"] is None and data["j8_uv"] is None
    assert expired["k1"] is None


def test_real_gyro_tel_k1_and_inhibition(stm, esp):
    # Forward the sensor records from the installed main loop on the host.
    wire = invoke(stm, "", "both_high").splitlines()
    assert any("type=ARM,code=SENSOR_LINK_ONLY" in l for l in wire)
    assert any("type=CMD,code=SENSOR_LINK_ONLY" in l for l in wire)
    assert any("type=ARM,code=ESTOP_LATCHED" in l for l in wire)
    lines = [r for r in wire if r.startswith(("IMU_GYRO,", "TEL,", "K1,"))]
    row, = snapshots(esp, *lines, "?")
    assert row["tel_count"] == sum(l.startswith("TEL,") for l in lines)
    assert row["gyro"] and row["k1"]["state"] == "BOTH_HIGH"
    assert row["left_pwm"] == row["right_pwm"] == 0
    assert row["state"] == "FAULT" and row["reason"] == "ESTOP_ACTIVE"


def test_status_size_and_timestamps(esp):
    # Exercise 64-bit counts, long voltage and gyro fields, and capacity checks.
    full = tel(4294967295).replace("last_seq=7","last_seq=4294967295")
    full = full.replace("_count=0", "_count=-9223372036854775808")
    full = full.replace("drop=0,err=0","drop=4294967295,err=4294967295")
    gyro = ("IMU_GYRO,rx_ms=4294967295,seq=255,x_mrad_s=-64000,"
            "y_mrad_s=-64000,z_mrad_s=-64000")
    valid, skew = snapshots(esp, "@429496729500", full, gyro,
                            k1(4294967295,4294967295,16000000,16000000,"PENDING","voltage_step"),
                            "?", tel(299), "?")
    assert valid["gyro"] and valid["k1"]["j7_uv"] == 16000000
    assert skew["k1"] is None and skew["stm_connected"]


@pytest.mark.parametrize("profile", [1, 0])
def test_browser(esp, tmp_path, profile):
    page = invoke(esp.with_name(f"esp{profile}"), "", "page")
    opening, low, high, fault = snapshots(esp, "?", tel(), k1(up=0,down=0,state="BOTH_LOW"),
        "?", tel(200), k1(2,200,12599611,12581555,"BOTH_HIGH"), "?",
        k1(2,205,4294967295,4294967295,"INVALID","adc_or_dma_error",0), "?")
    # No device sockets. Only the WebSocket endpoint and the clock are simulated.
    stub = """<script>
    window.sent=[];
    window.WebSocket=class {
      static OPEN=1;
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    window.view=()=>['k-up','k-down','k-state','k-info'].map(id=>document.getElementById(id).textContent);
    </script>"""
    with Chrome(tmp_path) as chrome:
        chrome.page(page.replace("<script>",stub+"<script>",1))
        js = chrome.evaluate
        js("peer.onopen()")
        def feed(row):
            return js(f"feed({json.dumps(row)});view()")
        assert feed(opening)[:2] == ["—","—"]
        assert feed(low)[:2] == ["0.000 V","0.000 V"]
        assert feed(high)[:3] == ["12.600 V","12.582 V","전단·후단 고전압"]
        for w in (360, 1000):
            chrome.resize(w, 820)
            assert js("document.querySelector('#k1').scrollWidth<=document.querySelector('#k1').clientWidth")
        bad = feed(fault)
        assert bad[:2] == ["—","—"] and "adc_or_dma_error" in bad[-1]
        feed(low)
        assert js("new Promise(resolve=>setTimeout(()=>resolve(view()),350))")[:2] == ["—","—"]
        assert js("document.getElementById('k-info').title") == ""
        assert feed(low)[:2] == ["—","—"]  # same frame does not renew the display
        feed(high)
        assert js("peer.onclose();view()")[:2] == ["—","—"]
        assert js("sent.every(s=>s==='HELLO')")
