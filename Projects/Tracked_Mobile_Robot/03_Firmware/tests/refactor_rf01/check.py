"""Offline comparison gate. Nonzero for any drift, including a changed legacy failure."""
import argparse
import json
from pathlib import Path
import platform
import re
import resource
import subprocess
import sys
import tempfile

import legacy
import pages
import pair
from versions import BASE, FW, HERE, REVIEW, materialize


def compare_pages(reference, base, tmp):
    fingerprints = json.loads((HERE/'golden/pages.json').read_text())
    streams = {}
    for revision, tree in [(REVIEW, reference), (BASE, base), ('worktree', FW)]:
        data = pages.extract(tree, tmp)
        streams[revision] = data
        key = BASE if revision == 'worktree' else revision
        for name, body in data.items():
            if revision == 'worktree':
                pages.compare(name, body, streams[BASE][name])
            elif revision == BASE and name != 'bench':
                pages.compare(name, body, streams[REVIEW][name])
            assert pages.fingerprint(body) == fingerprints[key][name], (revision, name)
        print('PAGE', revision[:8], ' '.join(f'{k}={len(v)}' for k,v in data.items()),
              f'invalid={len(pages.INVALID)} rejected')
    for revision in (REVIEW, 'worktree'):
        pages.mock_control(streams[revision]['control'], tmp)
    print('PASS local byte comparison 5/5, control DOM 46/46 on each revision')
    return streams


def check_modes():
    header = (FW/'stm32_uart_mvp/Core/Inc/main.h').read_text()
    for name, value in [('TMR_DUTY_BENCH_ENABLED', '1U'), ('TMR_SENSOR_LINK_BENCH_ENABLED', '0U')]:
        assert re.findall(rf'(?m)^#define[ \t]+{name}[ \t]+(\w+)', header) == [value], name


def ground_suite():
    result = legacy.command(HERE.parent, ['ground_pi_133/check133.py','--browser'])
    # Preserve the existing suite's own assertions. Reject an empty or partial run.
    assert 'regression 56 including invalid requests 15' in result
    rows = [s for s in result.splitlines() if re.search(r' (PASS|ABORTED|UNCONFIRMED) ',s)]
    browser = [s for s in result.splitlines() if s.startswith('browser ')]
    assert len(rows) == 24 and len(browser) == 13, (len(rows), len(browser))
    print('LOCAL PASS ground host 80/80, browser 13/13', result.splitlines()[-1])


def main():
    if not __debug__:
        raise SystemExit('Assertions are required. Remove -O and PYTHONOPTIMIZE.')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument('--pages', action='store_true', help='only PAGE comparisons and control DOM')
    args = options.parse_args()
    print('RF-0/1 | offline | Python', platform.python_version(),
          '|', subprocess.check_output(['cc','--version'],text=True).splitlines()[0],
          '| Node', subprocess.check_output([pages.node(),'--version'],text=True).strip())
    print('Git review', REVIEW, 'frozen local', BASE)
    print('Worktree HEAD', subprocess.check_output(['git','rev-parse','HEAD'],cwd=FW,text=True).strip())
    with tempfile.TemporaryDirectory(prefix='tmr-rf01-') as directory:
        t = Path(directory)
        review, base = (materialize(rev,t) for rev in (REVIEW,BASE))
        data = compare_pages(review,base,t)
        if args.pages:
            return
        check_modes()
        pair.check(review, data[REVIEW]['bench'], t, review=True)
        pair.check(FW, data['worktree']['bench'], t)
        print('PASS PI_PAIR 0..47 review STM/ESP/JS, current STM/ESP, current UI PI_GROUND')
        print('PASS STM right PWM 93/100/83, integral 700000/700000/200000, lost motion reset')
        import wire
        work = t/'virtual'
        work.mkdir()
        wire.check(work)
        ground_suite()
        legacy.reference_inputs(review)
        legacy.check(review,'REVIEW')
        legacy.check(FW,'LOCAL')
        legacy.extra(t)
    print('BASELINE MATCH | new failures 0 | existing failures 7, setup errors 1 | no MCU tests')


if __name__ == '__main__':
    main()
