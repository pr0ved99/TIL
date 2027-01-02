"""Recheck saved ROOM-02 inputs and costs. No DDS graph or hardware connection."""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
CABLE = HERE.parent / "2027-01-02_room02_cable"


def previous(folder):
    spec = spec_from_file_location(folder, HERE.parent / ("2027-01-02_room02_" + folder) / "check.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


live = previous("live")
cost = previous("obstacles")
require = live.require


def shifted_headers(times, doc):
    # The replay shifted every dynamic stamp by exactly one constant. Identify it
    # from scan intervals, then check it against all four streams and all events.
    events = [doc["accepted_at"], *[row["observed_at"] for row in doc["sets"]],
              doc["released_at"], doc["canceled_at"]]
    offsets = None
    for key, topic in live.TOPICS.items():
        headers = times[topic]
        for when in {e[key + "_ns"] for e in events}:
            if offsets is None:
                offsets = {when - t for t in headers}
            else:
                offsets = {dt for dt in offsets if when - dt in headers}
    require(len(offsets) == 1, "ambiguous replay timing")
    dt, = offsets
    return {k: [t + dt for t in values] for k, values in times.items()}, dt


def verify(folder, bag, replay):
    doc = json.loads((folder / "preview.json").read_text())
    room = live.Room()
    require(doc["map_sha256"] == room.digest and doc["costmaps"]["mode"] == "c1", "map or layer")
    require(doc["path_xy"] and doc["amcl_updates"] > 0, "missing plan or pose")
    live.HERE = bag
    times = live.header_times()
    require(times["/c1_live/scan"] == times["/c1_map/scan"], "C1 headers")
    dt = 0
    if replay:
        times, dt = shifted_headers(times, doc)
        require(dt == int((folder / "source.log").read_text().split()[-1]), "replay offset")
    require(doc["scan_ns"] in times["/c1_map/scan"], "AMCL scan")
    live.HERE = folder
    timing = live.check_events(doc, times)
    center = np.array(doc["pose_xy_yaw_deg"][:2])
    result = dict(source=bag.name, shift_ns=dt, timing=timing,
                  plan_points=len(doc["path_xy"]), goal_distance_m=round(doc["distance_m"], 4),
                  costmaps={}, right_side=cost.right_side(bag.name))
    with (np.load(CABLE / "static/before.npz") as base, np.load(folder / "before.npz") as grids,
          np.load(folder / "costmaps.npz") as history, np.load(folder / "after.npz") as after):
        for key, config in [("global", "planner.yaml"), ("local", "precise_30mm.yaml")]:
            ref = yaml.safe_load((CABLE / "c1" / config).read_text().replace(
                "use_sim_time: true", "use_sim_time: false"))
            require(yaml.safe_load((folder / config).read_text()) == ref, "different " + config)
            published = doc["costmaps"]["stamps"][key]
            require(len(published) == 2 and 0 < published[0] < published[1]
                    and -10_000_000 <= doc["costmaps"]["snapshot_ns"] - published[-1] <= 10**9,
                    "stale costmap")
            require(history[key].shape == (2, *room.grid.shape) and
                    after[key].shape == room.grid.shape, "costmap dimensions")
            result["costmaps"][key] = cost.compare(room, base[key], grids[key], center)
    return result


if __name__ == "__main__":
    print(json.dumps(verify(HERE / "replay", CABLE, True), indent=2))
