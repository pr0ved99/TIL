"""Render verified paths and stop timing as a standalone interactive chart."""
import json
from verify_motion import HERE, NAMES, audit, read, settings

settings()
records = []
labels = ["기존 60 cm", "실측 출발점", "방향 보정", "가중치 4 ①", "가중치 4 ②", "가중치 4 ③", "중간 취소", "스캔 유실"]
for name, label in zip(NAMES, labels, strict=True):
    data = read(name)
    stats = audit(name, data)
    line = []
    for _, _, _, x, y, _ in data["model"]:
        point = [round(x*1000, 2), round(y*1000, 2)]
        if not line or line[-1] != point:
            line.append(point)
    records.append(dict(label=label, line=line, **stats))
target = [1000*v for v in data["target"][:2]]
page = (HERE/"compare.html.in").read_text()
print(page.replace("/*RECORDS*/", json.dumps(records, ensure_ascii=False))
      .replace("/*TARGET*/", json.dumps(target)), end="")
