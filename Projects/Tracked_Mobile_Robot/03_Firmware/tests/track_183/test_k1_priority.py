"""Native STM32 UART selection, simulated completion ticks. No board I/O."""
from pathlib import Path
import subprocess

from test_track183 import c25, driver, profile

HERE = Path(__file__).resolve().parent


def test_track183_uart_load(driver, tmp_path):
    root = driver.parent
    src = (root / "uart_mvp_protocol.c").read_text()
    # Use the same STM32 HAL fixture as the end-to-end drive tests. A second
    # copy of the poll function allows injection of already-queued messages.
    start = src.index("static void uart_tx_poll(void)")
    poll = src[start:src.index("\n}", start) + 2]
    assert poll.count("uart_tx_select_gyro(now_ms)") == 1
    assert poll.count("link44_poll(now_ms)") == 1
    (tmp_path / "poll.inc").write_text(poll + "\n")
    usart = (c25.CORE / "Src/usart.c").read_text()
    for field in ("BaudRate = 115200", "WordLength = UART_WORDLENGTH_8B",
                  "Parity = UART_PARITY_NONE", "StopBits = UART_STOPBITS_1"):
        assert f"huart1.Init.{field};" in usart
    exe = tmp_path / "k1_priority"
    subprocess.run([*c25.FLAGS, "-DTMR_TRACK183_ENABLED=1", "-fsanitize=address",
                    "-no-pie", "-I", tmp_path, "-I", root, "-I", HERE.parent,
                    "-I", HERE.parent / "k1_voltage_c24", "-I", c25.CORE / "Src",
                    HERE / "k1_priority_host.c", c25.CORE / "Src/k1_voltage.c",
                    "-o", exe], check=True, timeout=30)
    subprocess.run([exe], check=True, timeout=10)
