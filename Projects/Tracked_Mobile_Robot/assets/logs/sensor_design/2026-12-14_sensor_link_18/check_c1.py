"""Use only local ROS and a mock GET server to test delayed subscription and HTTP waits."""
import base64
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import zlib

from analyze import bag
from check_recording import BENCH, wait
from local_dds import check_local, UDP
from map_replay import background


class Fixture(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        assert self.path == "/c1/scan"
        self.server.gets += 1
        i = self.server.gets
        if i == 2:
            time.sleep(.65)
            self.close_connection = True
            return
        data = b"\xa0\x0f"*720
        line = f"C1B1 {i} 720 {zlib.crc32(data):08x} ".encode()+base64.b64encode(data)+b"\n"
        self.send_response(200 if i <= 5 else 204)
        self.send_header("Content-Length",str(len(line) if i <= 5 else 0))
        self.end_headers()
        if i == 4:
            self.wfile.write(line[:40])
            time.sleep(.65)
            self.close_connection = True
            return
        if i <= 5:
            self.wfile.write(line)


def verify(folder, server, fast_retry=False, wait_mapper=False):
    url = f"http://127.0.0.1:{server.server_port}/c1/scan"
    log, recorded = folder/"bridge.log", folder/"record.log"
    topics = ("/c1_live/scan","/c1_live/front_range")
    command = [sys.executable,"-u",str(BENCH.parent/"rplidar_c1/live_esp_frame.py"),url,"--wait-for-recorder"]
    if fast_retry:
        command.append("--fast-retry")
    if wait_mapper:
        command.append("--wait-for-mapper")
    with background(command,log) as bridge, ExitStack() as stack:
        time.sleep(2.0)
        assert bridge.poll() is None and server.gets == 0, log.read_text()[-500:]
        with background(["ros2","bag","record","-s","mcap","--disable-keyboard-controls",
                         "-o",str(folder/"bag"),"--topics",*topics],recorded) as rec:
            if wait_mapper:
                wait(lambda: "All requested topics are subscribed" in recorded.read_text(),rec,6)
                time.sleep(.4)
                assert server.gets==0
                stack.enter_context(background([sys.executable,str(BENCH.parent/"rplidar_c1/room_mapper.py"),
                                                str(folder/"grid")],folder/"mapper.log"))
            wait(lambda:"Published C1 scan 5" in log.read_text(),bridge,10)
            time.sleep(.35)
            assert rec.poll() is None
    messages,_ = bag(folder)
    scans, labels = [messages[k] for k in topics]
    numbers = [int(re.search(r"\[#(\d+)\]",m.text)[1]) for m in labels]
    assert numbers == [1,3,5] and len(scans) == len(labels)
    assert all(a.header == b.header for a,b in zip(scans,labels))
    text = log.read_text()
    errors = re.findall(r"phase=(\w+) phase_ms=([0-9.]+)",text)
    assert [e[0] for e in errors] == ["headers","body"], text[-600:]
    assert text.count("C1 scan sequence expected") == 2
    traces = [json.loads(line.split(" tcp=",1)[1]) for line in text.splitlines()
              if " tcp=" in line and "phase=" in line]
    assert len(traces)==2 and all(t["send_ns"] for t in traces)
    return dict(mock_only=True,http_tcp=traces,get_before_recorder=0,waited_for_mapper=wait_mapper,paired_recorded_ids=numbers,
                delayed_requests=[2,4],phase_wait_ms={k:float(v) for k,v in errors},reported_gaps=2)


if __name__=="__main__":
    check_local(os.environ)
    if any(os.getenv(k)!=v for k,v in UDP.items()) or subprocess.check_output(["ros2","node","list","--no-daemon"]).strip():
        sys.exit("Use local_dds.py with an empty local domain")
    with tempfile.TemporaryDirectory() as d, ThreadingHTTPServer(("127.0.0.1",0),Fixture) as http:
        http.gets = 0
        thread = threading.Thread(target=http.serve_forever,daemon=True)
        thread.start()
        try:
            print(json.dumps(verify(Path(d),http,"--fast-retry" in sys.argv,"--wait-for-mapper" in sys.argv),indent=2))
        finally:
            http.shutdown()
            thread.join()
