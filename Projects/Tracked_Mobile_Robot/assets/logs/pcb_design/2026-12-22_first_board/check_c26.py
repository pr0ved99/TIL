"""Recheck C-26 K1 observations before and after mounting on the carrier."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

folder = Path(__file__).parent
page_sha = "e6525d781c0b59f916c7c4fda86a23a921f2003c296a661f28d27ac3daf48dcc"
usb = folder / "k1_c26_232039.bin"
raw = usb.read_bytes()
assert hashlib.sha256(raw).hexdigest() == "a307ad24463c01c6ea918e07e9c44e2a1922bafc9b97b9d0c99434fa8ddf04cd"
rows = raw.split(b"\r\n")
assert rows.pop() == b""
clock = usb.with_suffix(".time").read_text().splitlines()
assert clock[0].startswith("opened ") and clock[-1].startswith("closed ")
assert [int(s.split()[1]) for s in clock[1:-1]] == list(range(1, len(rows)+1))
marker = b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS"
assert rows.count(marker) == 1
at = rows.index(marker)
started = datetime.fromisoformat(clock[at+1].split()[0])
print("Observed STM32 self-test", started, "line", at+1)
assert rows[at-1].endswith(b"IMU_GYRO,ERROR,reset_tx_fail")
enc, diag = rows[at+1::2], rows[at+2::2]
assert len(enc) == len(diag) == 173
gaps = []
for n, (line, link) in enumerate(zip(enc,diag,strict=True),1):
    assert line == f"ENC,seq={n},t_ms={507+100*n},tim3=32768,tim5=2147483648".encode()
    m = re.fullmatch(rb"SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+),gyro_n=0,imu=reset_tx_fail,usb_err=0", link)
    assert m, n
    gaps.append((int(m[1]), int(m[2])))
assert [max(g) for g in zip(*gaps)] == [1,5]
print("USB pairs",len(enc),"100 ms, max poll/enc 1/5 ms, IMU reset_tx_fail")
states = []
for tag in ("before", "after"):
    path = folder / f"k1_c26_{tag}.jsonl"
    page, *batch = [json.loads(s) for s in path.read_text().splitlines()]
    assert page["page_sha256"] == page_sha and page["size"] == 43447
    assert page["panel"] and page["build_match"] and page["c25_match"]
    assert len(batch) == 5
    for r in batch:
        assert (datetime.fromisoformat(r["local_time"]) < started) == (tag == "before")
        assert r["source"] == "ESP_ONLY" and r["startup_state"] == "FAILED"
        assert r["stm_connected"] is False and r["tel_count"] == 0 and r["k1"] is None
        assert all(r[f"{side}_{qty}"] is None for side in ("left","right") for qty in ("pwm","cps"))
    states.extend(batch)
assert len({s["boot_id"] for s in states}) == 1
assert all(a["uptime_ms"] < b["uptime_ms"] for a,b in zip(states,states[1:]))
print("ESP32 page matched twice. No STM32 telemetry in",len(states),"pre-mount responses.")

# With both boards on the carrier, compare each HTTP snapshot with the
# independent USB gyro record. ADC reports only travel on USART1 in this mode.
mounted = folder / "k1_c26_232459.bin"
raw = mounted.read_bytes()
assert hashlib.sha256(raw).hexdigest() == "ada242ac1c9f5c0f2df3368308bfca88472633958b5cbc94f283ce4671d04733"
lines = raw.decode("ascii").split("\r\n")
assert lines.pop() == ""
clock = mounted.with_suffix(".time").read_text().splitlines()
assert clock[0].startswith("opened ") and clock[-1].endswith(" 436")
assert [int(s.split()[1]) for s in clock[1:-1]] == list(range(1, len(lines)+1))
assert lines[1:3] == ["IMU_GYRO,TX_OK", marker.decode()]
gyro_usb, ticks, poll, enc_max, malformed = [], [], [], [], []
for i, line in enumerate(lines[3:], 3):
    if line.startswith("IMU_GYRO,rx_ms="):
        packet = dict(field.split("=") for field in line.split(",")[1:])
        assert int(packet["seq"]) == len(gyro_usb) % 256
        gyro_usb.append({k:int(v) for k,v in packet.items()})
    elif line.startswith("ENC,"):
        m = re.fullmatch(r"ENC,seq=(\d+),t_ms=(\d+),tim3=32768,tim5=2147483648", line)
        assert m and int(m[1]) == len(ticks)+1
        ticks.append(int(m[2]))
    else:
        m = re.fullmatch(r"SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+),gyro_n=(\d+),imu=(WAIT|OK),usb_err=0", line)
        assert lines[i-1].startswith("ENC,")
        if not m:
            # The original line is truncated inside poll_max_ms. Do not fill it.
            malformed.append((i+1, len(ticks), line))
            continue
        assert int(m[3]) == len(gyro_usb)
        assert m[4] == ("OK" if gyro_usb else "WAIT")
        poll.append(int(m[1]))
        enc_max.append(int(m[2]))
assert malformed == [(1130,377,"SENSOR_LINK,po,enc_max_ms=5,gyro_n=373,imu=OK,usb_err=0")]
assert len(ticks) == 436 and len(poll) == 435 and len(gyro_usb) == 432
print("Excluded incomplete diagnostic", malformed)
assert (max(poll), max(enc_max)) == (1,5)
assert all(b-a in (100,101) for a,b in zip(ticks,ticks[1:]))
assert all(99 <= b["rx_ms"]-a["rx_ms"] <= 101 for a,b in zip(gyro_usb,gyro_usb[1:]))
print("Mounted ENC", len(ticks), "complete diagnostics", len(poll), "gyro", len(gyro_usb), "ms", ticks[0], ticks[-1])

http = folder / "k1_c26_mounted.jsonl"
assert hashlib.sha256(http.read_bytes()).hexdigest() == "e933873c832fe5c490b643a69fc16b038dd19939657cfca57930a34d23637d59"
page, *samples = [json.loads(line) for line in http.read_text().splitlines()]
assert page["page_sha256"] == page_sha and page["size"] == 43447
assert len(samples) == 64 and len({s["boot_id"] for s in samples}) == 1
assert (folder / "k1_c26_http.txt").read_text().count("timed out") == 7
for r in samples:
    assert r["source"] == "STM_UART" and r["startup_state"] == "READY"
    assert r["stm_connected"] is True and r["stm_stale"] is False
    assert r["state"] == "FAULT" and r["reason"] == "ESTOP_ACTIVE"
    assert r["drop"] == 0 and r["err"] == 526
    assert all(r[f"{side}_{q}"] == 0 for side in ("left","right") for q in ("pwm","cps"))
    assert r["left_count"] == r["right_count"] == "0"
    assert {k:v for k,v in r["gyro"].items() if k != "age_ms"} in gyro_usb
    k = r["k1"]
    assert k["valid"] is True and k["state"] == "BOTH_LOW" and k["reason"] == "-"
    assert 0 <= k["age_ms"] < 300 and r["stm_t_ms"]-k["ms"] in (0,100)
    assert k["ms"] == 284+100*k["seq"] and r["stm_t_ms"] == 8584+100*r["tel_count"]
for a,b in zip(samples,samples[1:]):
    assert a["k1"]["seq"] < b["k1"]["seq"] and a["tel_count"] < b["tel_count"]
for key in ("seq","age_ms","j7_uv","j8_uv"):
    values = [s["k1"][key] for s in samples]
    print(key, "min/max/mean", min(values), max(values), round(sum(values)/len(values),3))
print("Mounted HTTP",len(samples),"BOTH_LOW; gyro matched USB. Initial err=526, delta=0.")
