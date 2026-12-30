"""Host-only DV1 authority checks. Never substitute the guide for missing user code."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from check_target_order import HERE, SHARED

ESP = SHARED.parent / "esp32_wifi_link/main"
HEADER = "drive_owner.h"


def header_path(tmp, guide):
    if not guide:
        if not (ESP / HEADER).is_file():
            raise FileNotFoundError(f"missing saved header {ESP / HEADER}")
        return ESP
    text = (HERE / "owner.md").read_text(encoding="utf-8")
    code, = re.findall(r"^```c\n(#ifndef TMR_ESP_DRIVE_OWNER_H\n.*?)^```$", text, re.M | re.S)
    # Keep the production relative include path and use the saved common headers.
    folder = tmp / "esp32_wifi_link/main"
    folder.mkdir(parents=True)
    (tmp / "shared").symlink_to(SHARED, target_is_directory=True)
    (folder / HEADER).write_text(code, encoding="utf-8")
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true", help="use the proposed owner.md block")
    parser.add_argument("--sanitize", action="store_true", help="also check ASan and UBSan")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        try:
            include = header_path(tmp, args.guide)
        except FileNotFoundError as exc:
            parser.error(str(exc))
        host = HERE / "owner_host.c"
        cc = ["cc", "-std=c11", "-pedantic", "-Wall", "-Wextra", "-Werror",
              "-I", include, "-I", ESP, "-I", SHARED]
        subprocess.run([*cc, "-DTMR_TRACK183_ENABLED=0", "-fsyntax-only", host], check=True)
        variants = [["-O2"], ["-O2", "-fshort-enums"]]
        if args.sanitize:
            variants.append(["-O1", "-fsanitize=address,undefined",
                             "-fno-sanitize-recover=all", "-no-pie"])
        for flags in variants:
            exe = tmp / "owner"
            subprocess.run([*cc, *flags, "-DTMR_TRACK183_ENABLED=1", host,
                            ESP / "wifi_control_owner.c", "-o", exe], check=True)
            subprocess.run([exe], check=True)
            print("C11", *flags, "handoffs, pause, late replies, end reasons and ID limits OK")
        print("Checked:", "guide only" if args.guide else ESP / HEADER)


if __name__ == "__main__":
    main()
