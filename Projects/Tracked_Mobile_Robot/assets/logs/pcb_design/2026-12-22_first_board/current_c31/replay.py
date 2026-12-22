"""Offline comparison of C-31 USB and K1 captures. Does not open devices."""
from collections import Counter
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from statistics import mean, stdev
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str((HERE / "../../../../../04_PC_Serial_Control/tools").resolve()))
from export_current_adc import export, read_current
from export_adc_blocks import CURRENT_SENSITIVITY_V_PER_A

# Inclusive seq windows chosen from the saved trace. Keep switching edges out of averages.
# Each group uses the first interval as its own no-load reference.
GROUPS = [
    ("initial", [(46, 145), (156, 164), (350, 354)]),
    ("low", [(598, 697), (826, 925), (1054, 1153), (1186, 1195)]),
    ("forward", [(1483, 1582), (1593, 1692), (1799, 1898), (1911, 1920),
                 (1932, 1951), (1963, 1970), (1982, 2081), (2157, 2256), (2269, 2368)]),
    ("reverse", [(5226, 5325), (5336, 5435), (5520, 5619), (5703, 5802), (5814, 5913)]),
]

# Separate boot. Leave 0.5 s at the switching edges and retain both the
# originally requested reading time and the end of the observed load.
FORWARD_CHECK = [
    ("forward_check", [(116, 215), (246, 345), (291, 300), (778, 877),
                       (1331, 1430), (1421, 1430), (1441, 1540)]),
]

# Counts for the two archived captures (ADC, encoder, diagnostics, gyro, valid K1).
COUNTS = {"run01": (6376, 6369, 6369, 6365, 6403),
          "run02": (1880, 1880, 1880, 1876, 1894)}
CLAMP_A = {("reverse", 5520): 0.820, ("forward_check", 1331): 0.808}


def windows(rows, times, groups):
    by_seq = {r["seq"]: r for r in rows}
    for group, intervals in groups:
        for first, last in intervals:
            block = [by_seq[i] for i in range(first, last + 1)]
            values = [[float(r[key]) for r in block] for key in ("pc0_pin_v", "pc1_pin_v")]
            volts = list(map(mean, values))
            if first == intervals[0][0]:
                refs = volts
            delta = [v - ref for v, ref in zip(volts, refs)]
            amps = [v / CURRENT_SENSITIVITY_V_PER_A for v in delta]
            out = dict(group=group, first=first, last=last, blocks=len(block),
                       start_rx=times[block[0]["source_line"]], end_rx=times[block[-1]["source_line"]])
            for i, tag in enumerate(("j3", "j4")):
                out[tag + "_mean_v"] = f"{volts[i]:.7f}"
                out[tag + "_sd_mv"] = f"{1000 * stdev(values[i]):.4f}"
                out[tag + "_delta_mv"] = f"{1000 * delta[i]:+.4f}"
                out[tag + "_nominal_a"] = f"{amps[i]:+.5f}"
            out["j4_minus_j3_ma"] = f"{1000 * (amps[1] - amps[0]):+.3f}"
            reference = CLAMP_A.get((group, first))
            if reference is not None:
                # The two instrument clocks were not synchronized.
                print(group, f"10 s, abs(estimate) - {reference:.3f} A in mA",
                      [round((abs(a) - reference) * 1000, 3) for a in amps])
            yield out


def audit(complete, path, rows):
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", complete, re.M)
    diag = re.findall(rb"^SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+),gyro_n=(\d+),"
                      rb"imu=([a-zA-Z_0-9]+),usb_err=(\d+)\r$", complete, re.M)
    n_adc, n_enc, n_diag, n_gyro, n_valid = COUNTS[path.name]
    if (len(rows), len(enc), len(diag)) != (n_adc, n_enc, n_diag):
        raise ValueError("Unexpected number of USB records")
    if len(re.findall(rb"^IMU_GYRO,rx_ms=", complete, re.M)) != n_gyro:
        raise ValueError("Check complete gyro rows")
    print("Encoder rows", len(enc), "diagnostics", len(diag), "max poll, encoder, gyro_n, usb_err",
          [max(int(d[k]) for d in diag) for k in (0, 1, 2, 4)])
    if any((int(a), int(b)) != (32768, 2147483648) for _, _, a, b in enc):
        raise ValueError("Encoder changed")
    if any(int(d[-1]) for d in diag):
        raise ValueError("Check diagnostics")
    replies = [json.loads(line) for line in (path / "status.jsonl").read_text().splitlines()]
    valid = [s for s in replies if (s.get("k1") or {}).get("valid")]
    keys = {(r["seq"], r["board_ms"]) for r in rows}
    mismatches = [s["k1"]["seq"] for s in valid if (s["k1"]["seq"], s["k1"]["ms"]) not in keys]
    print("K1 valid", len(valid), "distinct", len({s["k1"]["seq"] for s in valid}),
          "unmatched", mismatches, "states", Counter(s["k1"]["state"] for s in valid))
    print("ESP startup, err, drop", Counter((s["startup_state"], s["err"], s["drop"]) for s in valid))
    if len(valid) != n_valid or mismatches:
        raise ValueError("Check K1 frame count and timestamps")
    for s in valid:
        if (s["reason"] != "ESTOP_ACTIVE" or s["k1"]["state"] not in ("PENDING", "BOTH_LOW")
                or s["stm_stale"] or not s["stm_connected"]
                or any(s[k] for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))):
            raise ValueError("Check idle telemetry")


def replay(folder, groups):
    raw = (folder / "raw.bin").read_bytes()
    with gzip.open(folder / "reads.time.gz", "rt") as stream:
        if sum(int(line.split()[1]) for line in stream) != len(raw):
            raise ValueError("Byte totals differ")
    complete = raw[:raw.rfind(b"\n") + 1]
    rows = read_current(BytesIO(complete))
    times = {int(n): stamp for stamp, n in
             re.findall(r"^(\d\S+) (\d+)$", (folder / "rx.time").read_text(), re.M)}
    print(folder.name, "USB rows", len(rows), "seq", rows[0]["seq"], rows[-1]["seq"],
          "tail bytes", len(raw)-len(complete))
    audit(complete, folder, rows)
    stats = list(windows(rows, times, groups))
    text = StringIO()
    writer = csv.DictWriter(text, fieldnames=stats[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(stats)
    print(text.getvalue().strip())
    with TemporaryDirectory() as tmp:
        temp = Path(tmp)
        (temp / "complete.bin").write_bytes(complete)
        export(temp / "complete.bin", temp / "current.csv", {})
        (temp / "windows.csv").write_text(text.getvalue(), encoding="utf-8")
        for name in ("current.csv", "windows.csv"):
            if (folder / name).read_bytes() != (temp / name).read_bytes():
                raise ValueError(f"{name} differs from replay")
    return rows


def draw(rows, forward):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False,
                         "font.size": 10, "text.color": "#192f45"})
    fig, axes = plt.subplots(3, 1, figsize=(11.2, 7.7))
    fig.subplots_adjust(left=.088, right=.965, top=.83, bottom=.1, hspace=.68)
    fig.text(.051, .928, "C-31   |   직렬로 연결한 두 센서의 전류 추정값", size=17, weight="bold")
    fig.text(.051, .879, "100 ms마다 기록한 핀 전압에서 각 채널의 부하 전 평균을 빼고 44 mV/A로 환산했다.",
             color="#445971")

    def panel(ax, rows, interval, ref, title):
        start, stop = interval
        data = [r for r in rows if start <= r["seq"] <= stop]
        t = [(r["seq"] - 1) / 10 for r in data]
        for pin, label, color, ls in (("pc0_pin_v", "센서 1 · J3", "#00736a", "-"),
                                      ("pc1_pin_v", "센서 2 · J4", "#b04411", "--")):
            zero = mean(float(r[pin]) for r in rows if ref[0] <= r["seq"] <= ref[1])
            amp = [(float(r[pin]) - zero) / CURRENT_SENSITIVITY_V_PER_A for r in data]
            ax.plot(t, amp, ls=ls, lw=1.35, label=label, color=color)
        ax.axhline(0, color="#677c8b", lw=.7, zorder=0)
        ax.axvspan((ref[0] - 1) / 10, ref[1] / 10, lw=0, color="#dcebf5", zorder=0)
        ax.grid(axis="y", color="#9aabbc", alpha=.35, lw=.6)
        ax.set_title(title, loc="left", weight="bold", fontsize=11)
        ax.spines[:].set_visible(False)
        ax.set(xlim=(t[0], t[-1]), ylabel="추정 전류 (A)")
        ax.tick_params(length=0, pad=5, colors="#445971")

    panel(axes[0], rows, (501, 1270), (598, 697),
          "정방향 초기  ·  전류 제한을 조정하기 전")
    panel(axes[1], rows, (1441, 2420), (1483, 1582),
          "정방향 후반  ·  부하 설정을 바꾼 동안 두 번 상승")
    panel(axes[2], rows, (5190, 5913), (5226, 5325),
          "역방향  ·  두 채널 모두 영점 아래로 하강")
    axes[0].legend(ncol=2, frameon=False, loc="lower right", bbox_to_anchor=(1, 1))
    axes[-1].set_xlabel("첫 ADC 블록부터 경과 시간 (초)     /     하늘색은 해당 그래프의 기준 구간")
    fig.savefig(HERE / "current.png", dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(11.2, 6.4))
    fig.subplots_adjust(left=.09, right=.965, top=.79, bottom=.13, hspace=.62)
    fig.text(.051, .92, "C-31   |   정방향 재측정", size=17, weight="bold")
    fig.text(.051, .86, "클램프 표시 0.808 A는 마지막 관측값 한 건이다. 정확한 판독 시각은 기록되지 않았다.",
             color="#445971")
    panel(axes[0], forward, (1, 1880), (116, 215), "전체 기록   ·   하늘색은 부하 전 기준 구간")
    axes[0].legend(ncol=2, frameon=False, loc="lower right", bbox_to_anchor=(1, 1))
    axes[0].axvspan(133, 143, color="#e9c660", alpha=.38, lw=0)
    panel(axes[1], forward, (1331, 1430), (116, 215), "노란 구간 확대   ·   차단 전 10초")
    axes[1].set_ylim(.78, .83)
    axes[1].axhline(CLAMP_A["forward_check", 1331], ls=":", color="#182f4a", lw=1.5)
    axes[1].set_title("점선은 클램프 표시값", loc="right", fontsize=10)
    axes[1].set_xlabel("첫 ADC 블록부터 경과 시간 (초)")
    fig.savefig(HERE / "run02" / "current.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Capture has changed: {name}")
    rows = replay(HERE / "run01", GROUPS)
    forward = replay(HERE / "run02", FORWARD_CHECK)
    if "--plot" in sys.argv:
        draw(rows, forward)
