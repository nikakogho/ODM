"""Compare abstract label groupings on paired measurements. Aggregate output only."""

import argparse
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
from statistics import median
from urllib.request import urlopen

from scripts import adjustment_study, fit_coverage, fit_study


AXES = ("waist", "thigh", "torso")
FIELDS = ("stature", *AXES)
LEVELS = 9
# Zero-based axes that must share one label. Height is imposed separately.
LINKS = {"height": (), "common": (0, 1, 2), "waistThigh": (0, 1),
         "waistTorso": (0, 2), "thighTorso": (1, 2), "independent": ()}


def survey():
    cases = []
    for source, (n, digest) in fit_study.FILES.items():
        with urlopen(f"{fit_study.MIRROR}/ANSUR%20II%20{source}%20Public.csv", timeout=30) as response:
            raw = response.read()
        records = fit_study.read_file(raw, n, digest)
        paired = [r for r in records if 600 <= r["weightkg"] <= 1200]
        # Both readers preserve CSV order, measured mass in tenths of a kilogram.
        for r, (mass, (h, w, t)) in zip(paired, fit_coverage.profiles(raw, n, digest), strict=True):
            if (mass, w) != (r["weightkg"], r["waistcircumference"]):
                raise ValueError("Inconsistent row pairing")
            cases.append(dict(mass=mass, stature=h, waist=w, thigh=t, torso=r["waistbacklength"]))
    if len(cases) != 5428:
        raise ValueError("Changed eligible count")
    return cases


def percentile(values, p):
    data = sorted(values)
    return data[(len(data) * p - 1) // 100]


def slice_by(rows, field, low, high):
    values = [r[field] for r in rows]
    lo = percentile(values, low) if low else min(values)
    hi = percentile(values, high)
    return [r for r in rows if lo <= r[field] <= hi]


def profiles(rows):
    middle = slice_by(rows, "stature", 40, 60)
    examples = []

    def add(group, key, label):
        if len(group) < 30:
            raise ValueError("Too few records for an aggregate profile")
        examples.append(dict(id=key, label=label, n=len(group),
                             **{k: median(r[k] for r in group) for k in FIELDS}))

    add(middle, "middle", "Middle height")
    waist = slice_by(middle, "waist", 40, 60)
    for lo, hi, size in ((0, 25, "smaller"), (75, 100, "larger")):
        group = slice_by(middle, "waist", lo, hi)
        for bottom, top, back in ((0, 25, "shorter"), (75, 100, "longer")):
            add(slice_by(group, "torso", bottom, top), f"{size}-{back}",
                f"{size.capitalize()} waist, {back} back")
        add(slice_by(waist, "thigh", lo, hi), f"{size}-thigh",
            f"Middle waist, {size} thigh")
    return examples


def assignment(height, target, strategy):
    """Minimise maximum label error within each linked set. Midpoint ties go up."""
    linked = LINKS[strategy]
    if strategy == "height":
        return (height,) * 3
    if not linked:
        return target
    values = [target[i] for i in linked]
    centre = (min(values) + max(values) + 1) // 2
    return tuple(centre if i in linked else v for i, v in enumerate(target))


def metrics(errors):
    return dict(mean_error=round(sum(errors) / len(errors), 5),
                p95_error=percentile(errors, 95), worst_error=max(errors))


def score(rows, labels, strategy, details):
    errors = []
    residuals = [[] for _ in AXES]
    groups = [defaultdict(list) for _ in AXES]
    for row, levels in zip(rows, labels, strict=True):
        target = levels[1:]
        chosen = assignment(levels[0], target, strategy)
        per_axis = [abs(t - s) for t, s in zip(target, chosen, strict=True)]
        errors.append(max(per_axis))
        if details:
            for i, name in enumerate(AXES):
                residuals[i].append(per_axis[i])
                groups[i][chosen[i]].append(row[name])
    result = dict(exact_n=errors.count(0), within_one_n=sum(e <= 1 for e in errors),
                  **metrics(errors))
    if details:
        result["axes"] = {name: dict(**metrics(residuals[i]),
                                    max_span_mm=max(max(v) - min(v) for v in groups[i].values()))
                          for i, name in enumerate(AXES)}
    return result


def controls(rows, labels, levels):
    """Two optimistic, in-sample ceilings for exact matches, even with more stops."""
    by_height = defaultdict(Counter)
    count = Counter()
    for r, (_, w, t, b) in zip(rows, labels, strict=True):
        by_height[r["stature"]][w, t, b] += 1
        count[w, t, b] += 1
    # A coordinatewise nondecreasing chain can always be extended to a path
    # of unit steps from (0,0,0) to the far corner without losing matches.
    scores = {}
    for w, t, b in product(range(levels), repeat=3):
        scores[w, t, b] = count[w, t, b] + max(scores.get((w-1, t, b), 0),
                                               scores.get((w, t-1, b), 0),
                                               scores.get((w, t, b-1), 0))
    return dict(unique_heights=len(by_height), distinct_triples=len(count),
                height_lookup_exact_n=sum(max(c.values()) for c in by_height.values()),
                increasing_stops=3 * (levels - 1) + 1,
                increasing_exact_n=scores[(levels - 1,) * 3])


def compare(rows, ranges, levels, details=False):
    labels = [tuple(adjustment_study.label(r[k], *ranges[k], levels) for k in FIELDS)
              for r in rows]
    result = dict(levels=levels, strategies={k: score(rows, labels, k, details) for k in LINKS},
                  controls=controls(rows, labels, levels))
    if details:
        tails = {}
        paired = [dict(**r, labels=lab) for r, lab in zip(rows, labels, strict=True)]
        for field in ("stature", "mass"):
            for lo, hi, end in ((0, 5, "low"), (95, 100, "high")):
                selected = slice_by(paired, field, lo, hi)
                targets = [r["labels"] for r in selected]
                tails[f"{field}_{end}"] = dict(n=len(selected), strategies={
                    k: score(selected, targets, k, False) for k in LINKS})
        result["tails"] = tails
    return result


def report(rows):
    ranges = {k: [min(r[k] for r in rows), max(r[k] for r in rows)] for k in FIELDS}
    return dict(scope="Survey labels only. No physical adjustment, dimensions or fit inferred.",
                survey_revision=fit_study.REVISION, sample_n=len(rows), mass_kg=[60, 120],
                ranges_mm=ranges, profiles=profiles(rows),
                **compare(rows, ranges, LEVELS, details=True),
                sensitivity=[compare(rows, ranges, n) for n in (5, 17)])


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
