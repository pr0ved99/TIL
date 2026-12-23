"""Run with check.py so that both hosts use exactly the code in the guide."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "k1_voltage_c25"))
import test_c25 as c25
from adc_link_host import adc_host

sys.path.insert(0, str(HERE.parents[2] / "04_PC_Serial_Control/tools"))


@pytest.fixture(scope="module")
def board():
    with adc_host(c25.CORE, HERE / "stm.c") as exe:
        yield exe


@pytest.fixture(scope="module")
def web(tmp_path_factory):
    pc = c25.pc
    root = tmp_path_factory.mktemp("startup")
    src = pc.ESP.read_text()
    unit = pc.native(src, pc.owner.host(src), preview=False)
    unit = unit[:unit.index("static void reset_fixture(void)")]
    unit = unit.replace("#define httpd_resp_set_type",
        "#define httpd_resp_send_chunk(a,b,c) ((void)(b), ESP_OK)\n#define httpd_resp_set_type")
    (root / "main.c").write_text(unit + (HERE / "esp.c").read_text())
    subprocess.run([*c25.FLAGS, "-Wno-unused-function", "-I", pc.ESP.parent,
                    "-I", c25.HERE, root / "main.c", *sorted(pc.ESP.parent.glob("wifi_control_*.c")),
                    "-o", root / "startup"], check=True, timeout=25)
    return root / "startup"


def run(board, case, data=b""):
    return subprocess.check_output([board, case], input=data, timeout=8)


def trace(web, lines):
    text = c25.invoke(web, "\n".join([*lines, "?"]) + "\n")
    *frames, last = text.splitlines()
    return frames, json.loads(last)


def test_error_sources(board):
    data = run(board, "rx")
    assert b"err=7,tx=1,reject=1,ring=1,irq=2,line=1,armerr=1" in data
    assert b"fe=1,ne=1,ore=1,pe=0,waits=1" in data


def test_terminal_write_failure(web):
    commands, status = trace(web, ["!", "@500", "@600", "@5000", c25.tel(), "@5100", c25.tel(200)])
    assert status["startup_state"] == "FAILED" and status["startup_reason"] == "line cancel TX failed"
    assert len(commands) == 1


TIMEOUT = ["@500", "@600", "@1100", "@1600", "@2100"]


@pytest.mark.parametrize("delay", [0, 3419, 3840, 4610, 13320])
def test_stopped_peer_delays(board, web, delay):
    # Delay relative to the ESP clock. Use actual STM32 DISARM and PING replies.
    if delay:
        lines = [*TIMEOUT, f"@{delay}", c25.tel(283), f"@{delay+100}", c25.tel(383)]
        commands, waiting = trace(web, lines[:-1])
        assert waiting["startup_state"] == "WAIT_LINK" and commands.count("DISARM,seq=70") == 3 and len(commands) == 7
        lines += [f"@{delay+600}", f"@{delay+700}"]
        seq = 72
    else:
        lines, seq = TIMEOUT[:2], 70
    frames, pending = trace(web, lines)
    assert pending["startup_state"] == "WAIT_DISARM_ACK"
    assert frames[-1] == f"DISARM,seq={seq}"
    ack = run(board, "exchange", ("\n".join(frames[-2:]) + "\n").encode()).decode().strip()
    assert ack.startswith(f"ACK,seq={seq},type=DISARM,")
    frames, pending = trace(web, [*lines, ack])
    assert pending["startup_state"] == "WAIT_PONG" and frames[-1] == f"PING,seq={seq+1}"
    pong = run(board, "exchange", (frames[-1] + "\n").encode()).decode().strip()
    frames, final = trace(web, [*lines, ack, pong])
    assert final["startup_state"] == "READY"
    assert final["startup_reason"] == ("no matching DISARM ACK" if delay else "-")
    assert all(line == "\x18" or line.startswith(("DISARM,seq=", "PING,seq=")) for line in frames)


@pytest.mark.parametrize("unsafe", [
    c25.tel(200).replace("left_pwm=0", "left_pwm=1"),
    c25.tel(200).replace("right_cps=0", "right_cps=1"),
    c25.tel(200).replace("encoder_valid=1", "encoder_valid=0"),
    c25.tel(200).replace("FAULT", "ARMED"), c25.tel(100),
])
def test_no_recovery_from_ineligible_peer(web, unsafe):
    frames, result = trace(web, [*TIMEOUT, "@3000", c25.tel(), "@3100", unsafe, "@4000"])
    assert result["startup_state"] == "WAIT_LINK" and len(frames) == 7


def test_stm_first_preserves_reported_count(web):
    tel = c25.tel(3419).replace("err=0", "err=1198")
    _, row = trace(web, ["@500", "@600", "ACK,seq=70,type=DISARM,t_ms=3220",
                         "PONG,seq=71,t_ms=3320", tel])
    assert row["startup_state"] == "READY" and row["err"] == 1198


def test_initial_pong_timeout(web):
    lines = [*TIMEOUT[:2], "ACK,seq=70,type=DISARM,t_ms=10", *TIMEOUT[2:]]
    assert trace(web, lines)[1]["startup_state"] == "WAIT_LINK"
    lines += ["@3100", c25.tel(), "@3200", c25.tel(200), "@3700", "@3800",
              "ACK,seq=72,type=DISARM,t_ms=900", "PONG,seq=73,t_ms=911"]
    _, row = trace(web, lines)
    assert row["startup_state"] == "READY" and row["startup_reason"] == "no matching PONG"


def test_expired_and_wrong_responses(web):
    old = "ACK,seq=70,type=DISARM,t_ms=5"
    lines = [*TIMEOUT, "@3000", c25.tel(), "@3100", c25.tel(200), "@3600", "@3700",
             old, "PONG,seq=71,t_ms=6", "ACK,seq=72,type=ARM,t_ms=7"]
    assert trace(web, lines)[1]["startup_state"] == "WAIT_DISARM_ACK"
    lines += ["ACK,seq=72,type=DISARM,t_ms=9", "PONG,seq=71,t_ms=10"]
    assert trace(web, lines)[1]["startup_state"] == "WAIT_PONG"
    lines += ["@4200", "@4700", "@5200", "@6000", c25.tel(300), "@6100", c25.tel(400),
              "@8000", "PONG,seq=73,t_ms=20"]
    frames, end = trace(web, lines)
    assert end["startup_state"] == "FAILED" and end["startup_reason"] == "no matching PONG"
    assert frames.count("PING,seq=73") == 3


def test_queue_busy(board):
    assert run(board, "busy").count(b"CURRENT_ADC,") == 20
    assert run(board, "overflow").count(b"CURRENT_ADC,") == 19
    assert run(board, "refused").count(b"CURRENT_ADC,") == 20


@pytest.mark.parametrize("case", ["steady", "busy", "wrap"])
def test_export(board, case, tmp_path):
    from export_sensor_link import export
    raw = tmp_path/"raw.bin"
    raw.write_bytes(run(board, case))
    rows = export(raw, tmp_path/"samples.csv")
    assert [r["seq"] for r in rows] == list(range(1, 21))
    assert [r["seq"] for r in rows if r["observed_blocks"] == 10] == [10, 20]
    assert rows[-1]["pc3_counts"] == "4095.00"
    assert rows[-1]["pc3_ntc_status"] == "adc_rail" and not rows[-1]["pc3_bench_c"]
    assert rows[1]["state"] == "J7_ONLY" and rows[5]["state"] == "BOTH_HIGH"
    assert all(r["err"] == 0 for r in export(raw, tmp_path/"diag.csv", diag=True))
    with pytest.raises(FileExistsError):
        export(raw, tmp_path/"samples.csv")


@pytest.mark.parametrize("old,new", [
    (b"K1,seq=3,", b"K1,seq=4,"), (b"K1,seq=20,", b"missing,seq=20,"),
    (b"state=BOTH_HIGH", b"state=BOTH_LOW"), (b"K1,seq=10,ms=1000", b"K1,seq=10,ms=999"),
    (b"TEMP_AVG,seq=10", b"TEMP_AVG,seq=11"), (b"usb_err=0", b"usb_err=1"),
    (b"irq=0", b"irq=9"), (b"lost=0", b"lost=1"), (b"valid=1,j7_uv=", b"valid=0,j7_uv="),
])
def test_reject_corrupted_exports(board, old, new):
    from export_sensor_link import measurements
    data = run(board, "steady")
    assert old in data
    with pytest.raises(ValueError):
        measurements(data.replace(old, new, 1).splitlines(keepends=True))


def test_sensor_timeout(board):
    from export_sensor_link import measurements
    data = run(board, "stop")
    assert b"valid=0,reason=block_timeout" in data
    with pytest.raises(ValueError):
        measurements(data.splitlines(keepends=True))


def test_partial_log_and_joined_boot(board):
    from export_sensor_link import diagnostics, measurements
    data = run(board, "steady")
    rows = measurements(data[data.index(b"CURRENT_ADC,seq=4,"):].splitlines(keepends=True))
    assert rows[6]["observed_blocks"] == 7 and not rows[6]["pc2_bench_c"]
    with pytest.raises(ValueError):
        measurements((data + data).splitlines(keepends=True))
    overflow = run(board, "overflow").splitlines(keepends=True)
    assert diagnostics(overflow)[-1]["lost"] == 1
    with pytest.raises(ValueError):
        measurements(overflow)


def test_visible_failure(web, tmp_path):
    page = c25.invoke(web, "", "page")
    _, row = trace(web, TIMEOUT)
    stub = """<script>
    window.sent=[];
    window.WebSocket=class {
      static OPEN=1;
      constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(s){sent.push(s)} close(){}
    };
    window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    window.view=()=>document.getElementById('k-link').textContent;
    </script>"""
    with c25.Chrome(tmp_path) as chrome:
        chrome.page(page.replace("<script>", stub+"<script>", 1))
        chrome.resize(360, 820)
        js = chrome.evaluate
        assert "WAIT_LINK" in js(f"peer.onopen();feed({json.dumps(row)});view()")
        assert "DISARM ACK" in js("view()")
        assert js("document.querySelector('#k1').scrollWidth<=document.querySelector('#k1').clientWidth")
        assert js("sent.every(s=>s==='HELLO')")
