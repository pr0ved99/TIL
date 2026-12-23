"""Characterize the C-32/C-25 baseline before adding a sensor-aware drive profile."""
from io import BytesIO
from math import exp
import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "k1_voltage_c25"))
import test_c25 as c25
from test_c25 import stm
sys.path.insert(0, str(HERE.parents[2] / "04_PC_Serial_Control/tools"))
from export_temperature_adc import read_current, read_temperature

AIR = "BV,AIR,b=99,s=1,q=1,k=1,p=MXULF090050143"
GROUND = "BV,GROUND,b=99,s=1,q=1,k=1,d=F,cps=400,sec=5,limit=2100,start=90,ctl=PI_GROUND"
STOPPED = c25.tel().replace("FAULT", "DISARMED").replace("ESTOP_ACTIVE", "DISARM")
HIGH = c25.k1(down=12590000, state="BOTH_HIGH")
LOW = c25.k1(up=0, down=0, state="BOTH_LOW")
SENSOR_ONLY = "#define TMR_C41_SENSOR_ONLY 1U" in c25.pc.ESP.read_text()


@pytest.fixture(scope="module")
def gate(tmp_path_factory):
    # The same host adapter as C-25, with a probe after its UART input loop.
    pc = c25.pc
    root = tmp_path_factory.mktemp("c38")
    src = pc.ESP.read_text()
    unit = pc.native(src, pc.owner.host(src), preview=False)
    unit = unit[:unit.index("static void reset_fixture(void)")]
    unit = unit.replace("#define httpd_resp_set_type",
        "#define httpd_resp_send_chunk(a,b,c) ((void)(b), ESP_OK)\n#define httpd_resp_set_type")
    (root / "gate.c").write_text(unit + (HERE / "esp_gate.c").read_text())
    subprocess.run([*c25.FLAGS, "-Wno-unused-function", "-I", pc.ESP.parent,
                    "-I", c25.HERE, root / "gate.c", *sorted(pc.ESP.parent.glob("wifi_control_*.c")),
                    "-o", root / "gate"], check=True, timeout=25)
    return root / "gate"


@pytest.mark.parametrize("startup,tel,k1,age,plan,expected", [
    ("FAILED", c25.tel(), LOW, 0, AIR, False),
    ("FAILED", STOPPED, HIGH, 0, AIR, False),
    ("READY", c25.tel(), HIGH, 0, AIR, False),
    ("READY", STOPPED, HIGH, 249, AIR, True),
    ("READY", STOPPED, HIGH, 250, AIR, False),
    ("READY", STOPPED, LOW, 0, AIR, True),
    ("READY", STOPPED, None, 0, AIR, True),
    ("READY", STOPPED, LOW, 0, GROUND, True),
])
def test_selection_for_installed_profile(gate, startup, tel, k1, age, plan, expected):
    # C-38/C-39 allowed some bench selections. C-41 must also close those cases.
    if SENSOR_ONLY:
        expected = False
    stream = ["@0", tel] + ([k1] if k1 else []) + [f"@{age}"]
    snapshot, result = c25.invoke(gate, "\n".join(stream)+"\n", startup, plan).splitlines()
    assert json.loads(snapshot)["phase"] == ("READY" if expected else "WAIT")
    assert result == ("SELECT" if expected else "IDLE")


def test_k1_valid_is_not_a_motor_permission(stm):
    # Mean ADC counts x100. Stable pair, then a differential, a step and overrange.
    pairs = [(215000, 215000), (215000, 215000), (215000, 211000),
             (215000, 215000), (212000, 212000), (212000, 212000), (290000, 290000)]
    samples = [f"{i} {100*i} {u} 150800 {d}" for i, (u, d) in enumerate(pairs, 1)]
    lines = c25.invoke(stm, "0\n" + "\n".join(samples) + "\n").splitlines()
    rows = [dict(field.split("=") for field in line.split(",")[1:]) for line in lines]
    assert [(r["valid"], r["state"], r["reason"]) for r in rows] == [
        ("1", "PENDING", "BOTH_HIGH"), ("1", "BOTH_HIGH", "-"),
        ("1", "REVIEW", "pair_gap"), ("1", "PENDING", "BOTH_HIGH"),
        ("1", "PENDING", "voltage_step"), ("1", "BOTH_HIGH", "-"),
        ("0", "OUT_OF_RANGE", "input_range")]


def test_c36_temperature_window_loss():
    raw = (c25.DATA / "sensors_c36/raw.bin").read_bytes()
    windows = read_temperature(BytesIO(raw))
    assert len(windows) == 62 and all(w["observed_blocks"] == 10 for w in windows)
    lines = raw.splitlines(keepends=True)
    del lines[windows[3]["source_line"] - 1]
    with pytest.raises(ValueError, match="missing TEMP_AVG"):
        read_temperature(lines)


def test_status_snapshot_is_not_a_per_block_voltage_log():
    capture = c25.DATA / "sensors_c36"
    with (capture / "raw.bin").open("rb") as source:
        blocks = {(r["seq"], r["board_ms"]) for r in read_current(source)}
    rows = [json.loads(line) for line in (capture / "status.jsonl").read_text().splitlines()]
    live = [s for s in rows if s["stm_connected"] and not s["stm_stale"]]
    assert len(live) == 415 and all(s["startup_state"] == "FAILED" and
                                    s["err"] == s["drop"] == 0 for s in live)
    k1 = {(k["seq"], k["ms"]) for s in live if (k := s["k1"]) and k["valid"]}
    assert k1 < blocks and len(k1) == 414 and len(blocks - k1) == 208


def phase_sweep(pwm_period, scan_period, scans):
    """Sample an ideal logic-level PWM pulse at every initial timer phase.

    This illustrates sensitivity to phase. It does not simulate motor current,
    analog filtering, the ADC acquisition interval or physical clock jitter.
    """
    phases = sorted((i * scan_period) % pwm_period for i in range(scans))
    maximum_gap = max(b - a for a, b in zip(phases, phases[1:] + [pwm_period]))
    compare = pwm_period * 90 // 1000
    hits = [sum((t + offset) % pwm_period < compare for t in phases)
            for offset in range(pwm_period)]
    return maximum_gap, min(hits), max(hits)


def test_timer_phase_coverage():
    tim = (c25.CORE / "Src/tim.c").read_text()
    adc = (c25.CORE / "Src/adc.c").read_text()
    ioc = (c25.CORE.parent / "stm32_uart_mvp.ioc").read_text()
    assert "RCC.APB1TimFreq_Value=84000000\n" in ioc
    assert "hadc1.Init.ExternalTrigConv = ADC_EXTERNALTRIGCONV_T2_TRGO;" in adc
    assert "hadc1.Init.ContinuousConvMode = DISABLE;" in adc
    assert "TIM_TRGO_UPDATE" in tim.split("void MX_TIM2_Init(void)")[1].split("void MX_TIM3_Init")[0]
    assert "ADC_BENCH_SCANS_PER_HALF = 200U" in (c25.CORE / "Src/main.c").read_text()

    def period(timer):
        assert f"htim{timer}.Init.CounterMode = TIM_COUNTERMODE_UP;" in tim
        psc, arr = [int(re.search(rf"htim{timer}\.Init\.{name} = (\d+);", tim)[1])
                    for name in ("Prescaler", "Period")]
        return (psc + 1) * (arr + 1)

    pwm, scan = period(4), period(2)
    assert pwm == 4421 and scan == 42000 and 2 * scan == 19 * pwm + 1
    assert phase_sweep(pwm, scan, 200) == (2112, 0, 100)
    # Numerical comparison only. The block duration and PWM period stay fixed.
    assert 43750 * 192 == scan * 200 == 8400000
    assert phase_sweep(pwm, 43750, 192) == (27, 16, 18)


def test_phase_sensitivity_after_nominal_rc():
    # Illustrative steady-state, unit-height pulses, not measured motor current.
    period, high = 4421, 397
    tau = 84000000 * 12000 * 100e-9  # 12 kOhm / 100 nF candidate, in timer ticks
    peak = (1 - exp(-high / tau)) / (1 - exp(-period / tau))
    trough = peak * exp(-(period - high) / tau)
    wave = [1 - (1 - trough) * exp(-i / tau) if i < high else
            peak * exp(-(i - high) / tau) for i in range(period)]

    def bounds(scan, count):
        means = [sum(wave[(n * scan + offset) % period] for n in range(count)) / count
                 for offset in range(period)]
        return tuple(round(x * 100, 4) for x in (min(means), max(means)))

    assert bounds(42000, 200) == (8.9029, 9.0572)
    assert bounds(43750, 192) == (8.9795, 8.9802)
