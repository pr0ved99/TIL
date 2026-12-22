"""Check C-27 saved snapshots and USB lines offline. No hardware access."""
import argparse
from collections import Counter
import hashlib
from itertools import groupby
import json
from pathlib import Path
import re
from statistics import mean
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LABELS = {"BOTH_LOW": "전단·후단 저전압", "J7_ONLY": "전단만 고전압",
          "BOTH_HIGH": "전단·후단 고전압", "PENDING": "판정 대기", "UNRESOLVED": "중간 전압"}


def evidence(name, digest):
    raw = (HERE / f"k1_c27_{name}").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == digest
    return raw.decode("ascii")


def check_usb(rows):
    raw = evidence("233813.bin", "f39eafbef77b743a1da64d96f92460557edc208d50bbe6f3b62d52419500b950")
    time = evidence("233813.time", "b2ebe9c6e50d10504fb93812b7d0825b6def67600397c2aaa243408db5ab6e79")
    lines = raw.split("\r\n")
    assert lines.pop() == "" and lines[2] == "ENC_SELF_TEST,wrap=PASS,millirpm=PASS"
    stamps = time.splitlines()
    assert stamps[0].startswith("opened ") and stamps[-1].startswith("closed ")
    assert [int(s.split()[1]) for s in stamps[1:-1]] == list(range(1, len(lines)+1))
    enc, diag, gyro, excluded = [], [], set(), []
    for i, line in enumerate(lines[3:], 4):
        e = re.fullmatch(r"ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)", line)
        s = re.fullmatch(r"SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+),gyro_n=\d+,imu=(?:WAIT|OK),usb_err=0", line)
        g = re.fullmatch(r"IMU_GYRO,rx_ms=(\d+),seq=(\d+),x_mrad_s=(-?\d+),y_mrad_s=(-?\d+),z_mrad_s=(-?\d+)", line)
        if e:
            assert int(e[1]) == len(enc)+1
            enc.append((int(e[3])-32768, int(e[4])-2147483648))
        elif s:
            diag.append((int(s[1]), int(s[2])))
        elif g:
            gyro.add(tuple(map(int, g.groups())))
        else:
            excluded.append(i)  # Preserve partial lines only in the recording.
    assert (len(enc), len(diag), len(gyro), len(excluded)) == (3672, 3670, 3654, 16)
    assert sum(lines[i-1].startswith("SENSOR_LINK,") for i in excluded) == 2
    assert [max(v) for v in zip(*diag)] == [1, 5]
    changes = [(k, len(list(group))) for k, group in groupby(enc)]
    assert [k for k, n in changes] == [(0, 0), (-1, -1), (0, 0)]
    fields = ("rx_ms", "seq", "x_mrad_s", "y_mrad_s", "z_mrad_s")
    matches = sum(tuple(row["gyro"][f] for f in fields) in gyro for row in rows)
    assert matches == 3416
    print("USB ENC relative to raw origin", changes, "complete diagnostics", len(diag))
    print("Excluded line numbers", excluded, "gyro matches", matches, "/", len(rows))


def check_status():
    data = evidence("status.jsonl", "ca2e1a3d9a20c2b1f914d1a1edc7b12551b0c18ca4cad9293fe7f1b63337a7fc")
    log = evidence("http.txt", "41e9ce5c7ea50b46a71a5cb2f2198336b42bc912e4c4efea0c5d02c07bbcbafe")
    page, *rows = map(json.loads, data.splitlines())
    assert page["size"] == 43447 and log.endswith("closed 3430\n") and len(rows) == 3430
    assert len({r["boot_id"] for r in rows}) == 1
    assert [reason for reason, _ in groupby(r["reason"] for r in rows)] == [
        "ESTOP_ACTIVE", "ESTOP_LATCHED", "ESTOP_ACTIVE"]
    assert [(r["left_cps"], r["right_cps"]) for r in rows if r["left_cps"] or r["right_cps"]] == [(10, -10), (-10, 10)]
    distinct = {}
    for row in rows:
        assert row["source"] == "STM_UART" and row["startup_state"] == "READY"
        assert row["stm_connected"] and not row["stm_stale"] and row["state"] == "FAULT"
        assert row["left_pwm"] == row["right_pwm"] == row["drop"] == 0 and row["err"] == 36
        k = {f: v for f, v in row["k1"].items() if f != "age_ms"}
        assert k["valid"] and 0 <= row["k1"]["age_ms"] < 300
        assert k["ms"] == 283 + 100*k["seq"]
        assert distinct.setdefault(k["seq"], k) == k
    steps = Counter(b["k1"]["seq"]-a["k1"]["seq"] for a,b in zip(rows, rows[1:]))
    assert steps == {0: 44, 1: 3361, 2: 21, 4: 1, 15: 2} and len(distinct) == 3386
    assert distinct[2061]["state"] == "J7_ONLY" and not set(range(2062, 2076)).intersection(distinct)
    assert distinct[3022]["ms"] - distinct[2283]["ms"] == 73900
    print("HTTP", len(rows), "unique", len(distinct), "seq deltas", steps)
    stable = [k for k in distinct.values() if k["state"] in ("BOTH_LOW", "J7_ONLY", "BOTH_HIGH")]
    phases = [(state, list(g)) for state, g in groupby(stable, key=lambda k: k["state"])]
    assert [len(g) for name, g in phases] == [1594, 232, 95, 110, 632]
    assert [name for name, g in phases] == ["BOTH_LOW", "J7_ONLY", "BOTH_HIGH", "J7_ONLY", "BOTH_LOW"]
    for state, group in phases:
        averages = [round(mean(k[f] for k in group)/1e6, 6) for f in ("j7_uv", "j8_uv")]
        print(state, group[0]["seq"], group[-1]["seq"], "n", len(group), "mean V", averages)
    high = phases[2][1]
    assert [k["seq"] for k in high] == list(range(2076, 2171))
    assert all(k["j8_uv"] >= 10_000_000 and k["j7_uv"] >= 10_000_000 for k in high)
    assert all(k["state"] == "BOTH_HIGH" for k in distinct.values() if k["j8_uv"] >= 10_000_000)
    s0 = next(r for r in rows if r["k1"]["seq"] > high[-1]["seq"])
    assert s0["reason"] == "ESTOP_ACTIVE" and s0["stm_t_ms"] == distinct[2171]["ms"]
    assert distinct[2172]["j8_uv"] < 50_000 and distinct[2173]["state"] == "J7_ONLY"
    print("J8 high observed span, ms", high[-1]["ms"]-high[0]["ms"],
          "max pair gap, uV", max(abs(k["j7_uv"]-k["j8_uv"]) for k in high))
    return page, rows, distinct


def replay(page, rows, path):
    """Replay captured fields through the matching HTML in isolated Chrome, without a real socket."""
    sys.path.insert(0, str(HERE.parents[3] / "03_Firmware/tests"))
    from esp_duty_browser_candidate.browser import Chrome
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == page["page_sha256"]
    stub = """<script>window.WebSocket=class {
      static OPEN=1; constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
      send(){} close(){}
    };
    window.readRow=x=>{
      peer.onmessage({data:JSON.stringify(x)});
      return ['k-up','k-down','k-state','k-info'].map(id=>document.getElementById(id).textContent);
    };</script>"""
    with TemporaryDirectory() as tmp, Chrome(Path(tmp)) as chrome:
        chrome.page(raw.decode().replace("<script>", stub+"<script>", 1))
        js = chrome.evaluate
        js("peer.onopen()")
        for i in range(0, len(rows), 50):
            batch = rows[i:i+50]
            actual = js(json.dumps(batch)+".map(readRow)")
            assert len(actual) == len(batch)
            for row, view in zip(batch, actual):
                k = row["k1"]
                # Compare rendered millivolts to independently formatted microvolts.
                assert view[:2] == [f"{k[f]/1e6:.3f} V" for f in ("j7_uv", "j8_uv")], (k, view)
                assert view[2] == LABELS[k["state"]] and view[3].endswith(f"{k['state']} · #{k['seq']}")
        assert js("new Promise(ok=>setTimeout(()=>ok(document.getElementById('k-up').textContent),350))") == "—"
        print(chrome.version, "offline K1 display", len(rows), "and stale blanking OK")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--page", type=Path, help="optional original C-25 HTML, checked against recorded hash")
    options = args.parse_args()
    page, records, _ = check_status()
    check_usb(records)
    if options.page:
        replay(page, records, options.page)
