"""Generate a standalone comparison with the last feedback and the final body pose."""
import json
from verify_heading import HERE, read, verify

runs = []
for name, result in verify().items():
    d = json.loads(read(name))
    def point(pos):
        return [round(1000*(a-b), 2) for a, b in zip(pos, d["target"][:2])]
    path = []
    for row in d["model"]:
        p = point(row[3:5])
        if not path or path[-1] != p:
            path.append(p)
    runs.append(dict(result, path=path, estimate=point(d["navigation"][-1][1:3])))
html = (HERE/"compare.html.in").read_text()
print(html.replace("/*DATA*/", json.dumps(runs, separators=(",", ":"))), end="")
