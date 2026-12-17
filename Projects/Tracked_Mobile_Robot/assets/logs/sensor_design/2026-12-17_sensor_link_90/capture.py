"""Record only the ST-LINK VCP on a preconfigured, idle raw 115200 interface."""
import datetime
import os
from pathlib import Path
import select
import sys
import termios
import time

LINK = '/dev/serial/by-id/usb-STMicroelectronics_STM32_STLink_066AFF495051727187255228-if02'


def main(output, stop_file):
    fd = os.open(LINK, os.O_RDONLY | os.O_NOCTTY | os.O_NONBLOCK)
    buffer = b''
    start = last = time.monotonic()
    try:
        settings = termios.tcgetattr(fd)
        if settings[4] != termios.B115200 or settings[3] & (termios.ICANON|termios.ECHO):
            raise RuntimeError("Expected already configured 115200 raw VCP")
        with output.open('x', buffering=1) as stream:
            while not stop_file.exists() and time.monotonic()-start < 1200:
                if not select.select([fd], [], [], .2)[0]:
                    if time.monotonic()-last > 12:
                        raise TimeoutError("USB silent")
                    continue
                data = os.read(fd, 4096)
                if not data:
                    raise EOFError("VCP lost")
                last = time.monotonic()
                stamp = datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')
                *lines, buffer = (buffer+data).split(b'\n')
                for line in lines:
                    print(stamp, line.rstrip(b'\r').decode('ascii','replace'), file=stream)
    finally:
        os.close(fd)


if __name__=='__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
