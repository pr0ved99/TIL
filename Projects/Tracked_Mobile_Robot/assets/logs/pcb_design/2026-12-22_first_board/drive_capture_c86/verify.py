"""C-86. Replay existing observations and model retention, without any hardware I/O."""
import argparse
from collections import Counter
import csv
from io import StringIO
from itertools import pairwise
import json
from pathlib import Path
from statistics import mean
import sys

if not __debug__:
    raise SystemExit("Run without -O")
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
from drive_windows_c85 import verify as drive
from adc_budget_c75 import verify as budget
import adc_raw

PERIOD, STEP, DUTY = 4421, 42000, 90  # TIM4 ticks, TIM2 ticks, command in permille
HIGH = PERIOD * DUTY // 1000
N = 200
BLOCK = 100  # ms
SLOTS = 3
PACKETS = 40
SEND_MS = SLOTS * PACKETS * BLOCK


def settings():
    budget.settings()
    stm = budget.STM
    src = stm / "Core/Src"
    timer = (src / "tim.c").read_text()
    assert all(f"htim{i}.Init.CounterMode = TIM_COUNTERMODE_UP;" in timer for i in (2, 4))
    assert "htim4.Init.Prescaler = 0;" in timer and f"htim4.Init.Period = {PERIOD-1};" in timer
    assert "TIM_OCMODE_PWM1" in timer and "TIM_OCPOLARITY_HIGH" in timer
    assert budget.CPU == STEP * budget.FREQ and budget.SCANS == N
    assert BLOCK * budget.FREQ == N * 1000 and HIGH == 397
    assert "LENGTH = 128K" in (stm / "STM32F446RETX_FLASH.ld").read_text()
    main = (src / "main.c").read_text()
    assert "period * left / 1000U" in main and "period * right / 1000U" in main
    assert "#if TMR_ADC_QUALITY_ENABLED && (TMR_AIR48_ENABLED ||" in main
    assert "#if TMR_ADC_RAW_ENABLED && !TMR_ADC_QUALITY_ENABLED" in main
    runtime = (src / "k1_runtime.inc").read_text()
    assert "ADCR_TARGET = 201U" in runtime and "ADCR_TARGET + s_adcr.part" in runtime
    assert adc_raw.TARGET == 201 and adc_raw.PACKETS == PACKETS
    sensor = BASE / "adc_raw_c78"
    with (sensor / "sensor/raw.bin").open("rb") as f:
        lines = list(f)
    snapshot = adc_raw.read(lines)
    assert snapshot.binary() == (sensor / "result/scans.le16").read_bytes()
    lengths = [len(line) for line in lines if line.startswith(adc_raw.TAG)]
    assert lengths == [184] + [148] * 39
    size = len(snapshot.binary())
    assert size == N * len(budget.ORDER) * 2 == 2800
    # A storage and pacing comparison only. ADCR1 itself cannot send delayed frames.
    return [dict(slots=n, payload_B=n*size, like_ADCR1_B=n*sum(lengths),
                 nominal_send_ms=n*len(lengths)*BLOCK)
            for n in (1, 2, SLOTS, 4, 50)]


def schedules():
    # In two scans the timer advances one tick modulo PERIOD. Pick 100 pairs
    # evenly across the first half; the second scan fills the opposite half.
    assert 2*STEP % PERIOD == 1
    pairs = [2 * (i * PERIOD // N) + j for i in range(N//2) for j in (0, 1)]
    assert len(set(pairs)) == N and pairs == sorted(pairs)
    loads = Counter(i // N for i in pairs)
    assert set(loads) == set(range(22)) and max(loads.values()) == 10
    return {"continuous": list(range(N)), "pairs": pairs}


def phase_model(indices):
    phases = sorted(i * STEP % PERIOD for i in indices)
    gaps = [b-a for a, b in pairwise(phases + [phases[0]+PERIOD])]
    # Count high samples for every integer initial timer offset, not a probability.
    hist = Counter(sum((offset+p) % PERIOD < HIGH for p in phases)
                   for offset in range(PERIOD))
    assert sum(hist.values()) == PERIOD
    assert sum(n * count for n, count in hist.items()) == N * HIGH
    return dict(span_ms=indices[-1] * 1000 / budget.FREQ, gap_ticks=max(gaps),
                min_hits=min(hist), max_hits=max(hist), blind=hist[0], phases=phases)


def select_pairs(blocks, expected, schedule):
    """Offline candidate, using synthetic seven-channel input only. Never fill a gap."""
    key, first, start = expected
    result = []
    for i, (session, seq, ms, active, samples) in enumerate(blocks):
        if (session != key or seq != first+i or ms != start+BLOCK*i or
                not active or len(samples) != N or i > schedule[-1]//N):
            return None
        while len(result) < N and schedule[len(result)]//N == i:
            scan = samples[schedule[len(result)] % N]
            if len(scan) != 7 or any(not 0 <= v <= 4095 for v in scan):
                return None
            result.append(scan)
    return result if len(result) == N else None


def check_selection(schedule):
    # Each rank has its own test pattern. Independently flatten the full input
    # to detect off-by-one and channel ordering errors at half-buffer boundaries.
    key = (123, 456, 789, "R")
    ids = (key, 100, 10000)
    data = [tuple((i*(j+1)+j) % 4096 for j in range(7)) for i in range(22*N)]
    frames = [(key, 100+b, 10000+b*BLOCK, True, data[b*N:(b+1)*N]) for b in range(22)]
    assert select_pairs(frames, ids, schedule) == [data[i] for i in schedule]
    bad = [frames[:7] + frames[8:], frames[:-1], frames[:8] + frames[7:]]
    for field, value in [(0, (123, 456, 790, "R")), (1, 99), (2, 11101),
                         (3, False), (4, data[:N-1]), (4, [(4096,)*7]*N)]:
        record = list(frames[11])
        record[field] = value
        bad.append(frames[:11] + [tuple(record)] + frames[12:])
    assert all(select_pairs(group, ids, schedule) is None for group in bad)


def stopped(s):
    return all(s[k] == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps"))


def complete(blocks, marker, limit, count):
    """First full window starting at or after marker, never patch over a missing block."""
    first = next(r["seq"] for r in blocks.values() if r["ms"]-BLOCK >= marker)
    group = [blocks[i] for i in range(first, first+count)]
    assert 0 <= group[0]["ms"]-BLOCK-marker < BLOCK and group[-1]["ms"] < limit
    assert all(b["ms"]-a["ms"] == BLOCK for a, b in pairwise(group))
    assert all(r["k1"] == "BOTH_HIGH" and r["boot"] == 2 for r in group)
    return group


def tail(blocks, end, base):
    """Observed USB time only. This is not an authorization to send or drive."""
    start = next((r for r in blocks.values() if r["ms"] > end and r["k1"] == "BOTH_LOW"), None)
    if not start:
        return None, 0, None
    length = 0
    for seq in range(start["seq"], max(blocks)+1):
        r = blocks.get(seq)
        if not r or r["ms"] != start["ms"] + length*BLOCK or r["boot"] != start["boot"]:
            break
        if (r["k1"] != "BOTH_LOW" or r.get("air_base") != base or r.get("usb_err") != 0
                or r.get("issues") != start["issues"] or r.get("esp_boot") != start.get("esp_boot")
                or r.get("reason") != "ESTOP_ACTIVE" or r.get("tel_age_ms", 300) >= 300
                or any(r.get(k) != 0 for k in ("left_pwm_permille", "right_pwm_permille",
                                              "left_cps", "right_cps"))):
            break
        length += 1
    return start["ms"]-end, max(0, length-1)*BLOCK, start.get("esp_boot")


def analyze(trial, folder, side, reason):
    blocks, span, status, base, on, off, end = drive.load(trial, folder, side, reason)
    phases = drive.windows(blocks, on, off)
    ids = drive.link(blocks, status, base, side, on, off, phases)
    reports = [s for s in status if s["boot_id"] == ids["esp_boot"] and
               s["pair41"]["stm"] == ids["stm_id"] and on-1000 < s["stm_t_ms"] < on+drive.RIGHT]
    # HTTP provides conservative marker proxies. A future STM implementation
    # would use its own state transitions with DMA sequence numbers.
    arm = next(s["stm_t_ms"] for s in reports if s["state"] == "ARMED" and
               s["encoder_arm_valid"] and s["encoder_arm_seq"] == base+1 and stopped(s))
    pre, = complete(blocks, arm, on, 1)
    at_rest = next(s["stm_t_ms"] for s in reports if s["stm_t_ms"] > end and
                   s["state"] == "DISARMED" and stopped(s))
    post, = complete(blocks, at_rest, on+drive.RIGHT, 1)
    support = complete(blocks, on+1000, off, 22)
    middle, = complete(blocks, on+2000, off, 1)
    assert middle in support and all(r in span for r in (pre, *support, post))
    for group in ([pre], support, [post]):
        lo, hi = group[0]["ms"]-BLOCK, group[-1]["ms"]
        left = max(s["stm_t_ms"] for s in reports if s["stm_t_ms"] <= lo)
        right = min(s["stm_t_ms"] for s in reports if s["stm_t_ms"] >= hi)
        nearby = [s for s in reports if left <= s["stm_t_ms"] <= right]
        assert all(0 < b["stm_t_ms"]-a["stm_t_ms"] <= 200 for a, b in pairwise(nearby))
        if group is support:
            moving = "left" if side == "L" else "right"
            assert all(s[moving+"_pwm"] == DUTY and s[moving+"_cps"] > 0 for s in nearby)
        else:
            assert all(stopped(s) for s in nearby)
    # Only complete 100 ms means exist. Sparse-sample amplitudes cannot be reconstructed.
    pin = "J3" if side == "L" else "J4"
    mu = mean(drive.value(r, pin) for r in phases[1])
    offset = blocks[adc_raw.TARGET]["ms"] - on
    assert offset < 0
    delay, available, last_esp = tail(blocks, end, base)
    _, (peak100, peak1000) = budget.peaks(BASE / folder / "usb")
    assert peak100+184 < budget.BPS//10 and peak1000+184+9*148 < budget.BPS
    return dict(trial=trial, side=side, stop=reason, stm_id=ids["stm_id"], base=base, on_ms=on,
                seq201_rel_ms=offset, pre_seq=pre["seq"], pre_end_rel_ms=pre["ms"]-on,
                first_seq=support[0]["seq"], last_seq=support[-1]["seq"],
                start_rel_ms=support[0]["ms"]-BLOCK-on, end_rel_ms=support[-1]["ms"]-on,
                single_seq=middle["seq"], single_minus_4s_mV=round(drive.value(middle, pin)-mu, 6),
                post_seq=post["seq"], post_end_rel_ms=post["ms"]-on,
                first_low_after_result_ms=delay, low_span_ms=available,
                same_esp_at_low=None if last_esp is None else ids["esp_boot"]==last_esp,
                peak_100ms_B=peak100, peak_1s_B=peak1000)


def table(rows):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sizes = settings()
    methods = schedules()
    check_selection(methods["pairs"])
    model = {name: phase_model(ids) for name, ids in methods.items()}
    assert [(x["min_hits"], x["max_hits"], x["blind"], x["gap_ticks"]) for x in model.values()] == [
        (0, 100, 3429, 2112), (17, 18, 0, 23)]
    trials = [analyze(*trial) for trial in drive.TRIALS]
    assert [t["trial"] for t in trials if t["stop"] == "done"
            and t["same_esp_at_low"] and t["low_span_ms"] >= SEND_MS] == ["C-68"]
    outputs = {"replay.csv": table(trials), "budget.csv": table(sizes),
               "indices.csv": table([dict(sample=i, scan=s, block=s//N, within_block=s%N,
                                          tick_at_zero=s*STEP % PERIOD)
                                     for i, s in enumerate(methods["pairs"])])}
    template = HERE / "template.html"
    assert template.read_text().count("@@MODEL@@") == 1
    data = dict(period=PERIOD, high=HIGH, methods=model)
    outputs["review.html"] = template.read_text().replace("@@MODEL@@", json.dumps(data))
    for name, content in outputs.items():
        if args.write:
            (HERE / name).write_text(content)
        assert (HERE / name).read_bytes() == content.encode(), name
    print(f"C-86 OK · {len(trials)} replays · {PERIOD} offsets × 2 · {len(outputs)} outputs")


if __name__ == "__main__":
    main()
