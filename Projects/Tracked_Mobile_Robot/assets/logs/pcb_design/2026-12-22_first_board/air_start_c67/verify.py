"""Recheck the recorded C-67 install offline. No serial or network access."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / '04_PC_Serial_Control/tools'))
from monitor_c46 import diagnostics, replay

if not __debug__:
    sys.exit("Run without -O")
for entry in (HERE / "SHA256SUMS").read_text().splitlines():
    digest, file = entry.split()
    assert sha256((HERE / file).read_bytes()).hexdigest() == digest, file
build = json.loads((HERE / "build.json").read_bytes())
page = json.loads((HERE / "page.json").read_bytes())
assert build["checked_revision"].startswith("39e3a544")
assert build["esp32"]["elf_digest_matches_app_descriptor"] and build["esp32"]["appended_digest_verified"]
assert page["response_sha256"] == page["expected_sha256"] and page["bytes"] == 15156
folder = HERE / "install"
raw = (folder / "raw.bin").read_bytes()
with gzip.open(folder / "reads.time.gz", "rt") as reads:
    assert sum(int(line.split()[1]) for line in reads) == len(raw)
assert b"AIR48," not in raw
rows, monitor = replay(folder)
assert len(rows) == 575 and monitor.issues == 0
adc = [r for r in rows if r["boot"] == 2]
assert [r["seq"] for r in adc] == list(range(1, 300))
assert [r["ms"] for r in adc] == list(range(334, 30135, 100))
assert [r["k1"] for r in adc] == ["PENDING"] + ["BOTH_LOW"] * 298
assert [r["imu"] for r in adc] == ["WAIT"] * 3 + ["OK"] * 296
assert all(r["usb_err"] == 0 for r in adc)
# Ignore the existing boot's partial first line. The self-test delimits the new boot.
before, after = raw.split(b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n")
lines = after.splitlines(keepends=True)
enc = [line for line in lines if line.startswith(b"ENC,")]
assert len(enc) == 300
for n, line in enumerate(enc, 1):
    assert re.fullmatch(rb"ENC,seq=%d,t_ms=\d+,tim3=32768,tim5=2147483648\r\n" % n, line)
diag = diagnostics(lines)
assert len(diag) == 30
assert all(d[key] == 0 for d in diag for key in ("err", "irq", "ore", "lost"))
gyro = {g[2:] for g in monitor.gyro_records if g[1] == 2}
assert len(gyro) == 296
volts = {(a["seq"], a["ms"], round(a["j7_v"]*1e6), round(a["j8_v"]*1e6), a["k1"]) for a in adc}
web = [json.loads(line) for line in (folder / "status.jsonl").read_text().splitlines()]
old, new = web[:233], web[233:]
assert {w["boot_id"] for w in old} == {1333932236}
assert [w["pair41"]["state"] for w in old] == (
    ["MATCH"] * 185 + ["STALE"] * 33 + ["RX"] * 3 + ["RESTART"] * 12)
assert len((folder / "wifi.log").read_text().splitlines()) == 21
assert len(new) == 88 and {w["boot_id"] for w in new} == {page["preceding_boot_id"]} == {1629387657}
for w in new:
    p, k = w["pair41"], w["k1"]
    assert w["stm_connected"] and not w["stm_stale"] and w["startup_state"] == "READY"
    assert (p["mode"], p["state"], p["stm"]) == ("AIR048", "MATCH", 3364878235)
    assert (w["state"], w["reason"]) == ("FAULT", "ESTOP_ACTIVE")
    assert w["encoder_valid"] and not w["encoder_arm_valid"]
    assert all(int(w[key]) == 0 for key in ("err", "drop", "left_pwm", "right_pwm",
                                             "left_cps", "right_cps", "left_count", "right_count"))
    assert k["valid"] and k["state"] == "BOTH_LOW"
    assert tuple(k[key] for key in ("seq", "ms", "j7_uv", "j8_uv", "state")) in volts
    assert tuple(w["gyro"][key] for key in ("rx_ms", "seq", "x_mrad_s", "y_mrad_s", "z_mrad_s")) in gyro
print("C-67 USB install PASS. 88/88 MATCH, ESTOP_ACTIVE, zero PWM/speed, K1 and gyro matched.")
