"""SENSOR-LINK-06. Native PC fixtures only. Never edit firmware or open a port."""
import argparse
import hashlib
from itertools import product
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import test_gyro_wifi as gyro
import test_sensor_link_wifi as link
from test_sensor_link_bench import CORE, HERE

GUIDE = HERE / "sensor_link_split_ko.md"
BEFORE = {
    "Inc/main.h": "e22d3aa77246964f64d3efb7d4d35117cb1cb12b7cf3584bf3b557ea3d900ed6",
    "Inc/uart_mvp_protocol.h": "7944c27b7c61df7c075cf0a5c49c4b98c4fc86de76bd3208c21bc0d3695efa52",
    "Src/main.c": "f88ae63d83bc96eb7915270c2b8dd37e1f98b1cd200ad8f62a740bd0ba24d40d",
    "Src/uart_mvp_protocol.c": "f0f7f32f8df912ffcd89e29f77ca59111b3db941d62b8d40ede88edc6953245e",
}
FLAGS = ("TMR_SENSOR_LINK_BENCH_ENABLED", "TMR_GYRO_STREAM_ENABLED", "TMR_LINK_DIAGNOSTICS_ENABLED")


def hashes(core):
    return {name: hashlib.sha256((core / name).read_bytes()).hexdigest() for name in BEFORE}


def candidate(core):
    if hashes(core) != BEFORE:
        raise SystemExit("The guide requires the original files. Use --saved after editing.")
    guide = GUIDE.read_text(encoding="utf-8")
    edits = re.findall(r"^### (\d+)\. \[([^ ]+) (\d+)(?:~(\d+))?행\][^\n]*\n"
                       r"\n[^\n]+\n\n\x60{3}c\n(.*?)\n\x60{3}$", guide, re.M | re.S)
    assert len(edits) == 14
    previous = {}
    for i, (number, name, start, end, code) in enumerate(edits, 1):
        assert int(number) == i and name in BEFORE
        path = core / name
        data = path.read_bytes()
        lines = data.splitlines(keepends=True)
        lo, hi = int(start), int(end or start)
        assert 1 <= lo <= hi < previous.get(name, len(lines) + 1)
        previous[name] = lo
        newline = b"\r\n" if b"\r\n" in data else b"\n"
        lines[lo-1:hi] = [line.encode() + newline for line in code.splitlines()]
        path.write_bytes(b"".join(lines))


# The existing mock aborts on PWM startup. Record mock starts here to check both
# compiled branches. No ARM/CMD is sent to the branch without the bench lock.
CASES = r'''
int main(int argc, char **argv) {
    assert(argc == 2);
    scenario = argv[1];
    ms = 100U;
#if !TMR_SENSOR_LINK_BENCH_ENABLED
    TIM_HandleTypeDef htim4 = { .Instance = TIM4 };
#endif
    #include "start.inc"
    assert(rx != NULL);
    assert(starts == (TMR_SENSOR_LINK_BENCH_ENABLED ? 0U : 2U));
    assert((motor_timer == NULL) == TMR_SENSOR_LINK_BENCH_ENABLED);
    running = 1;
    for (step = 0; step < 1250; ++step, ++ms) {
        progress();
        if (step == 1) feed("PING,seq=10\n");
        if (step == 5) feed("DISARM,seq=11\n");
#if TMR_SENSOR_LINK_BENCH_ENABLED
        if (step == 10) feed("ARM,seq=12\n");
        if (step == 15) feed("CMD,seq=13,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
#endif
        if (step == 30) { --htim3.counter; htim5.counter += 2; }
        if (CASE("usb_full") && step % 20U == 0U) no_packet = 0;
        #include "step.inc"
        assert(s_state == ROBOT_DISARMED && !s_has_accepted_cmd && !s_encoder_arm_valid);
        assert(!s_tx_fault && !motor_left_duty_permille && !motor_right_duty_permille);
    }
    assert(strstr(uart, "PONG,seq=10,") && strstr(uart, "ACK,seq=11,type=DISARM,"));
    assert(strstr(uart, "left_count=1,right_count=2,"));
#if TMR_SENSOR_LINK_BENCH_ENABLED
    assert(strstr(uart, "ERR,seq=12,type=ARM,code=SENSOR_LINK_ONLY"));
    assert(strstr(uart, "ERR,seq=13,type=CMD,code=SENSOR_LINK_ONLY"));
#endif
    unsigned samples = 0;
    for (const char *p = uart; (p = strstr(p, "IMU_GYRO,rx_ms=")); ++p) ++samples;
#if TMR_GYRO_STREAM_ENABLED
    unsigned expected = CASE("usb_full") ? 63U : CASE("burst18") ? 30U : 13U;
    assert(samples == expected && irqs == 3 && !link_error);
    if (CASE("burst18")) {
        const char *wire = uart;
#if TMR_LINK_DIAGNOSTICS_ENABLED
        const char *mirror = usb;
#endif
        for (unsigned seq = 110; seq <= 127; ++seq) {
            char key[48];
            snprintf(key, sizeof key, "IMU_GYRO,rx_ms=102,seq=%u,", seq);
            wire = strstr(wire, key);
            assert(wire);
#if TMR_LINK_DIAGNOSTICS_ENABLED
            mirror = strstr(mirror, key);
            assert(mirror);
#endif
        }
    }
    assert(strstr(uart, "x_mrad_s=1000,y_mrad_s=-1000,z_mrad_s=500\r\n"));
#else
    assert(!reads && !irqs && !samples);
#endif
#if TMR_LINK_DIAGNOSTICS_ENABLED
    assert(strstr(usb, "ENC,seq=") && strstr(usb, "SENSOR_LINK,"));
#if TMR_GYRO_STREAM_ENABLED
    assert(strstr(usb, "IMU_GYRO,rx_ms=") && strstr(usb, "imu=OK"));
    assert((link_usb_errors > 0) == CASE("usb_full"));
    if (!CASE("usb_full")) {
        unsigned mirrored = 0;
        for (const char *p = usb; (p = strstr(p, "IMU_GYRO,rx_ms=")); ++p) ++mirrored;
        assert(mirrored == samples);
    }
#else
    assert(!strstr(usb, "IMU_GYRO,") && strstr(usb, "imu=OFF"));
#endif
#else
    assert(!usb[0]);
#endif
    printf("PASS lock=%u gyro=%u diag=%u %s UART1 gyro=%u\n", TMR_SENSOR_LINK_BENCH_ENABLED,
           TMR_GYRO_STREAM_ENABLED, TMR_LINK_DIAGNOSTICS_ENABLED, scenario, samples);
}
'''


def settings(header, values):
    for name, value in zip(FLAGS, values):
        header, n = re.subn(rf"^#define\s+{name}\s+1U\b", f"#define {name} {value}", header,
                            flags=re.M)
        assert n == 1, name
    return header


def matrix(work, core):
    link.prepare_stm(work, core)
    fixture = (HERE / "sensor_link_host_fixture.c").read_text().split("int main(int argc,")[0]
    mock = "HAL_StatusTypeDef HAL_TIM_PWM_Start"
    fixture = fixture.replace(mock, "static unsigned starts;\n" + mock)
    fixture = fixture.replace("{ assert(0); return HAL_ERROR; }",
                              "{ ++starts; return HAL_OK; }")
    fixture = fixture.replace('#include "functions.inc"', r"""
#undef HAL_UART_GetState
#define HAL_UART_GetState(u) ((u)->busy || ((u) == &huart2 && step < 900 && \
                               (CASE("usb_busy") || CASE("usb_full"))))
#include "functions.inc"
""")
    # Synthesize the observed startup grouping with known Q9 axes.
    fixture = fixture.replace("const uint8_t data[] =", "uint8_t data[189] =")
    fixture = fixture.replace("assert(pending == 4U || pending == len);", """
        if (CASE("burst18") && step < 10U) {
            len = sizeof data;
            for (unsigned i = 0; i < 18U; ++i) {
                if (i) memcpy(data + 9 + 10*i, data + 9, 10);
                data[10 + 10*i] = 110U + i;
            }
        }
        assert(pending == 4U || pending == len);
""")
    (work / "matrix.c").write_text(fixture + CASES)
    header = (work / "main.h").read_text()
    cc = ["cc", "-std=c11", "-Wall", "-Werror", "-I.", "matrix.c", "-o", "matrix"]
    for flags in product(("0U", "1U"), repeat=3):
        (work / "main.h").write_text(settings(header, flags))
        subprocess.run(cc, cwd=work, check=True, timeout=15)
        for scenario in ("normal", "usb_busy", "usb_full", "burst18"):
            subprocess.run(["./matrix", scenario], cwd=work, check=True, timeout=5)
    for i in range(len(FLAGS)):
        for bad in ("2U", "TYPO"):
            values = ["1U"] * 3
            values[i] = bad
            (work / "main.h").write_text(settings(header, values))
            result = subprocess.run(cc, cwd=work, capture_output=True, timeout=15)
            assert result.returncode and b"functions.inc" in result.stderr, (FLAGS[i], bad)
    print("PASS invalid switch values rejected (6 cases)", flush=True)


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--candidate", action="store_true", help="apply guide to temporary copy")
    mode.add_argument("--saved", action="store_true", help="check user-saved sources")
    args = parser.parse_args()
    before = hashes(CORE)
    with tempfile.TemporaryDirectory(prefix="link06-") as tmp:
        root = Path(tmp)
        core = root / "Core"
        for folder in ("Inc", "Src"):
            shutil.copytree(CORE / folder, core / folder)
        if args.candidate:
            candidate(core)
        print("SENSOR-LINK-06 native PC only", "candidate" if args.candidate else "saved", flush=True)
        for name, sha in hashes(core).items():
            print(name, sha, flush=True)
        gyro.exercise(root, core, (gyro.ROOT / gyro.ESP).read_text())
        matrix(root, core)
    assert hashes(CORE) == before
    print("PASS firmware source files unchanged")


if __name__ == "__main__":
    main()
