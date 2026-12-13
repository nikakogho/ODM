"""Paired upper and lower survey dimensions for a virtual comparison. Aggregates only."""

import argparse
import csv
from fractions import Fraction
import io
import json
from pathlib import Path
from statistics import median
from urllib.request import urlopen

from scripts import body_sizes, fit_forms, fit_study


PROJECT = Path(__file__).resolve().parents[1] / "project"
MM = ("stature", "waist", "thigh", "torso", "hipWidth", "hipDepth", "chestWidth",
      "chestDepth", "waistWidth", "waistDepth", "shoulderWidth", "chestHeight", "shoulderHeight")
MASS_BAND = (790, 810)  # tenths of a kilogram


def measure(raw):
    row = fit_forms.measure(raw)
    row.update(stature=int(raw["stature"]), waist=row["waistCircumference"],
               thigh=int(raw["thighcircumference"]), torso=row["backLength"],
               hipDepth=int(raw["buttockdepth"]), mass=int(raw["weightkg"]))
    if min(row.values()) <= 0:
        raise ValueError("Nonpositive dimension")
    row["proportion"] = Fraction(row["chestWidth"], row["hipWidth"])
    return row


def survey():
    rows = []
    for label, (n, digest) in fit_study.FILES.items():
        url = f"{fit_study.MIRROR}/ANSUR%20II%20{label}%20Public.csv"
        with urlopen(url, timeout=30) as source:
            raw = source.read()
        fit_study.read_file(raw, n, digest)
        rows.extend(measure(r) for r in csv.DictReader(io.StringIO(raw.decode("latin-1")))
                    if 600 <= int(r["weightkg"]) <= 1200)
    return rows


def profile(group, key, label):
    if len(group) < 30:
        raise ValueError("Small group: " + key)
    return dict(id=key, label=label, n=len(group),
                massKg=median(r["mass"] for r in group) / 10,
                **{k: median(r[k] for r in group) for k in MM})


def original_profiles(rows, expected):
    band = body_sizes.slice_by
    middle = band(rows, "stature", 40, 60)
    waist = band(middle, "waist", 40, 60)
    groups = {"middle": middle}
    for size, lo, hi in (("smaller", 0, 25), ("larger", 75, 100)):
        outer = band(middle, "waist", lo, hi)
        groups[size + "-shorter"] = band(outer, "torso", 0, 25)
        groups[size + "-longer"] = band(outer, "torso", 75, 100)
        groups[size + "-thigh"] = band(waist, "thigh", lo, hi)
    prior = body_sizes.profiles(rows)
    if [p["id"] for p in prior] != list(groups) or len(expected) != len(prior):
        raise ValueError("Changed subgroup labels")
    result = [profile(groups[p["id"]], p["id"], p["label"]) for p in prior]
    for current, old in zip(result, expected, strict=True):
        if {k: current[k] for k in old} != old:
            raise ValueError("Changed body section medians")
    return result


def contrasts(rows):
    sample = [r for r in rows if MASS_BAND[0] <= r["mass"] <= MASS_BAND[1]]
    if not sample:
        raise ValueError("Empty comparison band")
    low = body_sizes.slice_by(sample, "proportion", 0, 25)
    high = body_sizes.slice_by(sample, "proportion", 75, 100)
    if max(r["proportion"] for r in low) >= min(r["proportion"] for r in high):
        raise ValueError("Quartiles overlap")
    hips = profile(low, "hip-broad", "Broader hips relative to chest")
    chest = profile(high, "chest-broad", "Broader chest relative to hips")
    if not (hips["hipWidth"] > chest["hipWidth"] and hips["chestWidth"] < chest["chestWidth"]):
        raise ValueError("Expected median contrast absent")
    return [hips, chest], len(sample)


def report(rows):
    prior = json.loads((PROJECT / "body-sections.json").read_bytes())
    if prior["survey_revision"] != fit_study.REVISION or prior["sample_n"] != len(rows):
        raise ValueError("Changed survey")
    fit_forms.group(rows, fit_forms.source_grid())  # All 81 paired counts must agree.
    result = original_profiles(rows, prior["profiles"])
    for field, bottom, top in (("stature", "short", "tall"), ("mass", "light", "heavy")):
        for lo, hi, key, name in ((0, 5, bottom, "Lower"), (95, 100, top, "Upper")):
            group = body_sizes.slice_by(rows, field, lo, hi)
            result.append(profile(group, key, f"{name} 5% by {field}"))
    pair, n = contrasts(rows)
    return dict(scope="Synthetic subgroup medians only. No body contour or fit inference.",
                survey_revision=fit_study.REVISION, sample_n=len(rows), mass_kg=[60, 120],
                units="Millimetres except massKg in kilograms",
                hipDepth="Standing buttockdepth proxy", contrast_band_kg=[v / 10 for v in MASS_BAND],
                contrast_band_n=n, profiles=result + pair)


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
