"""Keep the 91 direction and 87 speed/legacy oracles, including host-side cap checks."""
from pathlib import Path
import inspect
from tempfile import TemporaryDirectory
from unittest.mock import patch

from candidate96 import OUT, base, sources, LOG91
import check91
import check77


def regression(src):
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        with TemporaryDirectory() as work, patch.object(check91, 'OUT', out):
            w = Path(work)
            page = base.prev.build(w, src)
            check91.instrument(w)
            results = []
            for pair in check91.PAIRS:
                for at in (860,920,980,1040,1100):
                    for chunk in (64,9):
                        results.append(check91.run(w, pair, 'normal', 'PASS', chunk, at))
                for group, result in ((check91.INVALID,'IDLE'), (check91.PRE+check91.MID,'ABORTED'),
                                      (check91.UNCONFIRMED,'UNCONFIRMED')):
                    for name in group:
                        results.append(check91.run(w, pair, name, result))
            base.test.table(out, 'cases', results)
            with TemporaryDirectory() as profile, base.c.verify.web.Chrome(Path(profile)) as browser:
                browser.resize(980,900)
                rows = []
                for pair in check91.PAIRS:
                    for name in ('normal','keyup','space','blur','changed_view','changed_sign','stop_tel_lost'):
                        phase = {'normal':'PASS', 'stop_tel_lost':'UNCONFIRMED'}.get(name, 'ABORTED')
                        rows.append(check91.run(w,pair,name,phase,browser=browser,page=page))
                base.test.table(out, 'browser', rows)
        summary = []
        for name in ('cases.csv','browser.csv'):
            assert (out/name).read_bytes() == (LOG91/name).read_bytes(), name
            summary.append(dict(run=91, table=name, identical_rows=len((out/name).read_text().splitlines())-1))
        print("Existing four directions unchanged", summary, flush=True)
    # Only the heading changed in the original offline Chrome assertions.
    scope = vars(check77).copy()
    exec(check91.edit(inspect.getsource(check77.regression),'SENSOR-LINK 77','SENSOR-LINK 96'),scope)
    with TemporaryDirectory() as tmp, patch.object(base.old,'regression',scope['regression']):
        out = Path(tmp)
        base.regression(src,out)
        for path in sorted(out.glob('*.csv')):
            assert path.read_bytes() == (base.OUT/'installed'/path.name).read_bytes(), path
            summary.append(dict(run=87,table=path.name,identical_rows=len(path.read_text().splitlines())-1))
    assert sum(row['identical_rows'] for row in summary) == 228 + 28 + 715
    base.test.table(OUT,'regression',summary)
    print("91 and 87 CSV tables byte-identical", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    OUT.mkdir(exist_ok=True, parents=True)
    regression(sources())
