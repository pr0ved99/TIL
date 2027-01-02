"""Diagnostic only. Re-run one archived PC replay with the AMCL range floor for marking."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]/"05_ROS2_Integration/bench/nav2_first_goal"))
import room_costmaps
import room_preview

def main():
    original = room_costmaps.insert_layer

    def insert(data):
        original(data)
        for key in ("global_costmap", "local_costmap"):
            if key in data:
                layer = data[key][key]["ros__parameters"]["c1_obstacles"]
                layer["c1"]["obstacle_min_range"] = .25

    out, = sys.argv[1:]
    sys.argv[1:] = [out, "--costmaps", "c1", "--bag",
                    str(room_preview.LOG/"2027-01-02_room02_live/bag")]
    room_costmaps.insert_layer = insert
    try:
        room_preview.main()
    finally:
        room_costmaps.insert_layer = original


if __name__ == "__main__":
    main()
