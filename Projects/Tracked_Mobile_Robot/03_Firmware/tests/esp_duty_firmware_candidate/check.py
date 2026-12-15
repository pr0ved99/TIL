"""SENSOR-LINK-48. Native tests and local WebSocket only. Never invoke ESP-IDF."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from compose import ESP, FLAG, SWITCH, TARGET, change, compose, page
from pc import build, embedded_page, native, old, web
import loopback

NORMAL_PAGE='c462d4b7d05abf33dbd3bac320e18b2ec078f295b1d3ef9f376802cdcb2f1e35'


def config_checks(w, unit, flags):
    for key,value,reason in (
        (FLAG, '#define '+SWITCH+' 2U','Select 0 or 1'),
        ('#define C1_INFO_BENCH_MODE 3','#define C1_INFO_BENCH_MODE 1','Preview requires'),
        ('#define C1_INFO_BENCH_MODE 3','#define C1_INFO_BENCH_MODE 2','Preview requires'),
        ('#define C1_COMBINED_STM_UART 1','#define C1_COMBINED_STM_UART 0','Preview requires')):
        (w/'config.c').write_text(change(unit,key,value))
        result=subprocess.run(flags+['-E','config.c'], cwd=w, capture_output=True,
                              text=True, timeout=6)
        assert result.returncode and reason in result.stderr, result.stderr
    print('Invalid switch, C1-only modes and missing STM UART rejected (4/4)')


def check(w, src):
    print('SHA256',sha256(src.encode()).hexdigest())
    f,flags,modules=build(w,src)
    old.regression(w,native(change(src,FLAG,''),f,False),flags,modules)
    config_checks(w,native(src,f,False),flags)
    normal=embedded_page(w,change(src,FLAG,'#define '+SWITCH+' 0U'),f,flags,modules)
    assert len(normal.encode())==57119 and sha256(normal.encode()).hexdigest()==NORMAL_PAGE
    print('Original control page unchanged:',len(normal.encode()),NORMAL_PAGE)
    html=embedded_page(w,src,f,flags,modules)
    assert html==page() and 'connect-src \'self\'' in html and 'port.demo' not in html
    assert 'new WebSocket(' in html and 'PC_TRANSPORT' not in html and 'sim.' not in html
    print('Preview-only page:',len(html.encode()),sha256(html.encode()).hexdigest())
    web.raw_trials(w)
    # Deterministic clock and port for time/error injection only.
    body,script=html.split('<script>\n// The ESP serves')
    assert 'connectPreview();' in script
    web.UI=body+web.PORT+'</html>\n'
    with web.Chrome(w) as chrome:
        print('Timing tests with simulated port, followed by the separate 47 demo test')
        web.browser_trials(w,chrome,None)
    # Unmodified HTTP payload and WebSocket transport in a separate local profile.
    network=w/'loopback'
    network.mkdir()
    with loopback.local_chrome(web.Chrome,network) as chrome:
        loopback.trial(w,chrome,html)
        loopback.trial(w,chrome,html,True)
    build(w,src,True)
    old.trials(w)
    print('PASS PC only. No MCU build, flash, Wi-Fi or hardware.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--saved',action='store_true',help='require saved firmware matching the candidate')
    args=parser.parse_args()
    if not __debug__:
        raise SystemExit('Enable assertions')
    candidate=TARGET.read_bytes()
    actual=ESP.read_bytes()
    if args.saved:
        if actual!=candidate:
            raise SystemExit('Saved firmware differs from the reviewed candidate. Inspect it before continuing.')
        src=actual.decode()
    else:
        src=compose(actual.decode())
        assert candidate==src.encode(), 'Regenerate candidate with compose.py'
    with TemporaryDirectory(prefix='tmr48-') as tmp:
        check(Path(tmp),src)
    assert actual==ESP.read_bytes() and candidate==TARGET.read_bytes()


if __name__=='__main__':
    main()
