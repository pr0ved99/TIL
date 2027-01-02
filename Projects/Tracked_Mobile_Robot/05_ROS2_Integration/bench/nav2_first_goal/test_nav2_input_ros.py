"""One PC-only ROS 2 action and velocity stream using a private loopback domain."""
import os
from pathlib import Path
import sys
import time
from uuid import uuid4

import pytest


@pytest.mark.parametrize("header", [False, True], ids=["twist", "stamped"])
def test_local_goal(header):
    if os.environ.get("TMR_LOCAL_NAV2_TEST") != "1":
        pytest.skip("run through encoder_odom/local_dds.py on a dedicated ROS domain")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"encoder_odom"))
    from local_dds import check_local, UDP
    check_local(os.environ)
    assert all(os.environ.get(k) == v for k, v in UDP.items())

    import rclpy
    from geometry_msgs.msg import Twist, TwistStamped
    from nav2_msgs.action import NavigateToPose
    from rclpy.action import ActionClient, ActionServer
    from rclpy.executors import SingleThreadedExecutor
    from nav2_input import Nav2Input
    from nav2_sensors import LIMIT_NS, Nav2Sensors
    from test_nav2_input import PLAN
    from test_ros2_drive import ACK, LIVE, READY

    rclpy.init(args=[])
    ns = "/tmr_input_" + uuid4().hex
    node = rclpy.create_node("local_probe", namespace=ns, enable_rosout=False)
    peer = rclpy.create_node("simulated_navigator", namespace=ns, enable_rosout=False)
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    executor.add_node(peer)

    def until(done):
        deadline = time.monotonic() + 3
        while not done():
            assert time.monotonic() < deadline, "local DDS timeout"
            executor.spin_once(timeout_sec=.005)

    def finish(goal):
        goal.succeed()
        return NavigateToPose.Result()

    goals = []
    server = ActionServer(peer, NavigateToPose, "navigate_to_pose", finish,
                          handle_accepted_callback=goals.append)
    client = ActionClient(node, NavigateToPose, "navigate_to_pose")
    try:
        sensors = Nav2Sensors()
        x = Nav2Input(PLAN, sensors=sensors)
        x.subscribe(node, "smoothed", use_header=header)
        msg_type = TwistStamped if header else Twist
        pub = peer.create_publisher(msg_type, "smoothed", 1)
        until(lambda: client.server_is_ready() and pub.get_subscription_count() == 1
              and x._single_writer() is not None)
        sent = client.send_goal_async(NavigateToPose.Goal())
        until(lambda: sent.done() and goals)
        for key in LIMIT_NS:
            sensors.observe(key, time.time_ns())
        assert x.accepted(sent.result(), READY).startswith("BV,DV1_RUN,")
        assert x.pc.goal == bytes(goals[0].goal_id.uuid).hex()
        assert x.poll(ACK) is None
        msg = msg_type()
        if header:
            msg.header.stamp = node.get_clock().now().to_msg()
        (msg.twist if header else msg).linear.x = .04
        pub.publish(msg)
        until(lambda: x.pc.pending or x.reason)
        assert x.reason is None
        assert ",l=462,r=462," in x.poll(LIVE)
        assert x.poll(dict(ACK, q=2)) is None
        goals[0].execute()
        until(x.result.done)
        assert x.poll().startswith("BV,RELEASE,")
        assert x.pc.cause == "succeeded" and not x.pc.returned
        assert x.poll(dict(ACK, q=3)) is None
        assert x.poll(dict(LIVE, phase="LINK_OK", state="STOPPED",
                           reason="RELEASE", still=[500, 600])) is None
        assert x.pc.returned
    finally:
        client.destroy()
        server.destroy()
        executor.shutdown()
        peer.destroy_node()
        node.destroy_node()
        rclpy.try_shutdown()
