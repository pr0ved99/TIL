"""One explicit ROS 2 PI session over the ESP32 /ws/ros2 endpoint.

Only main() opens a socket. One stamped input creates at most one SET.
No automatic reconnect, no topic republishing and no cached speed heartbeat.
"""
import argparse
from collections import deque
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit

from drive_converter import Identity, ros2_set

ROOT = Path(__file__).resolve().parents[3]
sys.path.extend([str(ROOT/"03_Firmware"/"tests"),str(ROOT/"04_PC_Serial_Control"/"tools")])
from analyze_encoder_distance import coefficient, DEFAULT_MODEL
from wifi183 import settings

MM_PER_COUNT = float(coefficient(json.loads(DEFAULT_MODEL.read_text())))
RUN_WAIT_SECONDS = 0.18  # One receive budget, never renewed by periodic WAIT frames.


class Drive:
    def __init__(self, plan, *, observe_rejected_stop=False):
        config = settings(plan)
        if not plan.startswith("WGI") or "X" in config["directions"]:
            raise ValueError("expected a TRK183 W plan for two ground PI axes")
        self.plan = plan
        self._timed = config["seconds"] > 0
        self.ws = self.boot = self.stm = self.q = 0
        self.identity = None
        self.last_stamp = 0
        self.finished = self.closing = False
        self.last_ack = 0
        self.rejected_set = None
        self.rejected_release = None
        self._observe_rejected_stop = observe_rejected_stop and self._timed
        self._applied_before_set = 0
        self._off_sequences = None
        self._last_op = None
        self._at_limit = False
        self._wait_until = None

    @property
    def timed(self):
        return self._timed

    def frame(self, op, tail):
        self.q += 1
        self._last_op = op
        return f"BV,{op},b={self.boot},s={self.ws},q={self.q},{tail}"

    def release(self, *, replace_unsent_set=False):
        if self.q and not self.finished and not self.closing:
            if replace_unsent_set:
                # Only before the first write attempt. An in-flight SET owns
                # its sequence even if its ACK has not arrived.
                if self._last_op != "DV1_SET" or self.q != self.last_ack + 1:
                    raise ValueError("no unsent SET to replace")
                self.q -= 1
            self.closing = True
            return self.frame("RELEASE", "sel=1")

    def _ack(self, x):
        q = x["q"]
        if type(q) is not int or q > self.q:
            raise ValueError("rejected or unordered acknowledgement")
        rejected = (x["accepted"] is False and x.get("finished_sel") == 0
                    and x.get("aborted_sel") == 0)
        if self.rejected_set is not None:
            # A rejected SET closes this ESP session to further input. Its
            # one cleanup RELEASE may also be refused. Neither is an ACK.
            if (rejected and self.rejected_release is None and self.closing
                    and self._last_op == "RELEASE" and q == self.q == self.rejected_set + 1):
                self.rejected_release = q
                return None
            raise ValueError("rejected or unordered acknowledgement")
        if q != self.last_ack + 1:
            raise ValueError("rejected or unordered acknowledgement")
        if x["accepted"] is True:
            self.last_ack = q
            self._wait_until = None
            return None
        if rejected and self._last_op == "DV1_SET" and q == self.q:
            if self._at_limit:
                self.rejected_set = q
                return None
            if self._observe_rejected_stop and self._applied_before_set and not self.closing:
                # Preserve immediate RELEASE. The bounded turn reader can
                # still observe OUTPUT_OFF and STOPPED on this same socket.
                self.rejected_set = q
                return self.release()
        raise ValueError("rejected or unordered acknowledgement")

    def _check_rejected_stop(self, x):
        if self._last_op == "RELEASE":
            seq = x.get("accepted"), x.get("applied")
            if (not all(type(v) is int for v in seq)
                    or not self._applied_before_set <= seq[1] <= seq[0] <= self.rejected_set - 2
                    or x.get("k44") != 0 or x.get("reason") != "TIME_LIMIT"):
                raise ValueError("invalid end after rejected SET")
            if self._off_sequences is None:
                if not self._at_limit:
                    raise ValueError("missing output-off report")
                self._off_sequences = seq
            if seq != self._off_sequences:
                raise ValueError("terminal sequences changed")
            if x["phase"] == "LINK_OK" and x.get("tick") != x["still"][1]:
                raise ValueError("stale stop evidence")
        if not self._at_limit and (x["phase"] != "LINK_OK" or x.get("reason") != "TIME_LIMIT"):
            raise ValueError("end changed after rejected SET")

    def update(self, x, sample, now_ns):
        """Return one text frame or None. sample is (source time ns, six SI values)."""
        if self.finished or x.get("kind") not in ("pv_ack", "pv_state"):
            return None
        if self.q and (x["boot"],x["session"]) != (self.boot,self.ws):
            raise ValueError("ESP or socket changed")
        if x["kind"] == "pv_ack":
            return self._ack(x)
        if not x.get("dv1") or not x.get("fresh") or not x.get("drive"):
            raise ValueError("DV1 unavailable")
        if not self.q:
            if x["owner"] or x["phase"] != "WAIT" or any(x[k] for k in ("left","right","lc","rc")):
                raise ValueError("busy or moving")
            if not x.get("k44") or not sample:
                return None
            self.boot,self.ws,self.stm = x["boot"],x["session"],x["stm"]
            stamp,values = sample
            if stamp <= 0 or len(values) != 6 or any(values) or not 0 <= now_ns-stamp < 150_000_000:
                raise ValueError("start requires a fresh zero TwistStamped")
            self.last_stamp = stamp
            self._wait_until = time.monotonic() + RUN_WAIT_SECONDS
            return self.frame("DV1_RUN",f"k={x['k44']},v={self.plan}")
        # A periodic idle snapshot may already be in flight when RUN leaves the PC.
        # It grants no ownership, consumes no input and cannot cause a second RUN.
        if x["phase"] == "WAIT":
            if (self._wait_until is None or self.q != 1 or self.last_ack or self.closing
                    or x["stm"] != self.stm or x["owner"] != 0 or x.get("sel") != 0
                    or x.get("source") or x.get("control") or x.get("reason")
                    or not (x.get("k44") or x.get("wait44"))
                    or any(x[k] for k in ("left", "right", "lc", "rc"))):
                raise ValueError("unexpected WAIT")
            if time.monotonic() >= self._wait_until:
                raise TimeoutError("WAIT persisted after RUN")
            return None
        self._wait_until = None
        if x["phase"] == "OPENING" and not self.identity and x["owner"] == self.ws:
            return None
        if x["owner"] != self.ws or x["source"] != "ros2" or x["stm"] != self.stm or x["sel"] != 1:
            raise ValueError("control changed")
        identity = Identity("ros2",self.boot,self.stm,x["control"])
        if self.identity and self.identity != identity:
            raise ValueError("session changed")
        self.identity = identity
        self._at_limit = (self._timed and x["phase"] == "LINK_STOP"
                          and x.get("reason") == "TIME_LIMIT" and x.get("k44") == 0
                          and x.get("state") in ("OUTPUT_OFF", "STOPPED"))
        if self.rejected_set is not None:
            self._check_rejected_stop(x)
        if x["phase"] in ("LINK_OK","LINK_ABORTED"):
            if (x["state"] != "STOPPED" or x["reason"] == "NONE" or
                    (x["still"][1]-x["still"][0]) % 2**32 != 100 or
                    any(x[k] for k in ("left","right","lc","rc"))):
                raise ValueError("incomplete stop evidence")
            self.finished = True
            if x["phase"] == "LINK_ABORTED":
                raise RuntimeError("STM32 stop confirmed: " + x["reason"])
            return None
        if x["phase"] == "LINK_STOP":
            self.closing = True
            return None
        if x["phase"] != "LINK":
            raise ValueError(x["reason"])
        if self.closing or self.q != self.last_ack or not x["k44"] or not sample:
            return None
        stamp,values = sample
        if stamp <= self.last_stamp or now_ns < stamp:
            return self.release()
        self.last_stamp = stamp
        age = (now_ns-stamp + 999999)//1000000
        target = ros2_set(identity,self.q,0,age,values,mm_per_count=MM_PER_COUNT)
        if target is None:
            return self.release()
        applied, accepted = x.get("applied"), x.get("accepted")
        self._applied_before_set = (
            applied if type(applied) is int and type(accepted) is int
            and 0 < applied <= accepted < self.q and x.get("state") in ("ACCEPTED", "APPLIED")
            and x.get("reason") == "NONE" else 0
        )
        return self.frame("DV1_SET",f"k={x['k44']},sel=1,l={target.left_cps},r={target.right_cps},age={age}")


def stamped(message):
    t, v = message.header.stamp, message.twist
    return (t.sec*10**9+t.nanosec, (v.linear.x,v.linear.y,v.linear.z,
                                    v.angular.x,v.angular.y,v.angular.z))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True, help="ws://HOST/ws/ros2")
    parser.add_argument("--topic", required=True, help="geometry_msgs/msg/TwistStamped")
    parser.add_argument("--plan", required=True, help="38-character WGI plan from the PI panel")
    parser.add_argument("--execute", action="store_true", help="allow an actual DV1 session")
    args = parser.parse_args()
    url = urlsplit(args.endpoint)
    if (url.scheme not in ("ws","wss") or not url.hostname or url.path != "/ws/ros2"
            or url.query or url.fragment or url.username):
        parser.error("expected the explicit /ws/ros2 endpoint")
    drive = Drive(args.plan)
    if not args.execute:
        print("Plan validated offline. No ROS subscription or WebSocket.")
        return

    import rclpy
    import websocket
    from geometry_msgs.msg import TwistStamped
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy

    rclpy.init(args=[])
    node = rclpy.create_node("tmr_dv1")
    latest = deque(maxlen=1)
    qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT,
                     durability=DurabilityPolicy.VOLATILE)
    node.create_subscription(TwistStamped,args.topic,lambda m: latest.append(stamped(m)),qos)
    ws = None
    try:
        ws = websocket.create_connection(args.endpoint,timeout=.2,redirect_limit=0)
        ws.send("HELLO")
        deadline = time.monotonic()+5
        while rclpy.ok() and not drive.finished:
            x = json.loads(ws.recv())
            if not drive.q and time.monotonic() >= deadline:
                raise TimeoutError("no fresh zero before start")
            if x.get("kind") == "pv_state":
                rclpy.spin_once(node,timeout_sec=0)
            request = drive.update(x,latest[-1] if latest else None,time.time_ns())
            if request:
                latest.clear()
                ws.send(request)
            if x.get("kind") == "pv_state":
                print(json.dumps(x,separators=(",",":")),flush=True)
    finally:
        try:
            if ws is not None:
                try:
                    end = drive.release()
                    if end:
                        ws.send(end)
                finally:
                    ws.close(timeout=.2)
        finally:
            node.destroy_node()
            rclpy.try_shutdown()


if __name__ == "__main__":
    main()
