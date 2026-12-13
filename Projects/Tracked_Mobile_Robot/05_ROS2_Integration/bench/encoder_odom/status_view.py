"""Open one new, isolated TMR control window. Copy received status only. No keystrokes."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from wifi_motion import address


def observe(url, path, headless=False):
    endpoint = urlsplit(url)
    if headless and endpoint.hostname != "127.0.0.1":
        raise ValueError("Headless playback is loopback only")
    origin = "http://" + endpoint.netloc + "/"
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", buffering=1) as out:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel="chrome", chromium_sandbox=True, headless=headless
            )
            context = browser.new_context(no_viewport=True, service_workers="block")
            page = context.new_page()
            # This observer never attaches to another browser or opens an extra sensor socket.
            ended = False

            def frame(data):
                if ended or not isinstance(data, str) or len(data) > 4096:
                    return
                stamp = time.monotonic_ns()
                wall = datetime.now(timezone.utc).isoformat()
                msg = json.loads(data)
                if isinstance(msg, dict) and msg.get("source") == "STM_UART" and "kind" not in msg:
                    out.write(
                        json.dumps(
                            dict(monotonic_ns=stamp, pc_time=wall, status=msg), separators=(",", ":")
                        )
                        + "\n"
                    )

            def done(*_):
                nonlocal ended
                if not ended:
                    ended = True
                    out.write('{"closed":true}\n')

            def watch(ws):
                if ws.url == url and not ended:
                    ws.on("framereceived", frame)
                    ws.on("close", done)

            page.on("websocket", watch)
            page.on("close", done)
            page.goto(origin, wait_until="domcontentloaded", timeout=10000)
            if page.url != origin:
                raise RuntimeError("Unexpected control page")
            try:
                while not page.is_closed() and not (headless and path.with_suffix(".done").exists()):
                    page.wait_for_timeout(100)
            finally:
                done()
                browser.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("host", type=Path)
    p.add_argument("log", type=Path)
    p.add_argument(
        "--headless", action="store_true", help="Only allowed with a mock server on loopback"
    )
    args = p.parse_args()
    try:
        observe(address(args.host), args.log, args.headless)
    except KeyboardInterrupt:
        pass
