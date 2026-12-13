"""Compare exact measured waist axes with one family of similar ellipses."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from scripts.body_envelope import sample
from scripts.fit_study import FILES, MIRROR


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "work/waist-shape-v1/protocol.json"


def interval(points, error):
    """Intersect the allowed q ranges independently at a given error."""
    lower = max((d-error)/(w+d) for w, d in points)
    upper = min((d+error)/(w+d) for w, d in points)
    return max(lower, 0), min(upper, 1)


def minimax(points):
    """Exact two-record lower bound, tightened until every residual is inside it."""
    width, depth = points[0]
    q = Fraction(depth, width + depth)
    best = -1
    while True:
        a, b = q.numerator, q.denominator
        residuals = [(d*b-(w+d)*a, d, w+d) for w, d in points]
        _, d1, s1 = max(residuals)
        _, d2, s2 = min(residuals)
        q = Fraction(d1+d2, s1+s2)
        bound = Fraction(d1*s2-d2*s1, s1+s2)
        # At the new q these two observations have opposite residuals.
        # Moving either way increases one. Replacing either by a worse
        # residual strictly raises the pair bound, and there are finite pairs.
        if bound <= best:
            raise ArithmeticError("Failed to tighten the lower bound")
        best = bound
        lo, hi = interval(points, bound)
        if lo <= q <= hi:
            if not lo == hi == q:
                raise ArithmeticError("No unique boundary intersection")
            return q, bound


def weighted_median(points):
    weights = sorted((Fraction(d, w+d), w+d) for w, d in points)
    total = sum(weight for _, weight in weights)
    cumulative = 0
    for q, weight in weights:
        cumulative += weight
        if 2*cumulative >= total:
            return q
    raise ValueError("Empty sample")


def score(points, q):
    errors = sorted(abs(d-(w+d)*q) for w, d in points)
    n = len(errors)
    def mm(value):
        return round(float(value), 6)
    return dict(ratio=round(float(q/(1-q)), 10),
                meanMm=mm(sum(errors)/n), medianMm=mm(errors[(n-1)//2]),
                p95Mm=mm(errors[(95*n-1)//100]), maximumMm=mm(errors[-1]))


def compare(points):
    if not points or any(type(x) is not int or x <= 0 for pair in points for x in pair):
        raise ValueError("Positive integer millimetres required")
    q, bound = minimax(points)
    optimum = score(points, q)
    if optimum["maximumMm"] != round(float(bound), 6):
        raise ArithmeticError("Worst error did not match pair certificate")
    return dict(n=len(points), minimax=optimum, meanOptimal=score(points, weighted_median(points)),
                independent=dict(ratio=None, meanMm=0, medianMm=0, p95Mm=0, maximumMm=0),
                verified=dict(pairBoundMm=optimum["maximumMm"], uniqueRatioAtBound=True))


def run():
    points, sources = [], []
    for name, (count, digest) in FILES.items():
        url = f"{MIRROR}/ANSUR%20II%20{name}%20Public.csv"
        with urlopen(url, timeout=30) as response:
            rows = sample(response.read(), count, digest)
        points.extend((r["waistbreadth"], r["waistdepth"]) for r in rows)
        sources.append(dict(url=url, sha256=digest, included_n=len(rows)))
    if len(points) != 5428:
        raise ValueError("Unexpected survey selection")
    return dict(scope="Full-axis synthetic reconstruction on the same sample. No contour or fit inference.",
                protocolSha256=hashlib.sha256(PROTOCOL.read_text(encoding="utf-8").encode()).hexdigest(),
                sources=sources, **compare(points))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = run()
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(data, indent=2, allow_nan=False) + "\n")
