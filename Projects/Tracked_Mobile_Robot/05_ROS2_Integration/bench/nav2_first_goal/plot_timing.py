"""Generate the offline timing explorer, check every offset and print its 0 ms view."""
import base64
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from replay_forward import read
from replay_pair_pi import ROOT

sys.path.insert(0, str(ROOT/'03_Firmware/tests/esp_duty_browser_candidate'))
from browser import Chrome


def render(folder):
    source = [[int(r[k]) for k in ('ms', 'goal_L', 'goal_R')]
              for r in read(folder/'commands.csv') if int(r['ms']) >= 11000]
    stats = read(folder/'phases.csv')
    runs = [[int(r['latest_turn_ms']), int(r['step15_turn_ms']), []] for r in stats]
    for row in read(folder/'ticks.csv'):
        if int(row['ms']) >= 11000:
            pair = [int(row[k]) for k in ('ms', 'latest_L', 'latest_R', 'step15_L', 'step15_R')]
            runs[int(row['phase_ms'])][2].append(pair)
    template = Path(__file__).with_name('timing_view.html.in').read_text()
    html = template.replace('__SOURCE__', json.dumps(source)).replace('__RUNS__', json.dumps(runs))
    (folder/'timing.html').write_text(html)
    with TemporaryDirectory() as tmp, Chrome(Path(tmp)) as chrome:
        chrome.resize(1100, 930)
        chrome.page(html)
        for i, r in enumerate(stats):
            got = chrome.evaluate(f"byId('offset').value={i};render();" + """
                [byId('delay').textContent,byId('picked').textContent,byId('lowText').textContent,
                 !!document.querySelector('path[d*="NaN"]')]""")
            assert got[0] == f"제한을 두면 {r['extra_ms']} ms 더 늦음"
            assert ('169번 선택' in got[1]) == bool(int(r['selected_169']))
            assert got[2].endswith(f"최신 목표 {r['min_latest_R']} CPS　/　±15 제한 {r['min_step15_R']} CPS")
            assert not got[3]
        for pos in (21, 68, 0):
            chrome.evaluate(f'document.querySelector("[data-phase=\'{pos}\']").click()')
            assert chrome.evaluate("byId('chosen').textContent") == f'{pos} ms'
        pdf = chrome.call('Page.printToPDF', preferCSSPageSize=True, printBackground=True)
        (folder/'timing.pdf').write_bytes(base64.b64decode(pdf['data']))
        print('Checked offsets', len(stats), 'buttons', 3, chrome.version)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O')
    render(Path(sys.argv[1]))
