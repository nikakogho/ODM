"""Compare observed ANSUR II dimension spans. No participant data saved."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen


REVISION = "da756f4cf2561eb049459232f5fe376f214f8c0a"
MIRROR = f"https://raw.githubusercontent.com/senihberkay/US-Army-ANSUR-II/{REVISION}"
FILES = {
    "FEMALE": (1986, "ed7e800aa97a4d42f8286b988be2fe1883a2e789588169db959864b707d1757a"),
    "MALE": (4082, "0547aea0170e5293de519389981135e75803f02e6d40c77ace740decc0caac64"),
}
FIELDS = ("waistbacklength", "biacromialbreadth", "chestcircumference",
          "waistcircumference", "hipbreadth")


def read_file(raw, expected_n, digest):
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("ANSUR II file changed. Review before updating the digest.")
    records = csv.DictReader(io.StringIO(raw.decode("latin-1")))
    rows = [{key: int(row[key]) for key in ("weightkg", *FIELDS)} for row in records]
    if len(rows) != expected_n or any(min(row.values()) <= 0 for row in rows):
        raise ValueError("Unexpected row count or measurement")
    return rows


def describe(rows):
    ranges = {}
    for field in FIELDS:
        values = [r[field] for r in rows]
        ranges[field] = [min(values), max(values)]
    return {"n": len(rows), "ranges_mm": ranges,
            "span_mm": {k: hi - lo for k, (lo, hi) in ranges.items()}}


def split(rows, field):
    values = sorted(r[field] for r in rows)
    # Nearest-rank percentiles. Include all ties in both groups at the boundary.
    lo, hi = (values[(p * len(values) - 1) // 100] for p in (40, 60))
    groups = [describe([r for r in rows if r[field] <= hi]),
              describe([r for r in rows if r[field] >= lo])]
    return {
        "overlap_mm": [lo, hi],
        "overlap_n": sum(lo <= v <= hi for v in values),
        "groups": groups,
        "largest_span_mm": {k: max(g["span_mm"][k] for g in groups) for k in FIELDS},
    }


def study(records):
    # weightkg is measured in tenths of a kilogram. Ignore self-reported Weightlbs.
    rows = [r for r in records if 600 <= r["weightkg"] <= 1200]
    return {
        "scope": "Observed US Army body dimensions only. Fit and donning unverified.",
        "source_n": len(records), "sample_n": len(rows), "mass_kg": [60, 120],
        "endpoint_counts": {str(m): sum(r["weightkg"] == 10*m for r in rows)
                            for m in (60, 120)},
        "same_mass": {"kg": 70, **describe([r for r in rows if r["weightkg"] == 700])},
        "one_size": describe(rows),
        "two_sizes": {k: split(rows, k) for k in ("waistbacklength", "waistcircumference")},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write aggregate JSON instead of stdout")
    args = parser.parse_args()
    records, sources = [], []
    for label, (n, digest) in FILES.items():
        url = f"{MIRROR}/ANSUR%20II%20{label}%20Public.csv"
        with urlopen(url, timeout=30) as response:
            records.extend(read_file(response.read(), n, digest))
        sources.append({"url": url, "sha256": digest, "n": n})
    result = {**study(records), "sources": sources}
    content = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8", newline="\n")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
