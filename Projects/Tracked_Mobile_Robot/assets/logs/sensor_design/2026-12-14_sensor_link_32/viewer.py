"""Package only aggregate results and seven local scan intervals for offline viewing."""
from pathlib import Path
import csv
import json

p=Path(__file__).resolve().parent
report=json.loads((p/'metrics.json').read_text())
compare=json.loads((p/'comparison.json').read_text())
with (p/'pwm.csv').open() as f:
    flat={r['mode']:int(r['flat_ms']) for r in csv.DictReader(f) if r['pwm']=='50'}
with (p/'curve_counts.csv').open() as f:
    rows=list(csv.DictReader(f))
curves={k:[[int(r['ms']),int(r['delta_count'])] for r in rows if r['mode']==k] for k in ('WA','WD')}
data=dict(curves=curves,modes=report['modes'],incident=report['incident'],flat=flat,**compare)
template=(p/'viewer.html.in').read_text()
assert template.count('__DATA__')==1
(p/'compare.html').write_text(template.replace('__DATA__',json.dumps(data,allow_nan=False)))
