"""Offline check of the ROOM-02 forward run. No ROS node, GUI, serial port or socket."""
import csv
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
from statistics import mean
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time
from types import SimpleNamespace
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "04_PC_Serial_Control/tools"),
                str(ROOT / "05_ROS2_Integration/bench/nav2_first_goal")]
from monitor_c46 import replay
from monitor_wifi183 import History, consume
from ros2_manual import ManualPad

DIGEST = "4de22c6afc871e6ae1d28acc52f2c0fa9860e7c02af777f5dfbe40e47058635c"
PWM = ("left_pwm", "right_pwm")
CPS = ("left_cps", "right_cps")
COUNTS = ("left_count", "right_count")
MM = 1687 / 19500


def pair(row, keys):
    return tuple(int(row[k]) for k in keys)


def distance(first, last):
    delta = [b - a for a, b in zip(pair(first, COUNTS), pair(last, COUNTS))]
    return dict(net_counts=delta, track_mean_mm=round(mean(delta) * MM, 4))


def history(archive, name):
    h = History()
    for page in map(json.loads, archive.open(name + "/wire.jsonl")):
        h.idle_reference = page.get("idle_reference") is True
        consume(h, page)
    return h


def replay_gate(folder):
    """Keep the simulated key pressed, change only the original USB close marker."""
    path = folder / "rx.time"
    raw = path.read_bytes()
    before, sep, end = raw.rpartition(b"closed ")
    assert sep and end.strip().count(b"\n") == 0
    path.write_bytes(before)
    now = time.monotonic()
    pad = SimpleNamespace(stop=Event(), pulse=now, started=now - 2.40,
                          seconds=2, folder=folder)
    assert ManualPad._held(pad)
    path.write_bytes(raw)
    assert not ManualPad._held(pad) and pad.stop.is_set()
    return True


def read():
    archive = HERE / "capture.zip"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == DIGEST
    with ZipFile(archive) as z, TemporaryDirectory() as tmp:
        pc = list(map(json.loads, z.open("drive/turn.jsonl")))
        assert pc[0]["direction"] == "FORWARD" and pc[0]["seconds"] == 2
        esp, stm = pc[0]["boots"]
        assert (esp, stm) == (3132350987, 579290365)
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract("drive/" + name, tmp)
        folder = Path(tmp) / "drive"
        us, audit = replay(folder)
        assert len(us) == 1650 and audit.issues == 1 and audit.problem == "missing CURRENT_ADC"
        raw = z.read("drive/raw.bin")
        assert sum(int(row.split()[1]) for row in gzip.decompress(
            z.read("drive/reads.time.gz")).splitlines()) == len(raw)
        assert b"ENC,seq=318,t_ms=31966," in raw and b"\nTRK183," not in raw
        stamps = (folder / "rx.time").read_text().splitlines()
        gate = replay_gate(folder)
        h = history(z, "drive")
        trial, = h.trials.values()
        assert h.errors == 3 and h.missing == h.before_start and trial["wifi_gap"] == 0
        assert trial == json.loads(z.read(f'drive/trial-{esp}-{stm}-{trial["base"]}.json'))
        assert trial["dv1_begin"]["owner"] == "ros2" and "stm_result" not in trial
        assert pc[0]["plan"] == "WGIFF9Oj2MCZ89Oj2MCZ8F_F_3w205005022F8"
        later = [history(z, name) for name in ("tail", "tail2")]
        assert [len(h.rows) for h in later] == [119, 89]
        for block in later:
            assert block.errors == 0 and block.missing == block.before_start
            assert all((x["esp_boot"], x["stm_boot"]) == (esp, stm)
                       and x["pair"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
                       and pair(x, COUNTS) == (918, 865)
                       and not any(pair(x, CPS) + pair(x, ("left_pwm_permille", "right_pwm_permille")))
                       for x in block.rows)
        assert all(x["k1"] == "BOTH_LOW" for x in later[-1].rows)
        final = later[-1].rows[-1]
    return pc, h, stamps, gate, final


def analyze(pc, history_rows, stamps, gate, final):
    sent = [x for x in pc if "sent" in x]
    sets = [x for x in sent if ",DV1_SET," in x["sent"]]
    assert len(sets) == 30 and all(",l=500,r=500," in x["sent"] for x in sets)
    assert len([x for x in sent if ",DV1_RUN," in x["sent"]]) == 1
    release, = [x for x in sent if ",RELEASE," in x["sent"]]
    assert sent[-1] == release and pc[-1]["done"] and pc[-1]["reason"] == "RELEASE"
    rx = [(x["ms"], x["received"]) for x in pc if "received" in x]
    assert any(x.get("kind") == "pv_ack" and x["q"] == 32 and x["accepted"] for _, x in rx)
    states = [(ms, x) for ms, x in rx if x.get("kind") == "pv_state"]
    off = next(ms for ms, x in states if x.get("state") == "OUTPUT_OFF")
    stop = next(ms for ms, x in states if x.get("state") == "STOPPED")
    ok, last = states[-1]
    assert last["phase"] == "LINK_OK" and last["state"] == "STOPPED"
    assert last["reason"] == "RELEASE" and last["still"] == [32534, 32634]
    assert release["ms"] < off < stop < ok
    sampled, pair_states, ages = {}, [], []
    for ms, x in rx:
        if x.get("source") != "STM_UART":
            continue
        assert [x["boot_id"], x["pair41"]["stm"]] == pc[0]["boots"]
        # S41 offers pause during DV1. Track live telemetry freshness separately.
        pair_states.append(x["pair41"]["state"])
        ages.append(x["stm_age_ms"])
        assert x["encoder_valid"] and x["stm_connected"] and not x["stm_stale"]
        assert 0 <= ages[-1] <= x["stm_age_limit_ms"]
        key = x["stm_t_ms"]
        if key in sampled:
            assert all(sampled[key][1][k] == x[k] for k in PWM + CPS + COUNTS)
        sampled.setdefault(key, (ms, x))
    assert pair_states[0] == pair_states[-1] == "MATCH"
    assert set(pair_states) == {"MATCH", "CHECK", "STALE"}
    assert list(sampled) == list(range(29734, 32635, 100))
    tel = [row for _, row in sampled.values()]
    common = [x for x in history_rows if [x["esp_boot"], x["stm_boot"]] == pc[0]["boots"]
              and x["tel_ms"] in sampled]
    assert len({x["tel_ms"] for x in common}) == 24
    for row in common:
        item = sampled[row["tel_ms"]][1]
        assert pair(row, CPS + COUNTS) == pair(item, CPS + COUNTS)
        assert (row["left_pwm_permille"], row["right_pwm_permille"]) == pair(item, PWM)
    active = [p for p in tel if any(pair(p, PWM))]
    assert [r["stm_t_ms"] for r in active] == list(range(30634, 32135, 100))
    assert all(all(0 < p <= 180 for p in pair(r, PWM)) for r in active)
    zero = tel[tel.index(active[-1]) + 1]
    assert all(not any(pair(r, PWM + CPS)) and pair(r, COUNTS) == (918, 867) for r in tel[-2:])
    assert pair(tel[0], COUNTS) == (0, 1)
    t0 = datetime.fromisoformat(pc[0]["pressed"])
    def elapsed(iso):
        return round((datetime.fromisoformat(iso) - t0).total_seconds() * 1000, 1)
    closed = elapsed(stamps[-1].split()[1])
    log = (HERE / "usb.log").read_text().splitlines()
    assert "STM32 STLink" in log[1] and "ttyACM0" in log[2]
    assert "usb 3-1.3: USB disconnect, device number 13" in log[-1]
    summary = dict(
        boots=pc[0]["boots"], pressed=pc[0]["pressed"], held_gate_replay=gate,
        pc_ms=dict(last_usb_line=elapsed(stamps[-2].split()[0]), last_set=sets[-1]["ms"],
                   recorder_closed=closed, release=release["ms"], output_off_received=off,
                   stopped_received=stop, link_ok_received=ok,
                   kernel_log=elapsed(log[-1].split()[0])),
        telemetry_count=len(tel), compared_with_history=len(common),
        max_tel_age_ms=max(ages), pair_states={k: pair_states.count(k) for k in sorted(set(pair_states))},
        last_ten_active_mean_cps=[mean(x[k] for x in active[-10:]) for k in CPS],
        total=distance(tel[0], tel[-1]),
        last_powered_sample_to_stop=distance(active[-1], tel[-1]),
        first_zero_sample_to_stop=distance(zero, tel[-1]),
        after_stop_gap_counts=distance(tel[-1], final)["net_counts"],
        final_volts=[final["j7_v"], final["j8_v"]], chassis_mm=None,
        physical_coast_mm=None, pwm_off_tick=None)
    return summary, sampled


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O for the capture checks.")
    pc, h, stamps, gate, final = read()
    report, samples = analyze(pc, h.rows, stamps, gate, final)
    if sys.argv[1:] == ["--csv"]:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        keys = ("stm_t_ms", "encoder_t_ms") + PWM + CPS + COUNTS
        writer.writerow(("pc_first_rx_ms", *keys))
        for ms, row in samples.values():
            writer.writerow((ms, *(row[k] for k in keys)))
    else:
        print(json.dumps(report, indent=2))
