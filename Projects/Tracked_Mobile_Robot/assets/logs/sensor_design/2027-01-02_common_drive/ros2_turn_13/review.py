"""Replay the two manual turns without opening the robot or a serial device."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183
from monitor_wifi183 import History, consume

SHA256 = {
    12: "843efc7f632118076bae92aabe3a970428801b152b9708dcf94ae9e7ac9375ad",
    13: "0ba4a1fb4bc77789bbff8f329e5e7c3608433be1a64d351be6e2f3ed51e4f641",
}
OUTPUT = ("left_pwm_permille", "right_pwm_permille")
SPEED = ("left_cps", "right_cps")
COUNT = ("left_count", "right_count")


def counts(row):
    return tuple(int(row[k]) for k in COUNT)


def read(turn):
    path = HERE.parent / f"ros2_turn_{turn}" / "capture.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA256[turn]
    with ZipFile(path) as archive:
        pc = list(map(json.loads, archive.open("drive/turn.jsonl")))
        esp, stm = pc[0]["boots"]
        history, ids = History(), []
        for page in map(json.loads, archive.open("drive/wire.jsonl")):
            consume(history, page)
            lines = page.get("body", "").splitlines()
            if lines and lines[0].startswith(f"W183,1,{esp},"):
                assert not any(",X," in row for row in lines[1:])
                ids.extend(int(row.split(",")[0]) for row in lines[1:])
        assert ids == list(range(1, {12: 6432, 13: 4654}[turn] + 1))
        (trial,) = history.trials.values()
        assert [trial["esp_boot"], trial["stm_boot"]] == [esp, stm]
        assert trial == json.loads(archive.read(f'drive/trial-{esp}-{stm}-{trial["base"]}.json'))
        (result,) = [track183(line) for line in archive.open("drive/raw.bin")
                     if line.startswith(b"TRK183,")]
        assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
        tel = {x["tel_ms"]: x for x in history.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)}
        if turn == 13:
            assert history.errors == 1 and history.problem == "#26677 X,rx"
            assert history.before_start == history.missing
            check_capture(archive, tel, esp, result["gd_on"])
    return pc, trial, tel


def check_capture(archive, tel, esp, on):
    with TemporaryDirectory() as temp:
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            archive.extract("drive/" + name, temp)
        usb, audit = replay(Path(temp) / "drive")
    assert len(usb) == 1434 and not audit.issues
    # The monitor associates Wi-Fi state with USB rows. Repeated timestamps are possible.
    matched = [x for x in usb if x.get("esp_boot") == esp and x.get("tel_ms", 0) >= on
               and "left_pwm_permille" in x]
    assert len(matched) == 959
    assert all(x[k] == tel[x["tel_ms"]][k] for x in matched for k in OUTPUT + SPEED + COUNT)
    assert all(x["reason"] == "ESTOP_ACTIVE" and x["k1"] == "BOTH_LOW"
               and not any(x[k] for k in OUTPUT + SPEED) for x in usb[-100:])
    tail = list(map(json.loads, archive.open("drive/status.jsonl")))[-100:]
    assert len(tail) == 100 and all(x["reason"] == "ESTOP_ACTIVE" and x["boot_id"] == esp
               and x["k1"]["state"] == "BOTH_LOW" and x["pair41"]["state"] == "MATCH"
               and not any(x[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
               for x in tail)
    print("13 USB rows", len(usb), "status joins", len(matched), "final 100 low, stopped, S0")


def check_left(pc, trial, end):
    esp, stm = pc[0]["boots"]
    assert (esp, stm) == (99059315, 3679283313)
    assert (trial["stm_result"]["gd_on"], trial["stm_result"]["gd_off"]) == (22436, 24436)
    sent = [r["sent"] for r in pc if "sent" in r]
    assert len(sent) == 40 and sent[0] == "HELLO"
    assert sent[1] == f"BV,DV1_RUN,b={esp},s=1,q=1,k=1,v=WGIRF9Oj2MCZ89Oj2MCZ8F_F_3w20500505986"
    assert all(s.startswith(f"BV,DV1_SET,b={esp},s=1,q={q},") and ",sel=1,l=-500,r=500,age=" in s
               for q, s in enumerate(sent[2:], 2))
    rx = [(r["ms"], r["received"]) for r in pc if "received" in r]
    acks = [(ms, x) for ms, x in rx if x.get("kind") == "pv_ack"]
    assert [x["q"] for _, x in acks] == list(range(1, 40))
    assert all(x["accepted"] and x["boot"] == esp and x["session"] == 1 for _, x in acks)
    closing = [(ms, x) for ms, x in rx if x.get("phase") in ("LINK_STOP", "LINK_OK")]
    assert [(ms, x["phase"], x["state"]) for ms, x in (closing[0], *closing[-2:])] == [
        (2891, "LINK_STOP", "OUTPUT_OFF"), (3430, "LINK_STOP", "STOPPED"), (3490, "LINK_OK", "STOPPED")]
    assert acks[-1][0] == 2890 and end == rx[-1][1]
    assert all(x["reason"] == "TIME_LIMIT" and x["source"] == "ros2" and x["fresh"]
               and (x["boot"], x["stm"], x["control"]) == (esp, stm, trial["dv1_begin"]["control"])
               and x["session"] == x["owner"] == 1 and (x["accepted"], x["applied"]) == (37, 36)
               for _, x in closing)
    status = [x for _, x in rx if x.get("source") == "STM_UART"]
    assert sum(x["pair41"]["state"] == "STALE" for x in status) == 42
    assert all(not x["stm_stale"] for x in status)
    assert (max(x["stm_age_ms"] for x in status), max(x["k1"]["age_ms"] for x in status)) == (94, 100)
    web, targets, feedback = ([x for x in trial["events"] if x.get("dv1") == kind]
                              for kind in ("WS_SET", "SET", "FEEDBACK"))
    assert [x["q"] for x in web] == list(range(2, 40))
    assert all(x["decision"] == "accepted" for x in web)
    assert [x["target_seq"] for x in web] == [x["target_seq"] for x in targets] == list(range(1, 39))
    assert all(x["targets"] == [-500, 500] for x in targets)
    assert [x["state"] for x in feedback[-2:]] == ["OUTPUT_OFF", "STOPPED"]
    assert all(x["end_reason"] == "TIME_LIMIT" and x["control"] == end["control"]
               and x["tx"] == trial["base"] + 37 and x["accepted_seq"] == 37
               and x["applied_seq"] == 36 for x in feedback[-2:])
    assert (web[-1]["ws_rx_ms"], targets[-1]["esp_rx_ms"], feedback[-2]["esp_rx_ms"],
            feedback[-1]["esp_rx_ms"]) == (19340, 19342, 19376, 19877)
    assert end["still"] == [24934, 25034]
    print("13 last sequence ESP / STM accepted / applied", targets[-1]["target_seq"],
          end["accepted"], end["applied"], "PC stop-to-return ms", closing[-1][0] - closing[0][0])


def review(turn):
    pc, trial, tel = read(turn)
    result = trial["stm_result"]
    on, off = result["gd_on"], result["gd_off"]
    assert (off - on, result["gd_reason"], result["gd_updates"]) == (2000, "time", 17)
    assert pc[0]["seconds"] == 2 and pc[0]["direction"] == {12: "RIGHT", 13: "LEFT"}[turn]
    assert pc[-1]["done"] and pc[-1]["reason"] == "TIME_LIMIT"
    (end,) = [r["received"] for r in pc if r.get("received", {}).get("phase") == "LINK_OK"]
    assert end["state"] == "STOPPED" and not any(end[k] for k in ("left", "right", "lc", "rc"))
    if turn == 13:
        check_left(pc, trial, end)
    sign = 1 if turn == 12 else -1
    active = [x for ms, x in tel.items() if on <= ms < off]
    assert len(active) == 20 and all(0 < sign * x[OUTPUT[0]] <= 180 and
                                    -180 <= sign * x[OUTPUT[1]] < 0 for x in active)
    after = [x for ms, x in tel.items() if ms >= off]
    assert len(after) == {12: 1109, 13: 940}[turn] and all(not any(x[k] for k in OUTPUT) for x in after)
    before = tel[max(ms for ms in tel if ms < on)]
    assert 0 < on - before["tel_ms"] <= 100 and not any(before[k] for k in OUTPUT + SPEED)
    assert len(end["still"]) == 2 and off < end["still"][0] < end["still"][1]
    start = counts(before)
    final = tuple(map(int, end["counts"]))
    for ms in end["still"]:
        x = tel[ms]
        assert x["state"] == "DISARMED" and not any(x[k] for k in SPEED) and counts(x) == final
    delta = tuple(b - a for a, b in zip(start, final))
    assert delta == {12: (873, -735), 13: (-867, 742)}[turn]
    print(turn, "PWM ms", off - on, "start", start, "final", final, "net", delta, "post-off rows", len(after))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    for number in (12, 13):
        review(number)
