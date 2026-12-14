"""PC-only, local HTML and native mock. Accept no real hardware URL or device."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import playwright
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path("03_Firmware/tests").resolve()))
sys.path.insert(0, str(Path("05_ROS2_Integration/bench/encoder_odom").resolve()))
from test_wasd_sensor_link import ESP, build
from release_trace import Trace
from check_release import verify

here = Path(__file__).resolve().parent
driver = Path(playwright.__file__).parent / "driver"


def fixture(temp):
    page = (ESP / "wifi_link_main.c").read_text().split("static const char PAGE[] =", 1)[1].split(";\n\nstatic ", 1)[0]
    html = "".join(json.loads(s) for s in re.findall(r'"(?:\\.|[^"\\])*"', page)).encode()
    (temp / "page.html").write_bytes(html)
    build(temp, 0)
    return hashlib.sha256(html).hexdigest()


@contextmanager
def server(temp):
    with subprocess.Popen([driver/"node", here/"loopback.cjs", driver/"package/lib/utilsBundle.js"],
                          cwd=temp, stdout=subprocess.PIPE, text=True) as proc:
        try:
            base = proc.stdout.readline().strip()
            if not re.fullmatch(r"http://127\.0\.0\.1:\d{4,5}", base):
                raise RuntimeError("Loopback fixture failed")
            yield base
        finally:
            proc.terminate()


def run(browser, temp, code):
    with server(temp) as base, (temp/"trace").open("w") as out:
        context = browser.new_context(service_workers="block")
        page = context.new_page()
        page.set_default_timeout(2900)
        trace = Trace(out)
        trace.listen(page, base + "/")
        def watch(ws):
            assert ws.url == base.replace("http:", "ws:") + "/ws"
            trace.write("open")
            ws.on("framesent", trace.sent)
            ws.on("framereceived", lambda v: trace.receive(json.loads(v)))
            ws.on("close", trace.finish)
        page.on("websocket", watch)
        response = page.goto(base + "/")
        assert page.url == base + "/" and response.body() == (temp/"page.html").read_bytes()
        page.locator("#arm").click()
        page.wait_for_function("motionReady()")
        page.wait_for_timeout(340)
        page.keyboard.press(code)
        page.wait_for_function("latestTel.state === 'DISARMED' && latestTel.reason === 'DISARM'")
        page.wait_for_timeout(480)
        trace.finish()
        context.close()
    return [json.loads(line) for line in (temp/"trace").read_text().splitlines()]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        temp = Path(tmp)
        sha = fixture(temp)
        browser = pw.chromium.launch(channel="chrome", chromium_sandbox=True, headless=True)
        try:
            for key in ("Space", "Escape"):
                evidence = run(browser, temp, key)
                verify(evidence, key)
                print(json.dumps(dict(key=key, sha256=sha, browser=browser.version, records=evidence)))
        finally:
            browser.close()
