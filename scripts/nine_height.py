"""Check the vertical centreline exclusion independently on each waist estimate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_column_report as report

c = report.column
OUTPUT = 'project/nine-height.json'


def sources():
    pin = report.sources()
    c.require(pin == c.read(report.OUTPUT)['sources'], 'Changed column inputs')
    return {**pin, **{k: sha256((c.ROOT / k).read_bytes()).hexdigest()
                      for k in ('scripts/nine_height.py', report.OUTPUT)}}


def check():
    pin = sources()
    c.CACHE.mkdir(exist_ok=True, parents=True)
    times, _, _, _, poses = c.run.first.batches.frames()
    old = c.run.evaluate(poses)[0]
    p = 'short'
    previous = c.read(report.OUTPUT)['spans']['firstPaired'][p]
    offsets = (0, len(times))
    picks = [i for i in range(len(times)) if any(any(old[p,n][i+off].values())
             for n in c.GRIDS for off in offsets)]
    channels = []
    for n in c.GRIDS:
        intervals = []
        for j, off in enumerate(offsets):
            frames = [poses[i+off] for i in picks]
            result = c.batch(dict(id=p, n=n, reference=False, frames=frames), c.sources())
            for i, row in zip(picks, result['rows'], strict=True):
                c.require(row[0] == old[p,n][i+off], 'Changed control alongside bound')
            spans = result['spans'][1]
            intervals.extend(spans)
            c.require(spans and spans[-1][1] == 353.4, 'Top of drawing no longer excluded')
            channels.append(dict(grid=n, waistIndex=j, forbidden=spans,
                                 separationUpperMm=spans[-1][0]-85))
        lo, hi = sorted(intervals)[0]
        for a, b in sorted(intervals)[1:]:
            c.require(a <= hi, 'Gap in combined coverage')
            hi = max(hi, b)
        c.require([[lo,hi]] == previous[str(n)][1], 'Changed pooled exclusion')
    bound = max(r['separationUpperMm'] for r in channels)
    c.require(pin == sources(), 'Changed inputs')
    return dict(sources=pin, shape=p, group='firstPaired', times=len(picks),
                channels=channels, boundMm=bound, requiredMm=150,
                excluded=bound < 150, staggered=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = json.dumps(check(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(result+'\n')
