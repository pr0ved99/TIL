"""PC-only configuration checks for the optional TMR Fast DDS profile."""
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import local_dds as dds


class LocalDDSTest(unittest.TestCase):
    def setUp(self):
        self.local = {"ROS_DOMAIN_ID": "102", "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST"}
        self.udp = dds.udp_environment(self.local)

    def test_both_modes_require_a_dedicated_domain(self):
        for env in self.local, self.udp:
            dds.check_local(env)
            for domain in ("", "0", "-1", "abc", "233"):
                with self.subTest(domain=domain), self.assertRaises(ValueError):
                    dds.check_local(dict(env, ROS_DOMAIN_ID=domain))

    def test_discovery_modes_do_not_grant_access_on_their_own(self):
        for mode in ("SUBNET", "SYSTEM_DEFAULT", "OFF", ""):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                dds.check_local(dict(self.local, ROS_AUTOMATIC_DISCOVERY_RANGE=mode))

    def test_profile_and_overrides(self):
        for name in (*dds.UDP, *dds.OVERRIDES):
            with self.subTest(name=name), self.assertRaises(ValueError):
                dds.check_local(dict(self.udp, **{name: "other"}))
        with patch.object(dds, "PROFILE_SHA256", "modified"):
            with self.assertRaises(ValueError):
                dds.check_local(self.udp)

    def test_wrapper_changes_child_only(self):
        parent = dict(self.local, ROS_STATIC_PEERS="example.invalid", SKIP_DEFAULT_XML="1")
        self.assertEqual(self.udp, dds.udp_environment(parent))
        self.assertEqual(parent["SKIP_DEFAULT_XML"], "1")
        self.assertEqual(parent["ROS_AUTOMATIC_DISCOVERY_RANGE"], "LOCALHOST")

    def test_all_discovery_and_user_traffic_is_loopback_only(self):
        root = ElementTree.parse(dds.PROFILE)
        for tag in root.iter():
            tag.tag = tag.tag.split("}")[-1]
        rtps = root.find("./participant[@is_default_profile='true']/rtps")
        self.assertEqual(rtps.findtext("useBuiltinTransports"), "false")
        self.assertEqual([e.text for e in root.findall(".//type")], ["UDPv4"])
        self.assertEqual(rtps.findtext("userTransports/transport_id"),
                         root.findtext(".//transport_descriptor/transport_id"))
        paths = [".//interfaceWhiteList", ".//initialPeersList",
                 ".//metatrafficUnicastLocatorList", ".//defaultUnicastLocatorList"]
        for path in paths:
            self.assertEqual([a.text for a in root.findall(path + "//address")], ["127.0.0.1"])
