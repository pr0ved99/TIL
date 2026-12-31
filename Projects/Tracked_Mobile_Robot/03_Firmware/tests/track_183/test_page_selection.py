"""The ESP32 duty selector must emit exactly one complete page per profile."""
from pathlib import Path
import subprocess

import pytest

ESP = Path(__file__).resolve().parents[2] / "esp32_wifi_link/main"


@pytest.mark.parametrize("profile,expected", [
    ("TRACK183", "track_control_page.inc"),
    ("AIR48", "air48.inc"),
    ("GROUND179", "air48.inc"),
    ("GROUND180", "air48.inc"),
    ("GROUND181", "air48.inc"),
    ("AIR182", "air48.inc"),
    (None, "duty176.inc"),
])
def test_page_selection(profile, expected):
    flags = [f"-DTMR_{profile}_ENABLED=1"] if profile else []

    def expand(page):
        source = f'#include "bench/bench_plan.h"\n#include "ui/{page}"\n'
        return subprocess.check_output(
            ["cc", "-E", "-P", "-x", "c", *flags, "-"],
            input=source.encode(), cwd=ESP, timeout=10)

    selected = expand("duty_page.inc")
    assert selected.count(b"static const char PAGE[] =") == 1
    assert selected == expand(expected)
