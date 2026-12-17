"""Single-goal host receiver. The only input is a local pipe, never a device."""
import csv
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import time

from check_replay import native, replay, host_modules
from bridge import Sample, Trial, mapped, track_targets, convert


def monotonic_ms():
    return time.monotonic_ns() // 1_000_000


def record(number, values, reason="forward", owner=1):
    return (json.dumps([owner, number, monotonic_ms(), values, reason]) + "\n").encode()


def receive(proc, folder):
    # Only the artificial ARM / first zero (250 ms) are pre-filled. After
    # that, input ages and command spacing use host time, never Gazebo time.
    trial = Trial(1)
    pending = b""
    base = None
    emitted = 0
    source = []
    eof = False
    while not eof and trial.closed is None:
        # A blocked or dead producer cannot keep a sample fresh.
        messages = []
        if select.select([0], [], [], .002 if base is not None else None)[0]:
            chunk = os.read(0, 65536)
            eof = not chunk
            *lines, pending = (pending + chunk).split(b"\n")
            messages = [json.loads(line) for line in lines]
        if base is None:
            if not messages:
                continue
            base = messages[0][2]
            proc.stdin.write(replay.PRELUDE)
        now = monotonic_ms() - base
        samples = []
        stop = "owner_closed" if eof else None
        for owner, number, stamp, values, reason in messages:
            source.append([owner, number, stamp-base, values, reason, now])
            if reason != "forward":
                stop = reason
            samples.append(Sample(owner, number, stamp-base, tuple(values)))
        trial.tick(now, samples, stop)
        for frame in trial.frames[emitted:]:
            if frame.kind == "DISARM" and trial.closed == "owner_closed":
                proc.stdin.write(f"{replay.START+now} @CLOSE\n")
            else:
                proc.stdin.write(replay.encode(trial.frames).splitlines()[-1] + "\n")
            proc.stdin.flush()
            emitted += 1
    if base is None:
        raise RuntimeError("No goal input")
    # Keep draining the private pipe. Late input cannot create another trial.
    # The native fixture checks the spent ticket AND a new ticket after stop.
    last = trial.frames[-1]
    assert last.kind == "DISARM"
    poll_at = last.at + 220
    while monotonic_ms() - base < poll_at:
        time.sleep(.002)
    check = "@REPLAY" if len(trial.frames) >= 2 and trial.frames[-2].v else "@CHECK"
    proc.stdin.write(f"{replay.START+poll_at} {check}\n")
    proc.stdin.close()
    assert proc.wait(timeout=5) == 0
    (folder/"source.json").write_text(json.dumps(source) + "\n")
    rows = list(csv.DictReader((folder/"native.csv").open()))
    sent = trial.frames[:-1]
    assert [r["event"] for r in rows[:2]] == ["ARM", "CMD"]
    assert len(rows) == len(sent)+5
    assert rows[-3]["event"] == ("OWNER_CLOSED" if eof else "DISARM")
    assert rows[-2]["event"] == ("REPLAY_REJECTED" if check == "@REPLAY" else "CHECK")
    assert rows[-1]["event"] == "END"
    assert all((r["state"], r["left_pwm"], r["right_pwm"]) ==
               ("DISARMED", "0", "0") for r in rows[-3:])
    with (folder/"targets.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["ms", "sample", "age_ms", "vx_mmps", "w_mradps",
                         "left_mm_s", "right_mm_s", "left_pwm", "right_pwm"])
        for cmd, row in zip(sent, rows[2:-3], strict=True):
            v,w = convert(cmd.sample.twist)
            left,right = track_targets(v,w)
            pwm = int(row["left_pwm"]), int(row["right_pwm"])
            assert row["state"] == "ARMED" and row["event"] == "CMD"
            assert int(row["ms"]) == replay.START + cmd.at
            assert (int(row["vx_mmps"]), int(row["w_mradps"])) == (v,w)
            assert pwm == mapped(v,w) and left*pwm[0] >= 0 and right*pwm[1] >= 0
            writer.writerow([cmd.at, cmd.sample.number, cmd.at-cmd.sample.stamp_ms, v,w,
                             round(left,5), round(right,5), *pwm])
    result = dict(reason=trial.closed, inputs=len(source), commands=len(sent),
                  different=sum(bool(x.w) for x in sent), stop_ms=last.at,
                  start_host_ms=base, replay=rows[-2]["event"], final=rows[-1]["state"],
                  max_age_ms=max((x.at-x.sample.stamp_ms for x in sent),default=None))
    (folder/"receiver.json").write_text(json.dumps(result,indent=2)+"\n")
    while not eof and os.read(0,65536):
        pass


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    folder = Path(sys.argv[1])
    with host_modules(), native.receiver() as binary, (folder/"native.csv").open("wb") as output:
        with subprocess.Popen(["stdbuf","-oL",str(binary)], stdin=subprocess.PIPE,
                              stdout=output, text=True) as proc:
            print("READY", flush=True)
            receive(proc,folder)
