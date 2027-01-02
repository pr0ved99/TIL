"""Generate a single offline HTML report from the audited historical records."""
import json

from verify_approach import HERE, OLD, old_read, read, verify


def pack(d, r):
    tx, ty = d["target"][:2]
    # All panes use the goal as the origin. Keep in-plane distances in mm.
    route = [[round((x-tx)*1000, 1), round((y-ty)*1000, 1)] for _, _, _, x, y, _ in d["model"]]
    return [route, r["distance_mm"], r["yaw_deg"], r["output_span_ms"], r["reason"],
            bool(r["nav2_success"] and r["within"])]


def render():
    summary = verify()
    assert summary == json.loads((HERE/"summary.json").read_text())
    old = json.loads((OLD/"summary.json").read_text())
    data = {}
    for name, r in old.items():
        d = json.loads(old_read(name))
        data["old-"+name] = pack(d, dict(distance_mm=r["final_mm"], yaw_deg=r["yaw_error_deg"],
            reason=r["reason"], output_span_ms=r["output_off_ms"]-d["pwm"][1][0],
            nav2_success=r["nav2_arrived"], within=r["within_30_mm"] and r["within_yaw"]))
    for group in ("pursuit15", "pursuit45", "gain"):
        for name in summary["groups"][group]:
            data[name] = pack(json.loads(read(name)), summary["runs"][name])
    template = (HERE/"compare.html.in").read_text()
    return template.replace("__DATA__", json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    print(render(), end="")
