"""Replay the C-48 installation capture. Never opens a serial port or network."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CAP = HERE / "install"
PROJECT = HERE.parents[4]
sys.path.insert(0, str(PROJECT / "04_PC_Serial_Control/tools"))
from monitor_c46 import diagnostics, replay

if not __debug__:
    sys.exit("Run without -O")

build = json.loads((HERE / "build.json").read_text())
page = json.loads((HERE / "page.json").read_text())
assert page["exact"] and build["option"] == "-DTMR_AIR48_ENABLED=1"
assert all(build["page"][field] == page[field] for field in ("sha256", "bytes"))
assert len(build["sources"]) == 16
for path, digest in build["sources"].items():
    blob = subprocess.check_output(["git", "show", build["revision"] + ":./" + path],
                                   cwd=PROJECT / "03_Firmware")
    assert sha256(blob).hexdigest() == digest, path

raw = (CAP / "raw.bin").read_bytes()
with gzip.open(CAP / "reads.time.gz", "rt") as reads:
    assert sum(int(r.split()[1]) for r in reads) == len(raw)
lines = raw.splitlines(keepends=True)
start, = [i for i, r in enumerate(lines) if r.startswith(b"ENC_SELF_TEST,")]
assert lines[start] == b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n"
assert lines[start-2].startswith(b"IMU_START,v=45,try=1,ms=221,result=set_tx_ok,")
after = lines[start:]
assert all(r.endswith(b"\r\n") for r in after)
assert not any(r.startswith(b"AIR48,") for r in after)
enc = [r for r in after if r.startswith(b"ENC,")]
assert len(enc) == 437 and all(r.startswith(f"ENC,seq={i},".encode()) and
                               r.endswith(b"tim3=32768,tim5=2147483648\r\n")
                               for i, r in enumerate(enc, 1))
diag = diagnostics(after)
assert len(diag) == 43 and all(not any(r[k] for k in ("err", "lost", "irq", "ring")) for r in diag)
rows, monitor = replay(CAP)
assert monitor.issues == 0 and {r["boot"] for r in rows} == {1, 2}
adc = [r for r in rows if r["boot"] == 2]
assert len(adc) == 436 and sum("j5_c" in r and "j6_c" in r for r in adc) == 43
for i, r in enumerate(adc, 1):
    assert (r["seq"], r["ms"]) == (i, 234 + 100*i)
    assert r["k1"] == ("PENDING" if i == 1 else "BOTH_LOW")
    assert r["usb_err"] == 0 and "j3_delta_a" not in r and "j4_delta_a" not in r
gyro = [r[2:] for r in monitor.gyro_records if r[1] == 2]
assert len(gyro) == 433 and all(b[0] > a[0] and (b[1] - a[1]) % 256 == 1
                                for a, b in zip(gyro, gyro[1:]))
voltages = {(r["seq"], r["ms"], round(r["j7_v"] * 1e6), round(r["j8_v"] * 1e6), r["k1"])
            for r in adc}
http = [json.loads(row) for row in (CAP / "status.jsonl").read_text().splitlines()]
current = [r for r in http if r["pair41"]["mode"] == "AIR048"]
assert len(current) == 253 and http[-len(current):] == current
assert len({(r["boot_id"], r["pair41"]["stm"], r["last_seq"]) for r in current}) == 1
for r in current:
    assert r["boot_id"] == page["boot_id"] and r["startup_state"] == "READY"
    assert r["stm_connected"] and not r["stm_stale"] and r["pair41"]["state"] == "MATCH"
    assert r["pair41"]["drive"] is True and r["reason"] == "ESTOP_ACTIVE" and r["state"] == "FAULT"
    assert r["encoder_valid"] and not r["encoder_arm_valid"]
    assert all(int(r[name]) == 0 for name in ("left_pwm", "right_pwm", "left_cps", "right_cps",
                                              "left_count", "right_count", "err", "drop"))
    assert r["k1"]["valid"] and r["k1"]["state"] == "BOTH_LOW"
    assert tuple(r["k1"][k] for k in ("seq", "ms", "j7_uv", "j8_uv", "state")) in voltages
    assert tuple(r["gyro"][k] for k in ("rx_ms", "seq", "x_mrad_s", "y_mrad_s", "z_mrad_s")) in gyro
print(f"USB from line {start+1}: {len(enc)} stationary encoder samples, {len(adc)} ADC pairs, "
      f"{len(gyro)} gyro samples, {len(diag)} link diagnostics")
print(f"HTTP: {len(current)} AIR048 rows matched K1 and gyro. Excluded {len(http)-len(current)} prior rows.")
