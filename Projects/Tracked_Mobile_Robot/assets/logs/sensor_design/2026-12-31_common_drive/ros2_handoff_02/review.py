"""Recheck raw files and the SET14 time bound offline. Never opens a socket."""

from datetime import datetime
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))
sys.path.insert(0, str(ROOT / "05_ROS2_Integration/bench/nav2_first_goal"))
from monitor_c46 import replay  # noqa: E402
from monitor_wifi183 import History, consume  # noqa: E402
from ros2_zero import browser_ready  # noqa: E402


def locked(x):
    return (
        x["pair41"]["state"] == "MATCH"
        and x["reason"] == "ESTOP_ACTIVE"
        and x["k1"]["state"] == "BOTH_LOW"
        and not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
    )


def read(z, tmp, name):
    for file in ("raw.bin", "rx.time", "status.jsonl"):
        z.extract(name + "/" + file, tmp)
    usb, mon = replay(tmp / name)
    status = [json.loads(line) for line in z.open(name + "/status.jsonl")]
    h, errors = History(), []
    for line in z.open(name + "/wire.jsonl"):
        old = h.errors
        consume(h, json.loads(line))
        if h.errors != old:
            errors.append(h.problem)
    assert h.missing == h.before_start
    assert mon.problem == "trailing partial USB record"
    counts = len(usb), len(status), len(h.rows)
    print(name, "USB, status, TEL", counts, errors)
    if name == "shutdown":
        assert counts == (1752, 1162, 1791) and mon.issues == 1
        assert not (errors or h.trials)
        assert all(map(locked, status[-100:]))
        assert usb[-1]["k1"] == "BOTH_LOW"
        print("last USB", usb[-1]["pc_time"], usb[-1]["j7_v"], usb[-1]["j8_v"])
    else:
        assert counts == (2995, 1959, 3024) and mon.issues == 2
        assert errors == ["#45074 X,rx"] and all(map(locked, status[:100]))
    return h, mon


def tel_model(row, base):
    # Reconstruct send_tel() for the armed run. The Wi-Fi summary omits
    # the zero velocity fields and the fixed arm sequence. No TX time logged.
    assert row["state"] == "ARMED" and row["last_seq"] == base + 12
    text = (
        "TEL,t_ms={tel_ms},state={state},reason={reason},command_age_ms={command_age_ms},"
        "last_seq={last_seq},vx_mmps=0,w_mradps=0,left_pwm={left_pwm_permille},"
        "right_pwm={right_pwm_permille},left_cps={left_cps},right_cps={right_cps},"
        "encoder_valid={encoder_valid},encoder_t_ms={encoder_ms},left_count={left_count},"
        "right_count={right_count},encoder_arm_valid=1,encoder_arm_seq={arm},"
        "batt_mv=0,drop={drop},err={err}\n"
    ).format(**row, arm=base + 1)
    assert len(text.encode("ascii")) == 289
    return row["tel_ms"] + len(text) * 10 * 1000 // 115200


def report(z, tmp):
    h, mon = read(z, tmp, "drive")
    read(z, tmp, "shutdown")
    (key,) = h.trials
    t = h.trials[key]
    path = z.extract(f"drive/trial-{key}.json", tmp)
    assert t == json.loads(Path(path).read_text())
    assert (t["esp_boot"], t["stm_boot"], t["base"]) == (
        420450816,
        447478855,
        2678143566,
    )
    end = t["stm_result"]
    assert end == mon.ground_end and end["gd_reason"] == "target_expired"
    assert (end["gd_on"], end["gd_off"], end["gd_updates"]) == (88042, 88379, 1)
    assert (end["gd_last_l_count"], end["gd_last_r_count"]) == (89, -74)
    assert "zero.jsonl" not in json.loads(z.read("pc/drive_files.json"))
    msg, failure = z.read("pc/zero.log").decode().splitlines()
    assert msg == "waiting for one browser trial" and failure.endswith(
        "no eligible browser run"
    )
    begin = t["events"][0]
    delay = datetime.fromisoformat(begin["pc_time"]) - datetime.fromisoformat(
        failure.split()[0]
    )
    assert delay.total_seconds() == 5.779
    try:
        browser_ready(tmp / "drive")
    except ValueError as exc:
        assert str(exc) == "browser run incomplete"
    else:
        raise AssertionError("ineligible run offered")
    ev = [e for e in t["events"] if e.get("dv1")]
    assert all(e["owner"] == "browser" and e["control"] == 1 for e in ev)
    assert (
        ",G,I,150,180,100,200,150,150,180,100,200,150,250,02,AUT,AUT," in begin["wire"]
    )
    sent = {e["target_seq"]: e for e in ev if e["dv1"] == "SET"}
    ws = {e["target_seq"]: e for e in ev if e["dv1"] == "WS_SET"}
    ack = {e["accepted_seq"]: e for e in ev if e.get("kind") == "A"}
    assert list(ws) == list(sent) == list(range(1, 16)) and list(ack) == list(range(15))
    assert all(x["decision"] == "accepted" for x in ws.values())
    assert all(x["targets"] == [500, -500] for x in sent.values())
    lat = [ack[n]["esp_rx_ms"] - sent[n]["esp_rx_ms"] for n in range(1, 15)]
    assert median(lat) == 20 and lat[12] == max(lat) == 50
    stop = [
        (e["esp_rx_ms"], e["state"], e["end_reason"])
        for e in ev
        if e.get("kind") == "E" and e["applied_seq"] == 14
    ]
    assert stop == [
        (84191, "APPLIED", "NONE"),
        (84204, "OUTPUT_OFF", "TARGET_EXPIRED"),
        (84590, "STOPPED", "TARGET_EXPIRED"),
    ]
    assert t["dv1_feedback"]["accepted_seq"] == 14
    tel = {r["tel_ms"]: r for r in h.rows if r["esp_boot"] == t["esp_boot"]}
    assert tel[88242]["last_seq"] == t["base"] + 12
    r = tel[88342]
    assert r["last_seq"] == t["base"] + 14 and r["command_age_ms"] == 26
    accepted = r["tel_ms"] - r["command_age_ms"]
    assert end["gd_off"] - accepted == 63
    for ms in (88742, 88842):
        r = tel[ms]
        assert r["state"] == "DISARMED" and (r["left_count"], r["right_count"]) == (
            "68",
            "-54",
        )
        assert not any(
            r[k]
            for k in (
                "left_pwm_permille",
                "right_pwm_permille",
                "left_cps",
                "right_cps",
            )
        )
    for n in (13, 14, 15):
        print(
            n,
            ws[n]["ws_rx_ms"],
            sent[n]["esp_rx_ms"],
            sent[n]["remaining_ms"],
            sent[n]["hold_ms"],
            ack.get(n, {}).get("esp_rx_ms"),
        )
    assert sent[15]["esp_rx_ms"] - sent[14]["esp_rx_ms"] == 70
    assert ws[15]["ws_rx_ms"] - ws[14]["ws_rx_ms"] == 68
    assert [x["stream_id"] for x in (sent[13], tel[88242], ack[13])] == [
        3392,
        3393,
        3394,
    ]
    assert tel[88242]["esp_rx_ms"] == 84081
    assert all(
        x["wifi_gap"] == 0 and not x["err"] and not x["drop"] and x["k1"] == "BOTH_HIGH"
        for ms, x in tel.items()
        if 88042 <= ms <= 88842
    )
    model_tx = tel_model(tel[88242], t["base"])
    frames = [begin, ack[13], sent[14], ack[14], sent[15]]
    data = (
        "".join(x["wire"] + "\n" for x in frames)
        + f"88242 {accepted} {end['gd_off']} {model_tx}\n"
    )
    checker = tmp / "expiry"
    subprocess.run(
        [
            "cc",
            "-std=c11",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-DTMR_TRACK183_ENABLED=1",
            "-I",
            ROOT / "03_Firmware/shared",
            HERE / "expiry.c",
            "-o",
            checker,
        ],
        check=True,
    )
    subprocess.run([checker], text=True, input=data, check=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    with ZipFile(HERE / "capture.zip") as z, TemporaryDirectory() as tmp:
        assert z.testzip() is None
        report(z, Path(tmp))
