"""Compare ANSUR II projections with the virtual fixture. No physical fit inference."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

from scripts.fit_study import FILES, MIRROR, read_file


ROOT = Path(__file__).resolve().parents[1]
CONFIG = "simulation/configs/contact-fixture-v1.json"
CENTRE = "work/contact-centre-v1/summary.json"
DIGESTS = {
    CONFIG: "21dc91d48c650e1fb69de20093a85b8efa2c5cc24390af2c522c5de3894bf0dc",
    CENTRE: "3e958ad403385a5234acce2e611230315b7915850d006a60575eee72ec927359",
}
WIDTH = ("chestbreadth", "waistbreadth", "hipbreadth")
DEPTH = ("chestdepth", "waistdepth", "buttockdepth")
HEIGHT = ("chestheight", "waistheightomphalion", "buttockheight")
SEATED = ("bideltoidbreadth", "forearmforearmbreadth")
FIELDS = WIDTH + DEPTH + HEIGHT + SEATED + ("span",)
# Stress cases in mm, never estimates of actual offsets, clothing or part sizes.
CASES = {
    "centered": (0, 0, 0),
    "offset": (25, 0, 0),
    "layers": (0, 10, 0),
    "combined": (25, 10, 0),
    "combined_with_intrusion": (25, 10, 20),
}


def pinned_json(path):
    raw = (ROOT / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGESTS[path]:
        raise ValueError(f"Recheck revised input {path}")
    return json.loads(raw)


def sample(raw, n, digest):
    read_file(raw, n, digest)  # Verify original survey rows and checksums.
    selected = []
    for row in csv.DictReader(io.StringIO(raw.decode("latin-1"))):
        mass = int(row["weightkg"])  # tenths of a kilogram
        if 600 <= mass <= 1200:
            values = {k: int(row[k]) for k in FIELDS}
            if min(values.values()) <= 0 or values["chestheight"] <= values["buttockheight"]:
                raise ValueError("Invalid measurement or landmark order")
            selected.append(values)
    return selected


def gaps(widths, half_spacing, offset, layer, intrusion):
    """Worst projected gap to either side, dropping all Y and Z information."""
    if min(widths) <= 0 or half_spacing <= 0 or min(layer, intrusion) < 0:
        raise ValueError("Invalid extent")
    values = [half_spacing - abs(offset) - w / 2 - layer - intrusion for w in widths]
    return dict(min_gap_mm=min(values), nonpositive_n=sum(g <= 0 for g in values))


def extrema(values):
    data = list(values)
    return [min(data), max(data)]


def analyse(rows, cfg, comparisons):
    half = {key: round(1000 * cfg[key + "_half_width_m"], 6)
            for key in ("roller", "eye", "strap")}
    lower, upper = [v * 1000 for v in cfg["roller_rows_y_m"]]
    spacing = upper - lower
    if spacing <= 0 or cfg["person_com_m"][0] != 0:
        raise ValueError("Unexpected projection frame")
    layouts = []
    for case in comparisons["by_mass"]:
        shift = spacing * case["shift_in_row_spans"]
        layouts.append(dict(equipment_kg=case["equipment_kg"],
                            rows_y_mm=[round(v + shift, 3) for v in (lower, upper)]))

    def maxima(keys):
        return [max(r[k] for k in keys) for r in rows]

    torso = maxima(WIDTH)
    depth = maxima(DEPTH)
    widths = {"torso": torso, "arm_proxy": maxima(WIDTH + SEATED), "span": maxima(("span",))}
    vertical = [r["chestheight"] - r["buttockheight"] for r in rows]
    projections = {}
    for name, values in widths.items():
        screens = {"width_mm": extrema(values)}
        for label, params in CASES.items():
            screens[label] = {key: gaps(values, h, *params) for key, h in half.items()}
        projections[name] = screens

    # Nominal ballast box in docs/contact-fixture-test-plan-2026-10-23.md.
    box_w, box_d = 300, 200
    return {
        "scope": __doc__,
        "sample_n": len(rows),
        "fixture_mm": {"half_spacing": half, "row_spacing": spacing,
                       "ballast_width": box_w, "ballast_depth": box_d},
        "layouts": layouts,
        "landmarks_mm": {key: extrema(r[key] for r in rows) for key in FIELDS},
        "chest_to_buttock_mm": extrema(vertical),
        "both_rows_within_landmark_span_possible_n": sum(v >= spacing for v in vertical),
        "ballast_box": {
            "width_exceeded_n": sum(w > box_w for w in torso),
            "depth_exceeded_n": sum(d > box_d for d in depth),
            "either_exceeded_n": sum(w > box_w or d > box_d
                                     for w, d in zip(torso, depth, strict=True)),
        },
        "assumptions_mm": {k: dict(offset=x, layer_per_side=t, inward_intrusion=b)
                           for k, (x, t, b) in CASES.items()},
        "projections": projections,
        "unresolved": ["standing relaxed arm breadth", "COM relative to landmarks",
                       "vertical and depth registration", "finite side geometry", "physical fit"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cfg, comparisons = pinned_json(CONFIG), pinned_json(CENTRE)
    rows, sources = [], []
    for name, (n, digest) in FILES.items():
        url = f"{MIRROR}/ANSUR%20II%20{name}%20Public.csv"
        with urlopen(url, timeout=30) as response:
            selected = sample(response.read(), n, digest)
        sources.append(dict(url=url, sha256=digest, included_n=len(selected)))
        rows.extend(selected)
    result = analyse(rows, cfg, comparisons)
    result.update(inputs=DIGESTS, sources=sources)
    content = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8", newline="\n")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
