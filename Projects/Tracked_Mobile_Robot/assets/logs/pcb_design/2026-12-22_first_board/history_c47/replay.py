"""Read-only USB, HTTP and browser comparisons. No boot or DISARM is inferred from a click."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT/"04_PC_Serial_Control/tools"))
from monitor_c46 import replay
from link_history_c47 import compare


def verify_run(folder):
    raw = (folder/"raw.bin").read_bytes()
    with gzip.open(folder/"reads.time.gz", "rt") as times:
        assert sum(int(row.split()[1]) for row in times) == len(raw)
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", raw, re.M)
    # Keep corrupt fragments in the archive. Check the exact exceptions
    # separately and never turn them into encoder or gyro samples.
    lines = raw.splitlines()
    if folder.name == "cold":
        assert lines[1636] == b"ENC,seq=859,tim3=32768,tim5=2147483648"
        assert lines[1640].startswith(b"RO,rx_ms=31951,seq=56,")
        assert len(enc) == 328 and raw.count(b"ENC,") == 329
    else:
        assert lines[6194] == b"IMU_GYRO,rx_ms=119507z_mrad_s=-2"
        assert len(enc) == raw.count(b"ENC,") == 1194
    assert all(e[2:] == (b"32768", b"2147483648") for e in enc)
    rows, audit = replay(folder, True)
    expected = (328, 323, "gyro gap") if folder.name == "cold" else (1193, 1189, "gyro frame")
    assert audit.issues == 1 and (len(rows), len(audit.gyro_records), audit.problem) == expected
    assert all(r["issues"] == 0 for r in rows if r["ms"] <= (21158 if folder.name == "cold" else 105758))
    print(folder.name, "USB rows", len(rows), "encoder", len(enc), "gyro", len(audit.gyro_records),
          "temperature", raw.count(b"TEMP_AVG,"), "issues", audit.issues, audit.problem)
    statuses = [json.loads(l) for l in (folder/"status.jsonl").read_text().splitlines()]
    assert len(statuses) == (198 if folder.name == "cold" else 724)
    assert len({m["pair41"]["stm"] for m in statuses}) == 1
    # These gyro ticks survived in the independent ESP status observations.
    gyros = {m["gyro"]["rx_ms"] for m in statuses if m.get("gyro")}
    assert ({31851, 31951} if folder.name == "cold" else {119507}) <= gyros
    seen = []
    for m in statuses:
        ident = (m["boot_id"], m["last_seq"])
        if not seen or ident != seen[-1][1:]:
            seen.append((m["local_time"], *ident))
        assert not any(m[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
        assert m["left_count"] == m["right_count"] == "0"
        assert m["err"] == 1 and m["drop"] == 0 and m["startup_state"] == "READY"
        assert m["reason"] == "ESTOP_ACTIVE" and m["pair41"]["drive"] is False
        assert m["k1"]["state"] == "BOTH_LOW" and m["k1"]["valid"]
    print("status", len(statuses), Counter((m["boot_id"], m["pair41"]["stm"], m["startup_state"],
          m["err"], m["drop"]) for m in statuses))
    print("sequence observations", seen)
    history = json.loads((folder/"history.json").read_text())
    compared = [compare(r, statuses) for r in history]
    assert compared == json.loads((folder/"comparison.json").read_text())
    checked = 0
    for r, check in zip(history, compared, strict=True):
        if not any(m["boot_id"] == r["boot"] for m in statuses):
            continue  # Exports include earlier runs. Match this capture by boot ID.
        checked += 1
        ops = [e["op"] for e in r["events"] if e["event"] == "ws_send"]
        p = r["proof"]
        print(r["summary"], ops, check["comparison"], check["matched_ticks"])
        assert r["sent"] and r["accepted"] and not r["truncated"]
        assert ops.count("LINK") == 1 and p["stage"] == 3
        assert p["second"] - p["first"] == 100
        assert check["comparison"] in ("both_seen", "partial")
        if folder.name == "install":
            assert r["reason"] == "new_offer" and r["echoes"] == 0
            assert not r["trigger"] and "RELEASE" not in ops
        else:
            assert r["echoes"] == 11 and r["trigger"] == "space" and r["reason"] == "released"
            assert ops.count("RELEASE") == 1
            request, = [e for e in r["events"] if e.get("op") == "RELEASE"]
            response, = [e for e in r["events"] if e["event"] == "pv_ack" and e["q"] == request["q"]]
            assert response["accepted"] and response["ms"] - request["ms"] == 70
            assert r["events"][-1]["ms"] - request["ms"] == 230
    assert checked == (3 if folder.name == "install" else 1)
    assert len(seen) == (6 if folder.name == "install" else 2)


def verify():
    for line in (HERE/"SHA256SUMS").read_text().splitlines():
        sha, path = line.split()
        assert hashlib.sha256((HERE/path).read_bytes()).hexdigest() == sha
    build = json.loads((HERE/"build.json").read_text())
    old = json.loads((HERE.parent/"air_link_c44_1/page.json").read_text())
    for f in sorted(HERE.glob("page*.json")):
        page = json.loads(f.read_text())
        matching = page["sha256"] == build["page"]["sha256"]
        assert matching == page["same"]
        if not matching:
            assert page["sha256"] == old["sha256"]
        print(f.name, page["at"], page["bytes"], "C-47" if matching else "C-44.1")
    before = json.loads((HERE/"install/history.json").read_text())
    after = json.loads((HERE/"cold/history.json").read_text())
    assert before == after[:-1] and len(after) == 4
    assert after[-1]["boot"] != before[-1]["boot"]
    assert after[-1]["proof"]["stm"] != before[-1]["proof"]["stm"]
    for folder in ("install", "cold"):
        verify_run(HERE/folder)


if __name__ == "__main__":
    verify()
