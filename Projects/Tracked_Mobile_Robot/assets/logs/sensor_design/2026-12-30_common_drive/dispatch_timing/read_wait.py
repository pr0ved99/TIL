"""Optional host experiment with the local ESP-IDF uart_read_bytes implementation."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from timeline import HERE, capture


def main():
    sdk = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home()/'.espressif/v6.0.2/esp-idf'
    source = sdk/'components/esp_driver_uart/src/uart.c'
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != 'c5b9db893dbefb4f0b2e2ee2eaae12625e842a646b597994f511217efec81018':
        raise SystemExit('Review this driver version before using these PC stubs.')
    driver = raw.decode()
    start = driver.index('int uart_read_bytes(')
    end = driver.index('\n}', start)+2
    _, _, rows = capture('browser_pi_02')
    line, = [(s+'\r\n').encode('ascii') for t,s in rows.values()
             if t == 48864 and s.startswith('IMU_GYRO,')]
    assert len(line) == 63
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder/'read.inc').write_text(driver[start:end])
        exe = folder/'read_wait'
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-I',folder,
                        HERE/'read_wait.c','-o',exe],check=True)
        subprocess.run([exe],input=line,check=True)


if __name__ == '__main__':
    main()
