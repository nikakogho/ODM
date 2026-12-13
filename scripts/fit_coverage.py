"""Count ANSUR II profiles against sizing charts. Never infer physical fit."""

import argparse
import csv
import io
import json
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from .fit_study import FILES, MIRROR, read_file
else:
    from fit_study import FILES, MIRROR, read_file


# Inclusive manufacturer ranges in mm, ordered as stature, waist, leg.
# Only stature is comparable by definition. Circumferences are sensitivity inputs.
CHARTS = {
    "avao": {
        "source": "https://www.petzl.com/GB/en/Professional/Harnesses/AVAO-European-Version",
        "sizes": {
            "0": ((1600, 1800), (650, 800), (440, 590)),
            "1": ((1650, 1850), (700, 930), (470, 620)),
            "2": ((1750, 2000), (830, 1200), (500, 650)),
        },
    },
    "tarzan": {
        "source": "https://www.singingrock.com/tarzan-economic",
        "sizes": {
            "UNI": ((1500, 2000), (600, 1300), (550, 750)),
            "S": ((1100, 1500), (600, 1000), (350, 550)),
        },
    },
}
FIELDS = ("stature", "waistcircumference", "thighcircumference")


def profiles(raw, n, digest):
    read_file(raw, n, digest)  # Verify pinned bytes, record count and original study fields.
    result = []
    for row in csv.DictReader(io.StringIO(raw.decode("latin-1"))):
        mass = int(row["weightkg"])
        if 600 <= mass <= 1200:
            values = tuple(int(row[k]) for k in FIELDS)
            if min(values) <= 0:
                raise ValueError("Invalid survey dimension")
            result.append((mass, values))
    return result


def counts(rows, sizes):
    """Count each record once, with one common size required across fields."""
    excluded = joint = mixed_only = 0
    for _, values in rows:
        checks = [tuple(lo <= x <= hi for x, (lo, hi) in zip(values, size, strict=True))
                  for size in sizes]
        excluded += not any(check[0] for check in checks)
        common = any(all(check) for check in checks)
        joint += common
        mixed_only += not common and all(any(column) for column in zip(*checks))
    return {"n": len(rows), "excluded_n": excluded, "unresolved_n": len(rows) - excluded,
            "proxy_joint_n": joint, "proxy_mixed_only_n": mixed_only}


def report(samples):
    rows = [r for group in samples.values() for r in group]
    heights = [values[0] for _, values in rows]
    result = {
        "scope": "Stature exclusions only. Proxy comparisons cannot verify fit or donning.",
        "sample_n": len(rows), "mass_kg": [60, 120],
        "stature_mm": [min(heights), max(heights)],
        "exact_fields": ["stature"],
        "unknown_chart_fields": ["waist", "leg"],
        "sensitivity_fields": list(FIELDS),
        "charts": {},
    }
    for name, chart in CHARTS.items():
        sizes = chart["sizes"]
        result["charts"][name] = {
            "source": chart["source"], "limits_mm": sizes,
            "sizes": {k: counts(rows, [v]) for k, v in sizes.items()},
            "any_size": counts(rows, sizes.values()),
            "by_source_file": {k: counts(v, sizes.values()) for k, v in samples.items()},
            "endpoints_kg": {str(m): counts([r for r in rows if r[0] == 10*m], sizes.values())
                             for m in (60, 120)},
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    samples = {}
    for label, (n, digest) in FILES.items():
        url = f"{MIRROR}/ANSUR%20II%20{label}%20Public.csv"
        with urlopen(url, timeout=30) as response:
            samples[label] = profiles(response.read(), n, digest)
    content = json.dumps(report(samples), indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8", newline="\n")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
