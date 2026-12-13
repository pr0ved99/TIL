"""Measure actual rclpy publish() spans, for a PC loopback trial only."""
import os
from pathlib import Path
import runpy
import sys
import time
from rclpy.publisher import Publisher

bench = Path(os.environ["TMR_LOCAL_BENCH"])
log = Path(os.environ["TMR_LOCAL_TIMES"])
source = log.parent / "host"
if "--host-file" in sys.argv and Path(sys.argv[sys.argv.index("--host-file")+1]) != source:
    raise RuntimeError("Unexpected host file")
if not source.read_text().strip().startswith("127.0.0.1:"):
    raise RuntimeError("Local replay only")
sys.path.insert(0, str(bench))
original = Publisher.publish
calls = []


def measured(pub, msg):
    t0 = time.monotonic_ns()
    at = time.time_ns()
    original(pub, msg)
    calls.append((pub.topic_name, at, time.monotonic_ns()-t0))


Publisher.publish = measured
try:
    runpy.run_path(str(bench/"wifi_motion.py"), run_name="__main__")
finally:
    with log.open("x") as f:
        print("topic,unix_ns,duration_ns", file=f)
        for call in calls:
            print(*call, sep=",", file=f)
