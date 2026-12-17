"""Apply the prior host clock boundary case to BOTH fixed-duty plans."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from check_plan import Fixed90, Client, legacy, outputs

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent / '2026-12-17_sensor_link_73'))
from pc_timing import setup, table


class DutyCase(legacy.Case):
    @property
    def fixed(self):
        return True


if __name__=='__main__':
    results = []
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        setup(work)
        for pm, cls in [(70,Client),(90,Fixed90)]:
            for name, phase in [('steady','PASS'), ('ack_boundary','ABORTED')]:
                client = cls(DutyCase(name, pm, chunk=9, phase=phase))
                lines = client.run(work)
                end = client.states[-1][1]
                a,p = [int(line.split('t_ms=')[1]) for line in lines
                       if 'type=DUTY_START,' in line or 'DUTY_POINT,' in line and ',i=1,' in line]
                on,off = outputs(lines)
                assert on[1:] == (pm,pm) and off[1:] == (0,0)
                assert end['phase'] == phase and end['fresh']
                assert all(end[k]==0 for k in ('left','right','lc','rc'))
                assert (p-a, end['index'], end['reason']) == (
                    (400,2,'') if name=='steady' else (399,0,'point_mismatch'))
                results.append(dict(pm=pm, case=name, ack=a, point=p, gap=p-a,
                                    simulated_output_ms=off[0]-on[0],phase=phase,
                                    index=end['index'],reason=end['reason']))
    table(HERE,'pc_timing',results)
