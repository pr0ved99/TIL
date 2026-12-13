"""Run a Jazzy bench process tree with Fast DDS UDP restricted to 127.0.0.1."""
from hashlib import sha256
import os
from pathlib import Path
import sys


PROFILE = Path(__file__).resolve().with_name("loopback_udp.xml")
# A different default profile could enable LAN discovery under SYSTEM_DEFAULT.
PROFILE_SHA256 = "353e04183badf1d7e6c1487a861dee9ad69bb0d5695399a351a69fac901a3a89"
UDP = {
    "RMW_IMPLEMENTATION": "rmw_fastrtps_cpp",
    "ROS_AUTOMATIC_DISCOVERY_RANGE": "SYSTEM_DEFAULT",
    "FASTRTPS_DEFAULT_PROFILES_FILE": str(PROFILE),
    "FASTDDS_DEFAULT_PROFILES_FILE": str(PROFILE),
}
OVERRIDES = ("ROS_STATIC_PEERS", "ROS_DISCOVERY_SERVER", "ROS_LOCALHOST_ONLY",
             "SKIP_DEFAULT_XML", "FASTDDS_ENVIRONMENT_FILE", "FASTDDS_BUILTIN_TRANSPORTS",
             "FASTDDS_STATISTICS", "ROS_SUPER_CLIENT")


def check_local(env):
    domain = env.get("ROS_DOMAIN_ID", "")
    if not domain.isascii() or not domain.isdecimal() or not 1 <= int(domain) <= 232:
        raise ValueError("Select a dedicated nonzero ROS_DOMAIN_ID")
    if env.get("ROS_AUTOMATIC_DISCOVERY_RANGE") == "LOCALHOST":
        return
    # Jazzy adds SHM explicitly in LOCALHOST mode. Only allow SYSTEM_DEFAULT
    # with the pinned loopback profile and no alternate discovery configuration.
    if (any(env.get(k) != v for k, v in UDP.items())
            or any(env.get(k) for k in OVERRIDES)
            or sha256(PROFILE.read_bytes()).hexdigest() != PROFILE_SHA256):
        raise ValueError("Use LOCALHOST or the verified loopback_udp.xml via local_dds.py")


def udp_environment(env):
    child = {k: v for k, v in env.items() if k not in OVERRIDES}
    child.update(UDP)
    check_local(child)
    return child


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        check_local(os.environ)
    elif len(sys.argv) < 2:
        sys.exit("Usage: local_dds.py COMMAND [ARGS...]")
    else:
        os.execvpe(sys.argv[1], sys.argv[1:], udp_environment(os.environ))
