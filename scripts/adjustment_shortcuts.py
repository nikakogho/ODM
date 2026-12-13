"""Frequency shortcuts for synthetic labels. Persist only aggregate counts."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from scripts.adjustment_study import label
from scripts.fit_study import FILES, MIRROR, read_file


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "work/adjustment-shortcuts-v1/protocol.json"
PLAN = json.loads(PROTOCOL.read_text(encoding="utf-8"))
GRID = next(c for c in json.loads((ROOT / "project/adjustment.json").read_text(
    encoding="utf-8"))["comparisons"] if c["levels"] == 9)
BOUNDS = GRID["intervals_mm"]
FOLDS = PLAN["folds"]
LABELS = {f"{x}{y}" for x in "ABCDEFGHI" for y in range(1, 10)}


def pair(values, bounds):
    if any(not lo <= v <= hi for v, (lo, hi) in zip(values, bounds)):
        return None
    waist, back = (label(v, lo, hi, 9) for v, (lo, hi) in zip(values, bounds))
    return chr(65 + waist) + str(back + 1)


def split(name, rows):
    indices = [i for i, row in enumerate(rows) if 600 <= row["weightkg"] <= 1200]
    indices.sort(key=lambda i: hashlib.sha256(
        f"odm-shortcuts-v1:{name}:{i}".encode("ascii")).digest())
    return [indices[i::FOLDS] for i in range(FOLDS)]


def histogram(records, bounds):
    return Counter(p for r in records if (p := pair(r, bounds)) is not None)


def aggregates(folds):
    result = []
    for i, test in enumerate(folds):
        train = [row for j, fold in enumerate(folds) if j != i for row in fold]
        bounds = [[min(axis), max(axis)] for axis in zip(*train)]
        changed = sum(p != pair(r, BOUNDS) for r in test
                      if (p := pair(r, bounds)) is not None)
        local = histogram(test, bounds)
        result.append(dict(frozenTest=histogram(test, BOUNDS), trainBoundsMm=bounds,
                           localTrain=histogram(train, bounds), localTest=local,
                           changed=changed, outside=len(test)-sum(local.values())))
    return result


def ranked(hist):
    return sorted(hist, key=lambda p: (-hist[p], p[1], p[0]))


def evaluate(folds, outside=0, changed=0):
    n_test = [sum(test.values()) for _, test in folds]
    n = sum(n_test)
    rankings = [(ranked(train), ranked(test), test) for train, test in folds]

    def row(k):
        hits, overlap, hindsight = [], [], 0
        for train_rank, test_rank, test in rankings:
            chosen = train_rank[:k]
            hits.append(sum(test.get(p, 0) for p in chosen))
            overlap.append(len(set(chosen).intersection(test_rank[:k])))
            hindsight += sum(test[p] for p in test_rank[:k])
        h = sum(hits)
        return dict(k=k, hits=h, selections=2*n-h, meanSelections=round((2*n-h)/n, 6),
                    presetMisses=n-h, foldHits=hits, foldOverlap=overlap,
                    hindsightHits=hindsight)

    scan = [row(k) for k in range(82)]
    thresholds = []
    for target in PLAN["thresholdsPercent"]:
        first = next((r for r in scan if r["hits"]*100 >= n*target), None)
        thresholds.append(dict(percent=target, k=first["k"] if first else None,
                               hits=first["hits"] if first else None))
    return dict(n=n, outside=outside, changed=changed, foldN=n_test,
                centreHits=sum(test.get("E5", 0) for _, test in folds),
                thresholds=thresholds, rows=[scan[k] for k in PLAN["shortcuts"]])


def report(data):
    if len(data) != FOLDS:
        raise ValueError("Missing fold")
    total = Counter({chr(65+x)+str(y+1): n for y, row in enumerate(GRID["counts"])
                     for x, n in enumerate(row) if n})
    pooled = Counter()
    frozen, local = [], []
    for d in data:
        for key in ("frozenTest", "localTrain", "localTest"):
            if any(p not in LABELS
                   or type(n) is not int or n <= 0 for p, n in d[key].items()):
                raise ValueError("Invalid histogram")
        test = Counter(d["frozenTest"])
        pooled.update(test)
        if (sum(d["localTrain"].values()) != sum(total.values()) - sum(test.values())
                or sum(d["localTest"].values()) + d["outside"] != sum(test.values())
                or d["outside"] < 0 or not 0 <= d["changed"] <= sum(d["localTest"].values())):
            raise ValueError("Invalid holdout partition")
        frozen.append((total-test, test))
        local.append((d["localTrain"], d["localTest"]))
    if pooled != total:
        raise ValueError("Held-out counts do not recover the fixed grid")
    return dict(scope="Exact synthetic selections only. Fixed grid uses all survey extrema.",
                protocolSha256=hashlib.sha256(PROTOCOL.read_text(encoding="utf-8").encode()).hexdigest(),
                primary=evaluate(frozen),
                sensitivity=evaluate(local, sum(d["outside"] for d in data),
                                     sum(d["changed"] for d in data)),
                exampleLabels=ranked(total)[:17], folds=data)


def collect():
    folds = [[] for _ in range(FOLDS)]
    for name, (n, digest) in FILES.items():
        with urlopen(f"{MIRROR}/ANSUR%20II%20{name}%20Public.csv", timeout=30) as resp:
            rows = read_file(resp.read(), n, digest)
        for fold, indices in zip(folds, split(name, rows)):
            fold.extend((rows[i]["waistcircumference"], rows[i]["waistbacklength"])
                        for i in indices)
    return aggregates(folds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = report(collect())
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
