"""Join an isolated test domain briefly without subscribing to robot topics."""
import os
from pathlib import Path
import sys
import time

import rclpy
from std_msgs.msg import UInt64

sys.path.insert(0, os.environ["TMR_LOCAL_BENCH"])
from local_dds import check_local

check_local(os.environ)
rclpy.init(args=[])
node = rclpy.create_node("extra" + sys.argv[1], enable_rosout=False)
try:
    node.create_subscription(UInt64, "/isolated_timing_other", lambda _: None, 10)
    threads = [p.read_text().strip() for p in Path("/proc/self/task").glob("*/comm")]
    print("dds_shm", any(t.startswith("dds.shm") for t in threads), flush=True)
    end = time.monotonic() + 2.5
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=.02)
finally:
    node.destroy_node()
    rclpy.shutdown()
