"""Exercise recording readiness without a ROS graph or a live ESP32."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from live_esp_frame import wait_for_recorder


def subscription(name):
    return SimpleNamespace(node_name=name)


@patch("live_esp_frame.rclpy.ok", return_value=True)
class RecorderTests(unittest.TestCase):
    def setUp(self):
        self.node = Mock()
        self.pubs = [Mock(topic_name=t) for t in ("/c1_live/scan", "/c1_live/front_range")]
        for pub in self.pubs:
            pub.get_subscription_count.return_value = 1
        self.info = self.node.get_subscriptions_info_by_topic
        self.info.return_value = [subscription("rosbag2_recorder")]

    def expect_timeout(self, **options):
        with patch("live_esp_frame.time.monotonic", side_effect=[0,0,9]), \
                patch("live_esp_frame.rclpy.spin_once"), self.assertRaises(TimeoutError):
            wait_for_recorder(self.node, self.pubs, **options)

    def test_rviz_alone_is_not_recording(self, _):
        self.info.return_value = [subscription("rviz2")]
        self.expect_timeout()

    def test_missing_marker_subscription(self, _):
        self.info.side_effect = [self.info.return_value, []]
        self.expect_timeout()

    def test_graph_entry_without_matched_reader(self, _):
        self.pubs[0].get_subscription_count.return_value = 0
        self.expect_timeout()

    def test_recorder_matched_for_both_topics(self, _):
        wait_for_recorder(self.node, self.pubs)
        self.assertEqual(self.info.call_count, 2)

    def test_viewer_plus_recorder_cannot_replace_mapper(self, _):
        for pub in self.pubs:
            pub.get_subscription_count.return_value = 2
        self.info.return_value = [subscription("rosbag2_recorder"), subscription("rviz2")]
        self.expect_timeout(mapping=True)

    def test_mapping_checks_both_topics(self, _):
        for pub in self.pubs:
            pub.get_subscription_count.return_value = 2
        both = [subscription("rosbag2_recorder"),subscription("tmr_room_input")]
        self.info.side_effect = [both, [subscription("rosbag2_recorder")]]
        self.expect_timeout(mapping=True)
        self.info.side_effect = [both, both]
        wait_for_recorder(self.node, self.pubs, mapping=True)
