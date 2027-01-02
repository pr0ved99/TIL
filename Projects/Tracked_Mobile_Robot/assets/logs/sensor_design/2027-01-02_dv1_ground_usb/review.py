"""Replay the 2027-01-02 USB-only boot with local monitors. No device access."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay
from monitor_wifi183 import History, consume

SHA256 = "6ec5d270268f53181d7d6f95da9f7982fa60cc2631d84e6ddea57743b976277c"
ESP, STM = 2110901980, 2960856642


def check_stopped(row, suffix=""):
    assert row["state"] == "FAULT" and row["reason"] == "ESTOP_ACTIVE"
    assert row["encoder_valid"] and row["err"] == 1 and row["drop"] == 0
    for side in ("left", "right"):
        assert row[side + "_pwm" + suffix] == row[side + "_cps"] == 0
        assert int(row[side + "_count"]) == 0


def main():
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    path = HERE / "capture.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA256
    history, stream = History(), []
    with ZipFile(path) as z, TemporaryDirectory() as tmp:
        assert z.testzip() is None
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract("usb/" + name, tmp)
        usb, audit = replay(Path(tmp) / "usb")
        raw = z.read("usb/raw.bin").decode("ascii").splitlines()
        status = list(map(json.loads, z.open("usb/status.jsonl")))
        errors = z.read("usb/wifi.log").decode().splitlines()
        for page in map(json.loads, z.open("usb/wire.jsonl")):
            consume(history, page)
            stream.extend(page["body"].splitlines()[1:])

    assert len(errors) == 1 and errors[0].endswith("timed out")
    assert errors[0].split()[0] < status[0]["local_time"]
    assert len(status) == 274 and max(r["stm_age_ms"] for r in status) == 103
    for r in status:
        pair = r["pair41"]
        assert (r["boot_id"], pair["stm"], pair["mode"], pair["state"]) == (ESP, STM, "TRK183", "MATCH")
        assert r["stm_connected"] and not r["stm_stale"] and r["startup_state"] == "READY"
        assert r["k1"]["valid"] and r["k1"]["state"] == "BOTH_LOW"
        check_stopped(r)

    assert not (history.errors or history.problem or history.missing or history.before_start or history.trials)
    assert [int(line.split(",", 1)[0]) for line in stream] == list(range(1, 1669))
    expected = ["WAIT"] * 4 + ["STARTUP"] * 2 + ["CHECK"] * 2 + ["MATCH"] * 411
    assert [r["pair"] for r in history.rows] == expected
    for r in history.rows:
        assert r["mode"] == "TRK183" and r["esp_boot"] == ESP
        if r["pair"] == "MATCH":
            assert r["stm_boot"] == STM
        check_stopped(r, "_permille")

    assert not (audit.issues or audit.problem)
    assert [r["seq"] for r in usb] == list(range(1, 419))
    assert [r["k1"] for r in usb] == ["PENDING"] + ["BOTH_LOW"] * 417
    assert all(r["usb_err"] == 0 for r in usb)
    # Compare independent raw records. The USB monitor joins PWM from Wi-Fi.
    wire = [line.split(",", 2)[2] for line in stream]
    for prefix, count in (("K1,", 418), ("IMU_GYRO,rx_ms=", 416)):
        records = [line for line in raw if line.startswith(prefix)]
        assert len(records) == count
        assert records == [line for line in wire if line.startswith(prefix)]
    enc = [line for line in raw if line.startswith("ENC,")]
    assert len(enc) == 420 and all(line.endswith(",tim3=32768,tim5=2147483648") for line in enc)
    links = [dict(f.split("=") for f in line.split(",")[1:]) for line in raw if line.startswith("LINK_ERR,")]
    assert len(links) == 42 and all(r["err"] == r["ore"] == "1" and r["lost"] == "0" for r in links)

    print(f"ESP {ESP}, STM {STM} | {len(status)} MATCH | {len(history.rows)} ESTOP_ACTIVE | PWM/CPS 0")
    print(f"{len(stream)} records | identical K1 418, gyro 416 | ENC {len(enc)} unchanged")
    for key in ("j7_v", "j8_v"):
        mv = [r[key] * 1000 for r in usb]
        print(f"{key[:2].upper()} {min(mv):.3f}–{max(mv):.3f} mV")


if __name__ == "__main__":
    main()
