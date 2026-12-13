"""Compare every nonempty size subset by published stature alone."""

import argparse
from itertools import combinations
import json
from pathlib import Path
from urllib.request import urlopen

from scripts import fit_coverage, fit_study


GUARD_MM = 10
AVAO = fit_coverage.CHARTS["avao"]
CHARTS = {
    "avao": {
        "name": "Petzl AVAO European Version",
        "source": AVAO["source"],
        "limits_mm": {size: limits[0] for size, limits in AVAO["sizes"].items()},
    },
    "expert": {
        "name": "Singing Rock EXPERT 3D STANDARD W0078DR/DB",
        "source": ("https://es.singingrock.com/data/downloads/katalogove_listy/"
                   "kl_w0078d_expert_3d_standard_en.pdf"),
        "limits_mm": {"S": (1500, 1700), "M/L": (1600, 1800), "XL": (1750, 2050)},
    },
}


def survey_heights():
    heights = []
    for label, (n, digest) in fit_study.FILES.items():
        url = f"{fit_study.MIRROR}/ANSUR%20II%20{label}%20Public.csv"
        with urlopen(url, timeout=30) as source:
            profiles = fit_coverage.profiles(source.read(), n, digest)
        heights.extend(values[0] for _, values in profiles)
    if len(heights) != 5428:
        raise ValueError("Unexpected eligible ANSUR II count")
    return heights


def compare(heights, sizes, limits):
    intervals = [limits[s] for s in sizes]
    lower = min(lo for lo, hi in intervals)
    upper = max(hi for lo, hi in intervals)
    below = above = gaps = guarded = 0
    for h in heights:
        if h < lower:
            below += 1
        elif h > upper:
            above += 1
        elif not any(lo <= h <= hi for lo, hi in intervals):
            gaps += 1
        if not any(lo + GUARD_MM <= h <= hi - GUARD_MM for lo, hi in intervals):
            guarded += 1
    outside = below + above + gaps
    return {"k": len(sizes), "sizes": list(sizes),
            "excluded_n": outside, "unresolved_n": len(heights) - outside,
            "below_n": below, "above_n": above, "gap_n": gaps,
            "guard_excluded_n": guarded}


def rank(heights, limits):
    subsets, best = [], {}
    for k in range(1, len(limits) + 1):
        group = [compare(heights, sizes, limits) for sizes in combinations(limits, k)]
        subsets.extend(group)
        fewest = min(row["excluded_n"] for row in group)
        best[str(k)] = {
            "excluded_n": fewest, "unresolved_n": len(heights) - fewest,
            "subsets": [row["sizes"] for row in group if row["excluded_n"] == fewest],
        }
    return {"subsets": subsets, "best": best}


def report(heights):
    return {
        "scope": "Height exclusions only. A height inside any selected interval leaves fit unresolved.",
        "survey_revision": fit_study.REVISION,
        "sample_n": len(heights), "mass_kg": [60, 120],
        "stature_mm": [min(heights), max(heights)],
        "guard_inward_mm": GUARD_MM,
        "charts": {key: {**chart, **rank(heights, chart["limits_mm"])}
                   for key, chart in CHARTS.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    content = json.dumps(report(survey_heights()), indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8", newline="\n")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
