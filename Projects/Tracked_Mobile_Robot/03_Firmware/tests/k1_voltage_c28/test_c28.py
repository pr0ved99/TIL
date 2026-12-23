"""Reproduction controls, offline. Never opens a device or an ESP32 connection."""
from itertools import groupby
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
sys.path.insert(0, str(TESTS))
from test_sensor_link_bench import CORE, native_fixture
sys.path.insert(0, str(TESTS/"k1_voltage_c25"))
import test_c25 as c25
import c28_records as records


@pytest.fixture(scope="module")
def host():
    with native_fixture(CORE, "cc") as reference:
        root = reference.parent
        binary = root / "reproduce"
        subprocess.run(["cc", "-std=c11", "-O1", "-Wall", "-Werror", "-fsanitize=undefined",
                        "-fno-sanitize-recover=all", "-I", root, "-I", TESTS,
                        "-I", TESTS/"k1_voltage_c24", HERE/"host.c", CORE/"Src/k1_voltage.c",
                        "-o", binary], check=True, timeout=20)
        yield binary


@pytest.mark.parametrize("mode,count,expected", [
    ("normal", 0, 0), ("uart_busy", 0, 0), ("other_port", 36, 0),
    ("early_errors", 36, 36), ("early_errors", 526, 526), ("early_errors", 1198, 1198),
    ("invalid_text", 36, 36),
])
def test_full_length(host, mode, count, expected):
    proc = subprocess.run([host, mode, str(count)], capture_output=True, timeout=10)
    assert proc.returncode == 0, proc.stderr[-600:]
    uart = proc.stderr.decode("ascii").splitlines()
    usb = proc.stdout.decode("ascii").splitlines()
    assert any(l.startswith("ACK,seq=11,type=DISARM,") for l in uart)
    assert any(l.startswith("PONG,seq=12,") for l in uart)
    tel = [l for l in uart if l.startswith("TEL,")]
    assert all(l.endswith(f",drop=0,err={expected}") for l in tel[220:])
    assert len(tel) >= 3672
    assert proc.stdout.count(b"\r\n") == len(usb)
    # C-29 interleaves a separate USB record. Check every added line before
    # comparing the original three streams in their original order.
    current = [line for line in usb if line.startswith("CURRENT_ADC,")]
    if current:
        assert current == [
            f"CURRENT_ADC,seq={i},ms={100*(i+1)},pc0_x100=111100,pc1_x100=222200,"
            "vrefint_x100=150800,cal=1508,valid=1" for i in range(1, 3673)]
        usb = [line for line in usb if not line.startswith("CURRENT_ADC,")]
    # C-32 adds one average for every ten complete ADC blocks.
    if "s_temp_adc" in (CORE / "Src/k1_runtime.inc").read_text():
        assert [line for line in usb if line.startswith("TEMP_AVG,")] == [
            f"TEMP_AVG,seq={i},ms={100*(i+1)},pc2_x100=333300,pc3_x100=409500,valid=1"
            for i in range(10, 3673, 10)]
        usb = [line for line in usb if not line.startswith("TEMP_AVG,")]
    assert len(usb) == 3 * 3673
    for i in range(3673):
        encoder, diagnostic, gyro = usb[3*i:3*i+3]
        assert encoder == f"ENC,seq={i+1},t_ms={100*(i+1)},tim3=32768,tim5=2147483648"
        assert diagnostic == (f"SENSOR_LINK,poll_max_ms={int(i>0)},enc_max_ms={5 if i else 0},"
                              f"gyro_n={i},imu={'OK' if i else 'WAIT'},usb_err=0")
        assert gyro == f"IMU_GYRO,rx_ms={102+100*i},seq=7,x_mrad_s=1000,y_mrad_s=-1000,z_mrad_s=500"
    # Verify that USART1 and USART2 carry the same complete gyro text.
    assert [l for l in uart if l.startswith("IMU_GYRO,")] == usb[2::3]


@pytest.fixture(scope="module")
def esp_start(tmp_path_factory):
    root = tmp_path_factory.mktemp("c28")
    pc = c25.pc
    src = pc.ESP.read_text()
    unit = pc.native(src, pc.owner.host(src), preview=False)
    unit = unit[:unit.index("static void reset_fixture(void)")]
    unit = unit.replace("#define httpd_resp_set_type",
        "#define httpd_resp_send_chunk(a,b,c) ((void)(b), ESP_OK)\n#define httpd_resp_set_type")
    (root/"esp.c").write_text(unit + (HERE/"esp_start.c").read_text())
    subprocess.run([*c25.FLAGS, "-Wno-unused-function", "-I", pc.ESP.parent, root/"esp.c",
                    *sorted(pc.ESP.parent.glob("wifi_control_*.c")), "-o", root/"esp"],
                   check=True, timeout=25)
    return root/"esp"


@pytest.mark.parametrize("mode,status", [("late","FAILED"), ("handshake","READY")])
def test_esp_start(esp_start, mode, status):
    text = c25.tel(383) + "\n" + c25.k1(1,383,17124,11769,"PENDING","BOTH_LOW") + "\n"
    row = json.loads(c25.invoke(esp_start, text, mode))
    assert row["startup_state"] == status and row["err"] == row["drop"] == 0
    assert row["stm_connected"] and not row["stm_stale"] and row["k1"]["seq"] == 1


@pytest.mark.parametrize("name,enc,diag,gyro,bad,boundaries", [
    ("26", 436, 435, 432, 1, (0,0)),
    ("27", 3672, 3670, 3654, 16, (0,0)),
    ("a", 967, 967, 963, 0, (0,0)),
    ("b", 110, 110, 106, 0, (0,0)),
    ("c", 23, 23, 23, 0, (1,21)),
    ("d", 1208, 1208, 1207, 0, (1,8)),
])
def test_recordings(name, enc, diag, gyro, bad, boundaries):
    raw, rows = records.load(name)
    counts, excluded, edges = records.audit(raw)
    assert counts == {"enc":enc, "diag":diag, "gyro":gyro}
    assert len(excluded) == bad and edges == boundaries
    expected = {
        "26": [("READY", 526, 64)], "27": [("READY", 36, 3430)],
        "a": [("FAILED", 0, 75), ("READY", 0, 803)], "b": [("FAILED", 0, 75)],
        "c": [("READY", 1198, 9)], "d": [("FAILED", 0, 1216)],
    }
    groups = [list(g) for _, g in groupby(rows, key=lambda r:r["boot_id"])]
    assert len(groups) == len(expected[name])
    for group, (state, err, n) in zip(groups, expected[name]):
        assert len(group) == n
        assert all(r["startup_state"] == state and r["err"] == err and r["drop"] == 0 for r in group)
    if name in ("26", "27"):
        return
    assert all(r["reason"] == "ESTOP_ACTIVE" and r["left_pwm"] == r["right_pwm"] ==
               r["left_cps"] == r["right_cps"] == 0 for r in rows)
    assert all(r["k1"]["valid"] and r["k1"]["state"] in ("PENDING","BOTH_LOW")
               and max(r["k1"]["j7_uv"],r["k1"]["j8_uv"]) < 50000
               for r in rows if r["k1"])
    assert sum(r["k1"] is None for r in rows) == (15 if name=="b" else 0)
    assert sum(r["stm_stale"] for r in rows) == (14 if name=="b" else 0)
    # A PC read can contain part of one line, or multiple lines.
    sizes = (records.DIR/f"{name}.reads").read_text().splitlines()
    stamps = (records.DIR/f"{name}.time").read_text().splitlines()
    assert stamps[0].startswith("opened ") and stamps[-1].startswith("closed ")
    offset = 0
    line_times = []
    for read in sizes:
        time, size = read.split()
        end = offset+int(size)
        line_times.extend([time]*raw[offset:end].count(b"\n"))
        offset = end
    assert offset == len(raw)
    assert [f"{time} {i}" for i, time in enumerate(line_times,1)] == stamps[1:-1]
