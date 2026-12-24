"""Compare pre-C45 reset-write failures. PC-only generated mocks, no transport access."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

project = Path(__file__).resolve().parents[5]
tests = project / "03_Firmware/tests"
sys.path.insert(0, str(tests))
from adc_link_host import CORE, adc_host
import test_sensor_link_bench


def at_c44(path):
    return subprocess.check_output(["git", "show", "2933bcb0:Projects/Tracked_Mobile_Robot/03_Firmware/" + path],
                                   cwd=project)


with tempfile.TemporaryDirectory(prefix="tmr-old-imu-") as tmp:
    root = Path(tmp)
    core = root / "stm32_uart_mvp/Core"
    (root / "shared").symlink_to(tests.parent / "shared")
    shutil.copytree(CORE, core)
    (core / "Src/main.c").write_bytes(at_c44("stm32_uart_mvp/Core/Src/main.c"))
    # Use the fixture from the same revision to avoid any C-45 pin behavior.
    test_sensor_link_bench.HERE = root
    (root / "k1_voltage_c24").symlink_to(tests / "k1_voltage_c24")
    fixture = at_c44("tests/sensor_link_host_fixture.c")
    (root / "sensor_link_host_fixture.c").write_bytes(fixture)
    boot = fixture.decode().split("int main(int argc,")[0]
    boot = boot.replace("HAL_ERROR, HAL_BUSY }", "HAL_ERROR, HAL_BUSY, HAL_TIMEOUT }")
    pos = boot.index("{ assert(!running && addr == 0x96 && n == 21")
    boot = boot[:pos] + '''{
    assert(!running && addr == 0x96 && n == 5 && !memcmp(p, (uint8_t[]){5,0,1,0,1}, 5));
    assert(ms == 500U && limit == 100);
    if (CASE("NACK")) i->error = 4;
    if (CASE("TIMEOUT")) ms += 100;
    return CASE("NACK") ? HAL_ERROR : CASE("BUSY") ? HAL_BUSY : HAL_TIMEOUT;
}
''' + boot[boot.index("HAL_StatusTypeDef HAL_I2C_Master_Receive_IT(",pos):]
    driver = root / 'legacy-stub.c'
    driver.write_text(boot+r'''
int main(int argc, char **argv)
{
    assert(argc == 2);
    (void)feed; (void)check_adc; (void)replay_capture;
    scenario = argv[1];
    estop = no_packet = 1;
    #include "start.inc"
    assert(link_error && !strcmp(link_error, "reset_tx_fail"));
    assert(!gyro_stream_enabled);
    no_packet = 0;
    running = 1;
    for (step=0; step<1200; ++step, ++ms) {
        progress();
        adc_progress();
        #include "step.inc"
        assert(!reads && !link_gyro_count && !irqs);
        assert(!motor_left_duty_permille && !motor_right_duty_permille);
    }
    assert(strstr(usb, "imu=reset_tx_fail,usb_err=0"));
    printf("C44 %s => %s, gyro=%u, reads_after=%u\n", scenario,link_error,(unsigned)link_gyro_count,reads);
}
''')
    with adc_host(core, driver) as exe:
        for kind in ("NACK", "BUSY", "TIMEOUT"):
            subprocess.run([exe, kind], cwd=exe.parent, check=True, timeout=5)
