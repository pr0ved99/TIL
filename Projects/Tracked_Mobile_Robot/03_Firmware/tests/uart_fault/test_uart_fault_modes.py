"""Native PC replay of the legacy UART test switches. No board or serial I/O."""
from pathlib import Path
import re
import shutil
import subprocess

import pytest

TESTS = Path(__file__).resolve().parents[1]
CORE = TESTS.parent / "stm32_uart_mvp/Core"
SRC = CORE / "Src"
PROTOCOL = SRC / "uart_mvp_protocol.c"
DISPATCH = TESTS / "refactor_rf26/dispatch.c"


def enable(text, name):
    changed, count = re.subn(rf"^(#define {name}\s+)0U$", r"\g<1>1U", text, flags=re.M)
    assert count == 1, name
    return changed


def prepare(work):
    # Keep the project's include paths. Change only the temporary PC copy.
    inc = work / "Inc"
    shutil.copytree(CORE / "Inc", inc)
    (inc / "stm32f4xx_hal.h").touch()
    header = inc / "main.h"
    src = header.read_text()
    for name in ("K1_RUNTIME", "SENSOR_LINK_BENCH", "GYRO_STREAM", "LINK_DIAGNOSTICS"):
        src, count = re.subn(rf"^(#define TMR_{name}_ENABLED\s+)[01]U", r"\g<1>0U", src, flags=re.M)
        assert count == 1
    header.write_text(src)

    # Reuse the real parser, mapper, distance and PWM modules from the sensor
    # fixture. RF26 drives the UART interrupt state and observes both PWMs.
    hal, marker, _ = (TESTS / "sensor_link_host_fixture.c").read_text().partition(
        '#include "uart_mvp_protocol.c"')
    assert marker
    for old, new in [
        ('#include "main.h"', '''#include "main.h"
static TIM_HandleTypeDef htim4 = {.Instance=TIM4};
static unsigned compare[3];
#define __HAL_TIM_GET_COMPARE(t,c) compare[(c)-1]
'''),
        ("assert((v) == 0U)", "(compare[(c)-1]=(v))"),
        ("assert(0); return HAL_ERROR;", "assert(t == &htim4); return HAL_OK;"),
        ("assert(level == GPIO_PIN_RESET);", "assert(pin == MOTOR_LEFT_DIR_Pin || pin == MOTOR_RIGHT_DIR_Pin);"),
        ("assert(!running);", "assert(delay == 1U);"),
        ("assert(!running && u == &huart2);", "assert(u == &huart1); fwrite(p, 1, n, stdout);"),
    ]:
        assert hal.count(old) == 1, old
        hal = hal.replace(old, new)
    (work / "virtual_hal.inc").write_text(hal + """
#include "uart_mvp_protocol.h"
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *u) { uart_mvp_on_tx_complete(u); }
""")
    return ["cc", "-std=gnu11", "-Werror=implicit-function-declaration",
            "-I", work, "-I", inc, "-I", SRC, "-I", TESTS, DISPATCH]


def replay(work, args, source):
    (work / PROTOCOL.name).write_text(source)
    exe = work / "dispatch"
    subprocess.run([*args, "-o", exe], check=True, timeout=15)
    return subprocess.check_output([exe], cwd=work, timeout=5)


# Each fault must change only its intended bytes. The rest of the trace covers
# PWM, encoder validity, E-stop, a second DISARM and a forced TX failure.
ACK = b"ACK,seq=17,type=DISARM,t_ms=20\n"
PONG = b"PONG,seq=1,t_ms=1\n"
END_WAIT = b"STATE 520 0 2 0 17 0 0 0 0 0 1 4\n"
FAULTS = {
    "STALE_DISARM_ACK_ONCE": [(ACK, ACK.replace(b"17", b"16"))],
    "WRONG_DISARM_ACK_TYPE_ONCE": [(ACK, ACK.replace(b"DISARM", b"ARM"))],
    "DUPLICATE_DISARM_ACK_SEQ_ONCE": [(ACK, ACK.replace(b"seq=", b"seq=17,seq="))],
    "TRAILING_COMMA_DISARM_ACK_ONCE": [(ACK, ACK[:-1] + b",\n")],
    "OVERFLOW_DISARM_ACK_SEQ_ONCE": [(ACK, ACK.replace(b"17", b"4294967296"))],
    "PARTIAL_FRAME_NAME_DISARM_ACK_ONCE": [(ACK, ACK.replace(b"ACK", b"AC"))],
    "EMBEDDED_CR_DISARM_ACK_ONCE": [(ACK, ACK.replace(b"type", b"\rtype"))],
    "CONTROL_BYTE_DISARM_ACK_ONCE": [(ACK, ACK.replace(b"type", b"\x01type"))],
    # The legacy tail uses blocking HAL TX before the queued ACK is polled.
    "OVERLONG_DISARM_ACK_ONCE": [
        (b"STATE 20 ", b"X" * 256 + b"\nSTATE 20 "), (ACK, ACK[:-1] + b",")],
    "STALE_PONG_ONCE": [(PONG, PONG.replace(b"seq=1", b"seq=0"))],
    "SUPPRESS_PONG": [(PONG, b""), (b"PONG,seq=2,t_ms=2\n", b"")],
    "DELAY_DISARM_ACK_ONCE": [
        (ACK, b"TEST_ACK_DELAY,seq=17,t_ms=20,delay_ms=500\n"), (END_WAIT, END_WAIT + ACK)],
    "DROP_CMD_ACK_ONCE": [
        (b"ACK,seq=15,type=CMD,t_ms=18\n", b"TEST_CMD_ACK_DROP,seq=15,t_ms=18,zero_count=10\n")],
}


@pytest.fixture(scope="module")
def bench(tmp_path_factory):
    work = tmp_path_factory.mktemp("uart")
    args = prepare(work)
    source = PROTOCOL.read_text()
    switches = re.findall(r"^#define UART_MVP_(\w+)_TEST_ENABLED\s+(\d+)U$", source, re.M)
    assert sorted(switches) == sorted((name, "0") for name in [*FAULTS, "OUTPUT"])
    trace = replay(work, args, source)
    for marker in [PONG, ACK, END_WAIT, b"ACK,seq=20,type=DISARM,",
                   b"ESTOP_ACTIVE", b"ESTOP_LATCHED", b"ACK,seq=26,type=ESTOP_RESET,"]:
        assert marker in trace
    return work, args, source, trace


@pytest.mark.parametrize("mode", FAULTS)
def test_fault_reply(bench, mode):
    work, args, source, expected = bench
    for old, new in FAULTS[mode]:
        assert expected.count(old) == 1
        expected = expected.replace(old, new)
    assert replay(work, args, enable(source, f"UART_MVP_{mode}_TEST_ENABLED")) == expected


def test_output_stays_separate(bench):
    work, args, source, normal = bench
    output = replay(work, args, enable(source, "UART_MVP_OUTPUT_TEST_ENABLED"))
    assert b" 5 50 0 72 75 " in normal
    assert b" 5 50 0 100 -100 " in output
    assert b"ACK,seq=17,type=DISARM," in output


def test_track183_excludes_legacy_tests(tmp_path):
    # Keep the actual drive header for this check. Only the HAL is stubbed.
    (tmp_path / "stm32f4xx_hal.h").touch()
    args = ["cc", "-E", "-P", "-DTMR_TRACK183_ENABLED=1", "-I", tmp_path,
            "-I", CORE / "Inc", "-x", "c", "-"]
    source = PROTOCOL.read_text()
    expanded = subprocess.check_output(args, input=source.encode(), cwd=SRC, timeout=10)
    assert b"static void handle_disarm(" in expanded
    for marker in (b"try_disarm_test_ack", b"uart_fault_reset", b"try_test_pong",
                   b"delayed_disarm_ack", b"drop_cmd_ack_once", b"s_stale_pong_sent"):
        assert marker not in expanded
    for mode in [*FAULTS, "OUTPUT"]:
        text = enable(source, f"UART_MVP_{mode}_TEST_ENABLED")
        result = subprocess.run(args, input=text.encode(), capture_output=True, cwd=SRC, timeout=10)
        assert result.returncode and b"AS1 cannot share legacy motor" in result.stderr, mode
