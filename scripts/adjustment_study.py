"""Compare attainable pairs of synthetic size labels. No hardware dimensions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.request import urlopen

from scripts.fit_study import FILES, MIRROR, read_file


def label(value, lo, hi, levels):
    """Nearest evenly spaced level. Midpoints go up."""
    if levels < 2 or not lo <= value <= hi or hi <= lo:
        raise ValueError("Invalid scale or observation")
    return (2 * (value - lo) * (levels - 1) + hi - lo) // (2 * (hi - lo))


def best_path(matrix):
    """Maximum weight nondecreasing chain, returned as (x, y) coordinates."""
    height, width = len(matrix), len(matrix[0])
    if any(len(row) != width or min(row) < 0 for row in matrix):
        raise ValueError("Expected rectangular nonnegative counts")
    dp = {}
    for y, row in enumerate(matrix):
        for x, n in enumerate(row):
            candidates = [(x-1, y), (x, y-1)]
            total, path = max((dp[c] for c in candidates if c in dp),
                              key=lambda t: t[0], default=(0, []))
            dp[x, y] = (total + n, path + [(x, y)])
    return dp[width-1, height-1]


def presets(matrix, capacity):
    """Unrestricted labels, with a deterministic row-first tiebreak."""
    ranked = sorted((-n, y, x) for y, row in enumerate(matrix)
                    for x, n in enumerate(row) if n)
    return [(x, y) for _, y, x in ranked[:capacity]]


def analyse(records, levels):
    waist = [r['waistcircumference'] for r in records]
    back = [r['waistbacklength'] for r in records]
    bounds = [(min(v), max(v)) for v in (waist, back)]
    pairs = [(label(w, *bounds[0], levels), label(b, *bounds[1], levels))
             for w, b in zip(waist, back)]
    matrix = [[0] * levels for _ in range(levels)]
    for x, y in pairs:
        matrix[y][x] += 1
    linked, path = best_path(matrix)
    free = presets(matrix, len(path))
    used = sum(n > 0 for row in matrix for n in row)
    diagonal = sum(row[i] for i, row in enumerate(matrix))
    result = dict(levels=levels, linked=linked, diagonal=diagonal,
                  distinct_pairs=used, linked_path=path, counts=matrix,
                  presets=free, preset_n=sum(matrix[y][x] for x, y in free),
                  intervals_mm=bounds)
    # Allow slack in the label space, without inventing acceptable physical errors.
    for slack in (1, 2):
        result[f'within_{slack}'] = sum(any(max(abs(x-a), abs(y-b)) <= slack
                                           for a, b in path) for x, y in pairs)
    return result


def compare(rows):
    records = [r for r in rows if 600 <= r['weightkg'] <= 1200]
    return dict(n=len(records), axes=['waistcircumference', 'waistbacklength'],
                scope='Two independent survey labels only. No fit or equipment rating.',
                comparisons=[analyse(records, n) for n in (5, 9, 17)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for name, (count, digest) in FILES.items():
        url = f'{MIRROR}/ANSUR%20II%20{name}%20Public.csv'
        with urlopen(url, timeout=30) as resp:
            rows.extend(read_file(resp.read(), count, digest))
    report = compare(rows)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    for row in report['comparisons']:
        print({k: v for k, v in row.items() if k not in ('linked_path', 'counts', 'presets')})


if __name__ == '__main__':
    main()
