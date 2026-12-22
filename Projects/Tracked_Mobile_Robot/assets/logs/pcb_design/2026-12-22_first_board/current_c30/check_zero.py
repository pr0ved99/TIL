"""Reproduce 3 × 10 s of simultaneous PC0 and PC1 zero-current observations."""
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from statistics import mean, stdev
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_current_adc import read_current, export


def summarize(rows):
    """Exclude the first 50 blocks, then use a calibration window and two checks."""
    if len(rows) < 350:
        raise ValueError(f"Need 350 continuous blocks, found {len(rows)}")
    for pin in ("pc0_pin_v", "pc1_pin_v"):
        for i, start in enumerate((50, 150, 250), 1):
            window = rows[start:start + 100]
            v = [float(r[pin]) for r in window]
            if i == 1:
                zero = mean(v)
            yield dict(channel=pin, window=i, first_seq=window[0]["seq"],
                       last_seq=window[-1]["seq"], n=len(v), mean_v=f"{mean(v):.7f}",
                       min_v=f"{min(v):.6f}", max_v=f"{max(v):.6f}",
                       sample_sd_mv=f"{stdev(v) * 1000:.4f}",
                       mean_delta_mv=f"{(mean(v) - zero) * 1000:.4f}",
                       worst_delta_mv=f"{max(abs(x-zero) for x in v) * 1000:.4f}")


def check(path):
    source = path / "raw.bin"
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != "51ac5e0bd896a7b357c99193f05eea407402a4bcd4a42e83768f5b222e7c2983":
        raise ValueError("Unexpected USB capture")
    complete = raw[:raw.rfind(b"\n") + 1]
    print("USB bytes", len(raw), "tail bytes outside complete records", len(raw)-len(complete))
    rows = read_current(BytesIO(complete))
    print("blocks", len(rows), "seq", rows[0]["seq"], rows[-1]["seq"])
    print("VDDA", mean(float(r["vdda_v"]) for r in rows))
    summary = list(summarize(rows))
    for row in summary:
        print(*row.values())
    with TemporaryDirectory() as tmp:
        temp = Path(tmp)
        (temp / "complete.bin").write_bytes(complete)
        export(temp / "complete.bin", temp / "current.csv", {})
        with (temp / "windows.csv").open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=summary[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(summary)
        for name in ("current.csv", "windows.csv"):
            target = path / name
            expected = (temp / name).read_bytes()
            if target.exists():
                if target.read_bytes() != expected:
                    raise ValueError(f"Stored {name} differs from capture")
            else:
                with target.open("xb") as out:
                    out.write(expected)
    for pin in ("pc0_pin_v", "pc1_pin_v"):
        volts = [float(r[pin]) for r in rows]
        late = mean(volts[600:])
        print(pin, "seq 601..682 mean V", round(late, 7), "change mV",
              round(1000 * (late - mean(volts[50:150])), 4))
    enc = re.findall(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", complete, re.M)
    diag = re.findall(rb"^SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+),gyro_n=(\d+),"
                      rb"imu=([a-zA-Z_0-9]+),usb_err=(\d+)\r$", complete, re.M)
    print("ENC", len(enc), "nonzero", sum((int(a), int(b)) != (32768, 2147483648) for _, _, a, b in enc))
    if diag:
        print("SENSOR_LINK", len(diag), "max poll, enc, gyro_n, usb_err",
              [max(int(d[k]) for d in diag) for k in (0, 1, 2, 4)], sorted({d[3] for d in diag}))
    if len(enc) != 683 or len(diag) != 683 or any(int(r[-1]) for r in diag):
        raise ValueError("Check diagnostics and encoder rows")
    if any((int(a), int(b)) != (32768, 2147483648) for _, _, a, b in enc):
        raise ValueError("Encoder changed")
    status = (path / "status.jsonl").read_bytes()
    if sha256(status).hexdigest() != "f521b715afa96026609acea7d89f11f351f536b58e0157f8af5a8b249cd13db2":
        raise ValueError("Unexpected Wi-Fi capture")
    snapshots = [json.loads(s) for s in status.splitlines()]
    keys = {(r["seq"], r["board_ms"]) for r in rows}
    k1 = [s for s in snapshots if (s.get("k1") or {}).get("valid")]
    matches = [s for s in k1 if (s["k1"]["seq"], s["k1"]["ms"]) in keys]
    print("K1 valid", len(k1), "seq and ms match", len(matches),
          "state", sorted({s["k1"]["state"] for s in matches}),
          "reason", sorted({s["reason"] for s in matches}))
    if len(k1) != 408 or len(matches) != len(k1) or any(
            s["reason"] != "ESTOP_ACTIVE" or s["k1"]["state"] != "BOTH_LOW"
            or not s["stm_connected"] or s["stm_stale"]
            or any(s[k] != 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))
            for s in matches):
        raise ValueError("Check K1 and idle telemetry")
    print("distinct K1", len({s["k1"]["seq"] for s in matches}),
          "err", {s["err"] for s in matches}, "drop", {s["drop"] for s in matches})
    return rows


def draw(rows):
    """Optional plot. Replaying the CSV and status checks needs only Python."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "axes.unicode_minus": False,
                         "text.color": "#182d43", "font.size": 11})
    fig, axes = plt.subplots(2, 1, figsize=(11.6, 6.2), sharex=True, sharey=True)
    fig.subplots_adjust(left=.085, right=.962, top=.767, bottom=.15, hspace=.36)
    fig.text(.055, .91, "C-30   |   무전류 상태에서 본 좌우 센서의 영점 변화", size=18, weight="bold")
    fig.text(.055, .853, "점은 100 ms 평균, 실선은 1초 이동평균이다. 채널마다 첫 기준 구간의 평균을 0 mV로 놓았다.",
             color="#445971")
    seconds = [(r["seq"] - 1) / 10 for r in rows]
    for ax, pin, name, color in zip(axes, ("pc0_pin_v", "pc1_pin_v"),
                                    ("센서 1   J3 / PC0", "센서 2   J4 / PC1"),
                                    ("#00786e", "#b54518")):
        volts = [float(r[pin]) for r in rows]
        zero = mean(volts[50:150])
        mv = [(v - zero) * 1000 for v in volts]
        ax.set_title(f"{name}     기준 {zero:.6f} V", loc="left", size=11, weight="bold", color=color)
        ax.set_title(f"마지막 82개 평균   {mean(mv[600:]):+.3f} mV", loc="right", size=10)
        ax.axvspan(5, 15, color="#d8e8f6", lw=0)
        ax.axvspan(15, 35, color="#eef4f9", lw=0)
        ax.axvspan(60, 68.2, color="#fff0dc", lw=0)
        ax.axhline(0, color="#6c7e90", lw=.8)
        ax.scatter(seconds, mv, s=6, color=color, alpha=.36, edgecolors="none")
        ax.plot(seconds[9:], [mean(mv[i-9:i+1]) for i in range(9, len(mv))], lw=1.7, color=color)
        ax.spines[:].set_visible(False)
        ax.set(yticks=[-.5, 0, .5, 1], ylim=(-.82, 1.48), ylabel="편차 (mV)", xlim=(0, 68.2))
        ax.grid(axis="y", color="#9aabbc", alpha=.35, lw=.6)
        ax.tick_params(length=0, pad=5, colors="#445971")
    for x, text in ((10, "기준"), (25, "비교 1 · 2"), (64, "추가 관측")):
        axes[0].text(x, 1.11, text, size=10, ha="center")
    axes[-1].set_xticks([0, 5, 15, 25, 35, 45, 55, 60, 68])
    axes[-1].set_xlabel("첫 ADC 블록부터 경과 시간 (초)", labelpad=6)
    fig.savefig(HERE / "zero.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    records = check(HERE)
    if "--plot" in sys.argv:
        draw(records)
