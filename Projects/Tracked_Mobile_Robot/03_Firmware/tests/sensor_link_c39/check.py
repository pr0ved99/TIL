"""Apply only the reviewed Markdown in a disposable tree, or check the saved edits."""
from pathlib import Path
from hashlib import sha256
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
BASE = {
    'stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h': '37298030f2a6082a19a20a29eccee2ffe8ffccc147512b8039893cba90dbca69',
    'stm32_uart_mvp/Core/Src/uart_mvp_protocol.c': '51b4db57500be130b3a0ef7f5bdd137ee225f25abf0dc0a293b8b416d1d1a3fc',
    'stm32_uart_mvp/Core/Src/main.c': '17e949dded00394474c2559fa88052ea9574db4267aa83369fbf8ca55359e8d3',
    'esp32_wifi_link/main/wifi_link_main.c': '8d5f50ea45cdefeec581d776adac66f2e2b830aed087c822f97b6f2c1e21f0dc',
    'esp32_wifi_link/main/ui/k1_panel.inc': '8e25cf893975c845f86135c09905b1add459d9b1fcb75dc9416dc9401e995ce3',
}


def materialize(root):
    project = root / "Tracked_Mobile_Robot"
    dest = project / FW.name
    for sub in ("stm32_uart_mvp/Core", "esp32_wifi_link/main", "shared", "tests"):
        shutil.copytree(FW / sub, dest / sub, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for sub in ("assets", "04_PC_Serial_Control", "03_Firmware/stm32_uart_mvp/Drivers",
                "03_Firmware/stm32_uart_mvp/stm32_uart_mvp.ioc"):
        (project / sub).symlink_to(FW.parent / sub)
    guide = (HERE / "README.md").read_text()
    sections = re.split(r"^## \d+\. ", guide, flags=re.M)[1:]
    assert len(sections) == guide.count("```c\n") == 23
    before = {p: (dest / p).read_text() for p in BASE}
    edited = {p for p, text in before.items() if sha256(text.encode()).hexdigest() != BASE[p]}
    assert not edited or edited == set(BASE), f"partial changes in {sorted(edited)}"
    last = {}
    for section in sections:
        intro, body = section.split("```c\n")
        code = body.split("```", 1)[0]
        assert re.findall(r"^\*\*(.+?)\*\*", intro, re.M) == ["역할", "연결", "변경", "교체 범위"]
        file, start, end = re.search(r"\]\(\.\./\.\./([^#]+)#L(\d+)-L(\d+)\)", intro).groups()
        a, b = int(start), int(end)
        assert file in BASE and 1 <= a <= b < last.get(file, 100000)
        last[file] = a
        if edited:
            assert code.strip() in before[file], intro.splitlines()[0]
        else:
            path = dest / file
            lines = path.read_text().splitlines(True)
            assert all(lines[i].strip() in intro for i in (a - 1, b - 1))
            lines[a - 1:b] = [code]
            path.write_text("".join(lines))
    assert set(last) == set(BASE)
    print("C-39 saved edits" if edited else "C-39 temporary copy from Markdown", flush=True)
    return dest


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Do not use -O")
    with tempfile.TemporaryDirectory(prefix="tmr-c39-") as tmp:
        tree = materialize(Path(tmp))
        suites = ["k1_voltage_c24", "k1_voltage_c25", "current_adc_c29",
                  "temperature_adc_c32", "sensor_drive_c38", "sensor_link_c39/cases.py"]
        sys.exit(subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                  "--tb=short", *suites, *sys.argv[1:]], cwd=tree / "tests",
                                 env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}))
