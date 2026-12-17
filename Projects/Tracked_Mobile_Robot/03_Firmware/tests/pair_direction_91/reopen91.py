"""Exercise independent pair directions across a new page, without restarting either peer."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from check91 import base, PAIRS, OUT, sources, edit, instrument


class Client(base.legacy.Client):
    def __init__(self, tracks, at):
        self.tracks=tracks
        sign=1 if tracks=='legacy' else PAIRS[tracks][0]
        super().__init__(base.legacy.Case('fixed',sign*70,at))

    def message(self,t,x):
        msg=super().message(t,x)
        if self.tracks=='legacy':
            return msg
        if msg.startswith('BV,SELECT,'):
            return msg.split(',m=')[0].replace('BV,SELECT,','BV,PAIR1,')+',tracks='+self.tracks
        if msg.startswith('BV,HOLD,'):
            return msg+',tracks='+self.tracks
        return msg


def check():
    modes=[*PAIRS,'legacy']
    rows=[]
    with TemporaryDirectory() as tmp:
        w=Path(tmp)
        base.prev.build(w,sources())
        instrument(w)
        host=w/'stm.c'
        # Inject the independent oracle through test-side process arguments.
        # The test does not consult requested GPIO levels to set encoder direction.
        s=edit(host.read_text(),'    const int right_dir = track==3 ? -dir : dir;', '''    const char *oracle = getenv("TMR_91_EXPECTED");
    int right_dir = 1, pm = 90;
    assert(oracle && strlen(oracle)==4);''')
        s=edit(s,'        usb[0]=0;', '''        usb[0]=0;
        unsigned k = step < 6020 ? 0 : 2;
        dir=oracle[k]=='R' ? -1 : 1;
        right_dir=oracle[k+1]=='R' ? -1 : 1;
        pm=oracle[k]=='L' ? 70 : 90;''')
        s=edit(s, 'assert(left==90*dir && right==90*right_dir);','assert(left==pm*dir && right==pm*right_dir);')
        host.write_text(s)
        base.old.compile_pair(w)
        import os
        from unittest.mock import patch
        for a,b in product(modes,repeat=2):
            one,two=Client(a,860),Client(b,6260)
            with patch.dict(os.environ,{'TMR_91_EXPECTED':(a+b).replace('legacy','LL')}):
                lines=one.run(w,two)
            assert two.states[0][1]['phase']=='READY' and 'tracks' not in two.states[0][1]
            for i,client in enumerate((one,two)):
                last=client.states[-1][1]
                assert last['phase']=='PASS' and last['index']==2 and last['session']==i+1
                assert last.get('tracks','legacy')==client.tracks
                assert not any(last[key] for key in ('left','right','lc','rc'))
            assert len([l for l in lines if l.startswith('OUTPUT ')])==4
            rows.append(dict(first=a,second=b,phase='PASS',final_pwm='0/0'))
    base.test.table(OUT,'reopen',rows)
    print('Successive selections',len(rows))


if __name__=='__main__':
    check()
