"""Exhaustively compare the PC predictor with the saved STM mapper on the host."""
import ctypes as ct
import json
from pathlib import Path
import subprocess
import tempfile
from bridge import mapped, incompatible, SPACING_MM
from native import STM, HERE


class Pair(ct.Structure):
    _fields_=[('left',ct.c_int16),('right',ct.c_int16)]


def run():
    counts=dict(pairs=0,opposite=0,one_track_zero=0,both_zero_nonzero_input=0)
    with tempfile.TemporaryDirectory(prefix='tmr31-mix-') as tmp:
        lib=Path(tmp)/'mix.so'
        subprocess.run(['/usr/bin/cc','-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC',
                        '-I',STM/'Inc',STM/'Src/drive_command_mapper.c','-o',lib],check=True)
        fn=ct.CDLL(str(lib)).drive_command_map
        fn.argtypes=[ct.c_int32,ct.c_int32,ct.c_uint16,ct.POINTER(Pair)]
        fn.restype=ct.c_bool
        result=Pair()
        for v in range(-100,101):
            for w in range(-390,391):
                assert fn(v,w,200 if not v and w else 150,ct.byref(result))
                pwm=(result.left,result.right)
                assert mapped(v,w)==pwm
                # Independent integer cross-check avoids a sign change near zero.
                ideal=(2000*v-SPACING_MM*w,2000*v+SPACING_MM*w)
                opposite=any(x*y<0 for x,y in zip(ideal,pwm))
                assert incompatible(v,w)==opposite
                counts['pairs']+=1
                counts['opposite']+=int(opposite)
                counts['one_track_zero']+=int((result.left==0)!=(result.right==0))
                counts['both_zero_nonzero_input']+=int(pwm==(0,0) and (v,w)!=(0,0))
    return counts


if __name__=='__main__':
    assert __debug__
    result=run()
    print(result)
    (HERE/'results').mkdir(exist_ok=True)
    (HERE/'results/sweep.json').write_text(json.dumps(result,indent=2)+'\n')
