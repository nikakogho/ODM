"""Width-only comparison of two identical, aligned thigh drawings. Aggregates only."""

import argparse
import csv
import io
import json
import math
from pathlib import Path
from statistics import median
from urllib.request import urlopen

from scripts import body_sizes, fit_study


ROOT = Path(__file__).resolve().parents[1]
RATIOS = (1.0, 1.1, 1.2, 1.3)
VERTICES = 4096


def survey():
    cases = []
    for source, (n, digest) in fit_study.FILES.items():
        url = f"{fit_study.MIRROR}/ANSUR%20II%20{source}%20Public.csv"
        with urlopen(url, timeout=30) as response:
            raw = response.read()
        fit_study.read_file(raw, n, digest)
        for r in csv.DictReader(io.StringIO(raw.decode("latin-1"))):
            if 600 <= int(r["weightkg"]) <= 1200:
                case = dict(stature=int(r["stature"]), waist=int(r["waistcircumference"]),
                            thigh=int(r["thighcircumference"]), torso=int(r["waistbacklength"]),
                            hipWidth=int(r["hipbreadth"]))
                if min(case.values()) <= 0:
                    raise ValueError("Invalid survey measurement")
                cases.append(case)
    return cases


def profiles(rows, expected):
    """Recreate the exact middle-height subgroups and verify every prior median."""
    band = body_sizes.slice_by
    middle = band(rows, "stature", 40, 60)
    groups = {"middle": middle}
    for size, lo, hi in (("smaller", 0, 25), ("larger", 75, 100)):
        waist = band(middle, "waist", lo, hi)
        groups[size + "-shorter"] = band(waist, "torso", 0, 25)
        groups[size + "-longer"] = band(waist, "torso", 75, 100)
        groups[size + "-thigh"] = band(band(middle, "waist", 40, 60), "thigh", lo, hi)
    previous = body_sizes.profiles(rows)
    if previous != expected or list(groups) != [p["id"] for p in previous]:
        raise ValueError("Changed body-size profiles")
    result = []
    for p in previous:
        group = groups[p["id"]]
        if len(group) != p["n"] or any(median(r[k] for r in group) != p[k]
                                       for k in body_sizes.FIELDS):
            raise ValueError("Profile membership check failed")
        result.append(dict(**p, hipWidth=median(r["hipWidth"] for r in group)))
    return result


def perimeter_factors(ratio):
    """Perimeter for width 1, with inner and outer polygon bounds under affine scaling."""
    if not math.isfinite(ratio) or ratio <= 0:
        raise ValueError("Depth ratio must be positive and finite")
    step = math.pi / VERTICES
    # Midpoint quadrature of |d/dt (cos(t), ratio*sin(t))/2| over four quadrants.
    angles = ((2 * i + 1) * step for i in range(VERTICES // 4))
    total = math.fsum(math.hypot(math.sin(t), ratio * math.cos(t)) for t in angles)
    smooth = math.pi if ratio == 1 else 4 * step * total
    return 4 * math.sin(step) * total, smooth, 4 * math.tan(step) * total


def signed_excess(row, factor):
    return 2 * row["thigh"] / factor - row["hipWidth"]


def compare(rows, ratio):
    lower, factor, upper = perimeter_factors(ratio)
    values = [signed_excess(r, factor) for r in rows]
    # A larger perimeter per unit width implies a smaller inferred width.
    ambiguous = sum(signed_excess(r, upper) <= 0 < signed_excess(r, lower) for r in rows)
    if ambiguous:
        raise ValueError("Polygon bounds do not determine every comparison")
    excess = sum(v > 0 for v in values)
    return dict(ratio=ratio, perimeter_per_width=factor, excess_n=excess,
                within_n=len(rows)-excess, median_excess_mm=median(values),
                p95_excess_mm=body_sizes.percentile(values, 95), worst_excess_mm=max(values),
                ambiguous_n=ambiguous)


def report(rows):
    previous = json.loads((ROOT / "project/body-sizes.json").read_bytes())
    if (len(rows) != previous["sample_n"] or len(rows) != 5428
            or previous["survey_revision"] != fit_study.REVISION):
        raise ValueError("Changed survey sample")
    for k, limits in previous["ranges_mm"].items():
        if [min(r[k] for r in rows), max(r[k] for r in rows)] != limits:
            raise ValueError("Changed survey range")
    return dict(scope="Two mirrored 2D drawings at equal depth. No anatomical or fit claim.",
                sample_n=len(rows), mass_kg=[60, 120], survey_revision=fit_study.REVISION,
                bound_vertices=VERTICES, profiles=profiles(rows, previous["profiles"]),
                comparisons=[compare(rows, ratio) for ratio in RATIOS])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    content = json.dumps(report(survey()), indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8", newline="\n")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
