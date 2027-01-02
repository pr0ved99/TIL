"""Apply the operator correction once and compare with the saved stationary reference."""
import json
import math
from reference import HERE, compare, references, require


def report():
    ref = references()
    require(ref == json.loads((HERE/"references.json").read_text()), "reference changed")
    raw = json.loads((HERE/"measured.json").read_text())
    m = {**raw["source_mm"], **raw["user_correction_mm"]}
    require(set(m) == set("ABCD"), "unknown measurement")
    out = compare(ref, rear_mm=m["A"], left_mm=m["B"], left_tip_mm=m["C"], right_tip_mm=m["D"])
    half_length = ((61-14)*9.64/2 + 14*9.64/math.pi)/2
    out["axis_to_rear_tips_mm"] = m["A"] - (m["C"]+m["D"])/2
    out["model_axis_to_rear_tips_mm"] = round(half_length + ref["laser_offset_mm"][0], 1)
    return out


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2))
