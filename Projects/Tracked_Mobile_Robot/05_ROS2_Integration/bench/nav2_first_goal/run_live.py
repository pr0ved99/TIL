"""ROOM-02 PC bench. Mirror the final publisher into an isolated child process."""
from contextlib import contextmanager
import json
from pathlib import Path
import runpy
import subprocess
import sys
from unittest.mock import patch

from live_receiver import record
from check_replay import ARCHIVE

HERE = Path(__file__).resolve().parent
ROOM_RUN = ARCHIVE.with_name("2026-12-14_sensor_link_30")
sys.path.insert(0, str(ROOM_RUN))
import output_gate


@contextmanager
def receiver(folder, stdin=subprocess.PIPE):
    folder.mkdir(parents=True)
    with subprocess.Popen([sys.executable, "-B", str(HERE/"live_receiver.py"), str(folder)],
                          stdin=stdin, stdout=subprocess.PIPE, bufsize=0) as child:
        if child.stdout.readline() != b"READY\n":
            raise RuntimeError("Host receiver failed to start")
        try:
            yield child
        finally:
            if child.stdin is not None:
                child.stdin.close()
            try:
                code = child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.kill()
                raise
        if code:
            raise RuntimeError(f"Host receiver failed with status {code}")


def simulate(mode, folder):
    if mode not in ("arrive", "cancel"):
        raise ValueError("Specify arrive or cancel")
    with receiver(folder) as child:
        class ObservedGate(output_gate.OutputGate):
            def __init__(self, publish):
                number = 0

                def mirror(values, reason):
                    nonlocal number
                    number += 1
                    frame = record(number, values, reason)
                    publish(values, reason)
                    if child.stdin.write(frame) != len(frame):
                        raise RuntimeError("Incomplete pipe write")
                super().__init__(mirror)

        args = [str(ROOM_RUN/"run.py"), mode, "2703", str(folder/"ros")]
        if mode == "cancel":
            args += ["--offset-ms","4500","--phase-ms","16","--delayed-test"]
        # The archived runner retains its checksum, empty domain, graph,
        # loopback, unique GZ partition and headless Gazebo checks.
        with patch.object(output_gate, "OutputGate", ObservedGate), patch.object(sys, "argv", args):
            runpy.run_path(args[0], run_name="__main__")
    metrics, result = verify(mode, folder)
    (folder/"motion.json").write_text(json.dumps(metrics,indent=2)+"\n")
    print(mode, result, metrics["world_goal_cm"], "cm", flush=True)


def verify(mode, folder):
    import audit
    metrics = audit.audit(folder/"ros",audit.setup())
    result = json.loads((folder/"receiver.json").read_text())
    events = json.loads((folder/"ros/timeline.json").read_text())
    source = json.loads((folder/"source.json").read_text())
    out = [x for x in events if x["kind"].startswith("out_")]
    assert len(out) >= len(source) > 1
    for i, (owner, n, ms, values, reason, seen) in enumerate(source):
        assert owner == 1 and n == i+1 and 0 <= seen-ms < 150
        assert out[i]["value"] == values and out[i]["kind"] == "out_"+reason
        assert 0 <= out[i]["mono_ns"]//1000000 - (ms+result["start_host_ms"]) < 20
    assert not any(any(r["value"]) for r in out[len(source):])
    assert result["commands"] > 10 and result["different"] > 0
    assert result["reason"] == ("cancel" if mode == "cancel" else "zero")
    assert result["replay"] == "REPLAY_REJECTED" and result["final"] == "DISARMED"
    return metrics, result


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        sys.exit("Run under local_dds.py with arrive|cancel and a new directory")
    simulate(sys.argv[1], Path(sys.argv[2]).resolve())
