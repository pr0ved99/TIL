"""Recreate the exact inputs, checking bag isolation and the held-out interval without any ROS network."""
from pathlib import Path
import hashlib
import json
import tempfile

import numpy as np
import rosbag2_py
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage

from inputs import HERE, MAP, HOLDOUT_SEC, clip, interval, stamp, load_map
from seed import estimate
from score import evaluate


def audit_inputs(case):
    src,_,_=interval(case)
    assert src.resolve()!=MAP.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        cut=Path(tmp)/"test"
        times,points,_,_=clip(case,cut)
        expected=times[times<times[-1]-HOLDOUT_SEC]
        assert len(times)-len(expected)==16
        assert expected[0]+1.0<expected[-1]
        bag=rosbag2_py.SequentialReader()
        bag.open(rosbag2_py.StorageOptions(uri=str(cut),storage_id='mcap'),
                 rosbag2_py.ConverterOptions("",""))
        assert {m.name for m in bag.get_all_topics_and_types()}=={"/c1_live/scan","/tf","/tf_static"}
        seen,static,tf=[],set(),[]
        while bag.has_next():
            topic,packet,_=bag.read_next()
            if topic=="/c1_live/scan":
                m=deserialize_message(packet,LaserScan)
                assert m.header.frame_id=="c1_live_laser"
                seen.append(stamp(m))
            else:
                for t in deserialize_message(packet,TFMessage).transforms:
                    pair=t.header.frame_id,t.child_frame_id
                    if topic=="/tf":
                        assert pair==("odom","base_footprint")
                        tf.append(stamp(t))
                    else:
                        static.add(pair)
        assert static=={("base_footprint","base_link"),("base_link","laser_frame"),
                        ("laser_frame","c1_live_laser")}
        assert np.array_equal(expected,seen)
        assert tf[0]<seen[0]<seen[-1]<tf[-1]
        assert np.all(np.diff(tf)>0)
        del bag
    raw=next((src/"bag").glob("*.mcap"))
    assert hashlib.sha256(raw.read_bytes()).digest()!=hashlib.sha256(next((MAP/"bag").glob("*.mcap")).read_bytes()).digest()
    print(case, len(seen), "scans,",len(tf),"odom TF, final 16 scans withheld")


if __name__=="__main__":
    seeds=json.loads((HERE/"seeds.json").read_text())
    results=json.loads((HERE/"metrics.json").read_text())
    assert len(results)==8
    for case in ("forward","turn","hand","placed"):
        audit_inputs(case)
        assert estimate(case)==seeds[case]
    assert evaluate(HERE)==results
    for name,report in results.items():
        run=HERE/name
        playback=json.loads((run/"playback.json").read_text())
        assert playback["rate"]==1.0
        assert playback["map_sha256"]==load_map()[3]
        assert playback["tf_count"]==report["scans"]
        assert playback["pose_count"]==report["estimates"]
        seed=np.array(seeds[playback["case"]]["candidates"][0]["pose"])
        if name.endswith("_origin"):
            seed*=0
        if name.endswith("_offset"):
            seed+=[.18,.1,12]
        assert np.allclose(seed,playback["initial_pose"],rtol=0,atol=1e-8)
        assert np.allclose(seed,report["initial_pose"],rtol=0,atol=.0002)
        log=(run/'nav2.log').read_text()
        assert 'Managed nodes are active' in log and '[ERROR]' not in log and '[WARN]' not in log
    print("OK. Four clips, eight localization runs. No motion command topic in the inputs.")
