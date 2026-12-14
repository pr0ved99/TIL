"""Package the saved examples and stop timing in an offline teaching page."""
import csv
import json
from pathlib import Path
from bridge import SPACING_MM

HERE=Path(__file__).resolve().parent
results=HERE/'results'
metrics=json.loads((results/'metrics.json').read_text())
examples=[]
for case in ('arrival','phase30','phase22'):
    with (results/case/'conversion.csv').open() as f:
        rows=list(csv.DictReader(f))
    row=max(rows,key=lambda r:abs(int(r['w_mradps'])))
    examples.append([case,int(row['vx_mmps']),int(row['w_mradps'])])
data=dict(spacing=SPACING_MM,examples=examples,sweep=json.loads((results/'sweep.json').read_text()),
          totals=metrics['total'],faults=metrics['faults'])
(HERE/'compare.html').write_text((HERE/'viewer.html.in').read_text().replace('__DATA__',json.dumps(data)))
