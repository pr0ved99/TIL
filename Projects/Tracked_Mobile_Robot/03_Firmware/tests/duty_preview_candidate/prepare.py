"""Assemble the proposed STM32 files in a temporary tree only."""
from hashlib import sha256
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
CORE = TESTS.parent / 'stm32_uart_mvp/Core'
BASE = {
    'Inc/main.h': '38e8ced60f6a5a9f29e45137849f574077f88267c51afa06604e74e8c223e4e5',
    'Inc/duty_uart.h': '7a1b1085cdfb8c3a239485bfd97b0ea714dbf9e42d312db6ef053a87442eb569',
    'Src/main.c': 'ff49230a13a982fb465c70f9b22186fc771b28286f91a8bb6ded1417143fc7e0',
    'Src/uart_frame_parser.c': 'b27f74c465e332094ca0d5017a9d1fc1cbb41973898cd011870f931d8e486ede',
    'Src/uart_mvp_protocol.c': 'a1d086fa4a855a5cf210588dc7fa9aae55f34370ada68e4159dd5b0fd96de4b2',
}
HANDLE = 'static void handle_line(const char *line, size_t line_len){'


def digest(text):
    return sha256(text.encode()).hexdigest()


def preview_flag(header):
    flags = re.findall(r'^#define TMR_DUTY_PREVIEW_ENABLED[ \t]+1U$', header, re.M)
    assert len(flags) == 1, 'expected one enabled preview flag'
    return flags[0]


def comparison_text(name, text):
    """Match only reviewed formatting/diagnostic differences. Never write this text."""
    if name == 'Inc/main.h':
        return text.replace(preview_flag(text), '#define TMR_DUTY_PREVIEW_ENABLED 1U')
    if name == 'Src/main.c':
        text = re.sub(r'"[iI]nvalid duty preview setting"\);\n\n?(?=_Static_assert\(TMR_SENSOR_LINK_)',
                      '"Invalid duty preview setting");\n\n', text)
        return text.replace('TMR_SENSOR_LINK_BENCH_ENABLED == 1U,',
                            'TMR_SENSOR_LINK_BENCH_ENABLED ==1U,')
    return text


def propose(path, text):
    """Use the exact ranges and blocks the user will copy in CubeIDE."""
    blocks = re.findall(r'^```c\n(.*?)\n```$', (HERE/'README.md').read_text(), re.M | re.S)
    assert len(blocks) == 5
    lines = text.splitlines(keepends=True)
    if path == 'Src/uart_mvp_protocol.c':
        assert len(lines) == 1378 and lines[910].rstrip() == HANDLE
        return ''.join(lines[:910]) + (HERE/'uart_tail.c.txt').read_text()
    for lo, hi, index in {
        'Inc/main.h': [(89,89,0)],
        'Inc/duty_uart.h': [(8,8,1)],
        'Src/uart_frame_parser.c': [(338,340,2)],
        'Src/main.c': [(1108,1114,3), (48,60,4)],
    }[path]:
        lines[lo-1:hi] = [blocks[index] + '\n']
    return ''.join(lines)


def stage(target, saved):
    shutil.copytree(CORE, target)
    expected = {}
    for row in (HERE/'expected.sha256').read_text().splitlines():
        checksum, name = row.split()
        expected[name] = checksum
    for name, source_hash in BASE.items():
        f = target / name
        if not saved:
            assert sha256(f.read_bytes()).hexdigest() == source_hash, (name, 'Check saved edits with --saved')
            f.write_text(propose(name, f.read_text()))
        text = f.read_text()
        compare = comparison_text(name, text) if saved else text
        assert digest(compare) == expected[name], (name, 'unexpected edit or copy mismatch')
        print(digest(text), name, 'reviewed formatting/diagnostic' if compare != text else 'exact')
    protocol = (target/'Src/uart_mvp_protocol.c').read_text()
    tail = (HERE/'uart_tail.c.txt').read_text().rstrip()
    assert protocol.rstrip().endswith(tail) and tail.startswith((HERE/'preview.inc').read_text().rstrip())
    assert protocol.count(HANDLE) == 1
    return target
