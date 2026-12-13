"""Check the Markdown edit candidate or the saved PAGE. Native PC fixtures only."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import subprocess
import tempfile

from test_wasd_sensor_link import ESP, HERE, build

ORIGINAL = '7461e1fa721e9c7168930f40a813234afeaccf7413b9b6f3dd6e32dfb8ba2cf4'


def candidate(src):
    if sha256(src.encode()).hexdigest() != ORIGINAL:
        raise SystemExit('Original has changed. Inspect the saved file and use --saved after editing.')
    guide = (HERE / 'wifi_curve_keys_ko.md').read_text()
    blocks = re.findall(r'^```c\n(.*?)\n```$', guide, re.M | re.S)
    assert len(blocks) == 4
    lines = src.split('\n')
    for (start, end), block in zip([(667,667),(565,565),(541,544),(277,277)], blocks):
        lines[start-1:end] = block.splitlines()
    return '\n'.join(lines)


def main():
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--node', default='node')
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--candidate', action='store_true')
    mode.add_argument('--saved', action='store_true')
    args = cli.parse_args()
    original = (ESP / 'wifi_link_main.c').read_text()
    source = candidate(original) if args.candidate else original
    block = re.search(r'static const char PAGE\[\] =([\s\S]*?);\n\nstatic ',source)[1]
    html = ''.join(json.loads(token[0]) for token in re.finditer(r'"(?:[^"\\]|\\.)*"', block))
    assert 'Q=W+A · E=W+D · Z=S+A · C=S+D' in html and '곡선 Q/E/Z/C' in html
    assert 'const DRIVE_KEY_TIMEOUT_MS=1200;' in html and 'nextCmdAt=performance.now()+80;' in html
    print('candidate' if args.candidate else 'saved', 'PAGE',len(html.encode()),sha256(html.encode()).hexdigest())
    with tempfile.TemporaryDirectory(prefix='tmr-curves-') as tmp:
        work = Path(tmp)
        src = work / 'wifi_link_main.c'
        src.write_text(source)
        # Check the C literals independently, including the semicolons in the JS.
        mode = source.index('#define WIFI_UART_PARTIAL_TEST_MODE 0U')
        banner = source[mode:source.index('static esp_err_t wifi_uart_test_post(', mode)]
        literal = '#include <stdio.h>\n' + banner + 'static const char PAGE[] =' + block
        (work/'page.c').write_text(literal+';\nint main(void){return fputs(PAGE,stdout)<0;}\n')
        subprocess.run(['cc','-std=c11','-Wall','-Werror','page.c','-o','page'],cwd=work,check=True,timeout=15)
        assert subprocess.check_output([work/'page'],timeout=5) == html.encode()
        for name in ['wasd','nonzero','distance','dashboard']:
            flags = ['--curves'] if name=='wasd' else []
            out = subprocess.check_output([args.node,HERE/f'test_wifi_{name}_page.js',src,*flags],
                                          text=True,timeout=25)
            for line in out.splitlines():
                if not line.startswith('PASS ') and 'PASS' in line:
                    print(line)
        # Only the browser changes. The UART, ESP32 control and STM32 mocks use saved sources.
        build(work, 0)
        out = subprocess.check_output([args.node,HERE/'wasd_sensor_browser.js',src,
                                      work/'drive',work/'locked','--curves'],timeout=50)
        data = json.loads(out)
        assert data['passed']==144
        print('PC browser/ESP32/STM32',data['passed'],'PASS (88 baseline + 56 curve scenarios)')
        for row in data['results']:
            if row['name'] in {k+'-keyup' for k in 'QEZC'}:
                f = row['feedback']
                print(row['name'], 'held ms',row['at']-row['keyAt'],'simulated PWM',f['left'],f['right'],
                      'simulated zero after ms',row['toZero'])
    assert (ESP / 'wifi_link_main.c').read_text()==original


if __name__ == '__main__':
    main()
