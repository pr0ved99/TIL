"""Opt-in PC costmap comparison. Input is the chassis-masked C1 LaserScan."""
from pathlib import Path
import numpy as np
import yaml

from nav2_msgs.msg import Costmap
from nav2_msgs.srv import GetCostmap
from rclpy.qos import DurabilityPolicy, QoSProfile

from nav2_sensors import LIMIT_NS

SCAN = "/c1_map/scan"
MAPS = ("global", "local")


def insert_layer(data):
    """Change just one costmap. Keep the existing footprint, static map and inflation."""
    names = [k+"_costmap" for k in MAPS if k+"_costmap" in data]
    if not names:
        return
    name, = names
    params = data[name][name]["ros__parameters"]
    if (params["plugins"] != ["static_layer", "inflation_layer"] or
            not params["track_unknown_space"] or "c1_obstacles" in params):
        raise ValueError("unexpected costmap template")
    params["plugins"].insert(1, "c1_obstacles")
    params["c1_obstacles"] = {
        "plugin": "nav2_costmap_2d::ObstacleLayer",
        "enabled": True,
        "combination_method": 2,  # MaxWithoutUnknownOverwrite
        "footprint_clearing_enabled": False,
        "observation_sources": "c1",
        "c1": {
            "topic": SCAN,
            "data_type": "LaserScan",
            # Jazzy defaults the source height ceiling to zero. C1 is at z=0.12215 m.
            "min_obstacle_height": 0.0, "max_obstacle_height": 2.0,
            "marking": True, "clearing": True, "inf_is_valid": False,
            "observation_persistence": 0.0,
            "expected_update_rate": LIMIT_NS["scan"]/1e9,
            "obstacle_min_range": 0.0, "obstacle_max_range": 8.0,
            "raytrace_min_range": 0.0, "raytrace_max_range": 8.0,
        },
    }


def layer_config(path, out):
    data = yaml.safe_load(path.read_text())
    insert_layer(data)
    target = out/path.name
    target.write_text(yaml.safe_dump(data, sort_keys=False))
    return target


def grid(msg, room):
    meta = msg.metadata
    p, q = meta.origin.position, meta.origin.orientation
    if (msg.header.frame_id != "map" or (meta.size_y, meta.size_x) != room.grid.shape
            or not np.allclose([p.x, p.y, meta.resolution], [*room.origin, room.step], rtol=0, atol=1e-6)
            or not np.allclose([q.x, q.y, q.z, abs(q.w)], [0, 0, 0, 1], atol=1e-6)):
        raise ValueError("costmap does not match ROOM-02")
    return np.asarray(msg.data, dtype=np.uint8).reshape(room.grid.shape).copy()


class Costmaps:
    """Keep the last two full, unscaled Nav2 grids from each costmap."""
    def __init__(self, node, room, mode):
        self.mode = mode
        self.room = room
        self.node = node
        self.frames = {k: [] for k in MAPS}
        self.services = {k: node.create_client(GetCostmap, f"/{k}_costmap/get_costmap")
                         for k in MAPS}
        qos = QoSProfile(depth=2, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        for key in MAPS:
            node.create_subscription(Costmap, f"/{key}_costmap/costmap_raw",
                                     lambda msg, k=key: self.receive(k, msg), qos)

    def receive(self, key, msg):
        ts = msg.header.stamp
        t = ts.sec*10**9+ts.nanosec
        history = self.frames[key]
        if t > 0 and (not history or t > history[-1][0]):
            history.append((t, grid(msg, self.room)))
            del history[:-2]

    def ready(self, now):
        return all(len(v) == 2 and -10_000_000 <= now-v[-1][0] <= 1_000_000_000
                   for v in self.frames.values())

    def capture(self, out, now, summary):
        if not self.ready(now):
            raise ValueError("missing or stale Nav2 costmaps")
        if self.mode == "c1":
            readers = {s.node_namespace for s in self.node.get_subscriptions_info_by_topic(SCAN)}
            if not {"/global_costmap", "/local_costmap"} <= readers:
                raise ValueError("missing Nav2 C1 subscription")
        arrays = {}
        stamps = {}
        for key, pair in self.frames.items():
            if self.node.count_publishers(f"/{key}_costmap/costmap_raw") != 1:
                raise ValueError("unexpected costmap publisher")
            stamps[key] = [t for t, _ in pair]
            arrays[key] = np.stack([a for _, a in pair])
        self.out = Path(out)
        np.savez_compressed(self.out/"costmaps.npz", **arrays)
        summary["costmaps"] = dict(mode=self.mode, snapshot_ns=now, stamps=stamps)

    def sample(self, phase, summary, spin):
        """Fetch both current grids, independent of the slower 2 Hz publications."""
        if not all(s.service_is_ready() for s in self.services.values()):
            raise ValueError("missing Nav2 costmap service")
        calls = {k: s.call_async(GetCostmap.Request()) for k, s in self.services.items()}
        spin(self.node, 1., lambda: all(f.done() for f in calls.values()))
        if not all(f.done() for f in calls.values()):
            raise ValueError("costmap request timeout")
        maps = {k: f.result().map for k, f in calls.items()}
        np.savez_compressed(self.out/(phase+".npz"), **{k: grid(m, self.room) for k, m in maps.items()})
        summary["costmaps"][phase] = {k: m.header.stamp.sec*10**9+m.header.stamp.nanosec
                                      for k, m in maps.items()}
