"""Read-only source selection for RF-0 / RF-1. No checkout, fetch, SDK or device."""
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
REVIEW = 'b3eabf21a849a9341fe396a96b3b3bb6e85457e3'
BASE = '148ac199752e7f4fd37b7745ff2924af16e51277'


def materialize(rev, tmp):
    root = tmp/rev
    for name in ('esp32_wifi_link/main/wifi_link_main.c',
                 'stm32_uart_mvp/Core/Inc/speed_controller.h',
                 'stm32_uart_mvp/Core/Inc/duty_trial.h',
                 'stm32_uart_mvp/Core/Src/speed_controller.c',
                 *(('shared/ground_pi.h', 'shared/ground_pi.def') if rev == BASE else ())):
        dest = root/name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(subprocess.check_output(['git', 'show', f'{rev}:./{name}'], cwd=FW))
    return root
