"""All old and new menu pairs with an intervening stop, same host processes."""
from itertools import product
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from candidate96 import OUT, base, sources, guide
from check91 import PAIRS, edit, instrument
from reopen91 import Client


def reopen(src):
    rows = []
    with TemporaryDirectory() as tmp, patch.dict(PAIRS, {'12': (1, 1, 'KeyW')}):
        w = Path(tmp)
        base.prev.build(w, src)
        with patch.object(base.old, "compile_pair"):
            instrument(w)
        host = w/'stm.c'
        # The observer chooses a reference from the PC scenario, never from
        # a command decoded by either peer.
        s = edit(host.read_text(), '    const int right_dir = track==3 ? -dir : dir;', '''    const char *oracle = getenv("EXPECTED_96");
    int right_dir = 1, pm = 90;
    assert(oracle && strlen(oracle)==4);''')
        s = edit(s, '        usb[0]=0;', '''        usb[0]=0;
        unsigned k = step < 6020 ? 0U : 2U;
        dir = oracle[k]=='R' ? -1 : 1;
        right_dir = oracle[k+1]=='R' ? -1 : 1;
        pm = oracle[k]=='L' ? 70 : oracle[k]=='1' ? 120 : 90;''')
        s = edit(s, 'level>=-100 && level<=100', 'abs(level)<=pm')
        s = edit(s, 'abs(right)<=100 && (left || !right)', 'abs(right)<=pm && (left || !right)')
        s = edit(s, 'assert(left==90*dir && right==90*right_dir);','assert(left==pm*dir && right==pm*right_dir);')
        host.write_text(s)
        base.old.compile_pair(w)
        for a,b in product([*PAIRS,'legacy'], repeat=2):
            first, second = Client(a,860), Client(b,6260)
            with patch.dict(os.environ, {'EXPECTED_96': (a+b).replace('legacy','LL')}):
                lines = first.run(w,second)
            start = second.states[0][1]
            assert start['phase']=='READY' and 'tracks' not in start
            for i,client in enumerate((first,second)):
                last = client.states[-1][1]
                assert last['phase']=='PASS' and last['index']==2 and last['session']==i+1
                assert last.get('tracks','legacy')==client.tracks
                assert not any(last[key] for key in ('left','right','lc','rc'))
            assert sum(l.startswith('OUTPUT ') for l in lines)==4
            rows.append(dict(first=a,second=b,phase='PASS',final_pwm='0/0'))
    base.test.table(OUT,'reopen',rows)
    print('Successive selections',len(rows))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    src = sources()
    assert json.loads((OUT/'candidate_hashes.json').read_text()) == base.prev.digests(src)
    reopen(src)
    guide(src)
