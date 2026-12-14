"""Count distinct timestamps and test contour sensitivity within the remaining left-thigh cases."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import belt_between as study

JS = Path(__file__).with_suffix('.js')


def hashes():
    files = ['project/belt-between.json', 'scripts/belt_residual.js', 'scripts/belt_residual.py']
    return {**study.hashes(), **{name: sha256((study.ROOT/name).read_bytes()).hexdigest() for name in files}}


def report():
    before = hashes()
    prior = json.loads((study.ROOT/'project/belt-between.json').read_bytes())

    def left(group):
        return group['28']['curve']['pairs'].get('L thigh', 0)
    clips = [name for name, row in prior['byClip'].items() if left(row)]
    builds = [name for name, row in prior['byBuild'].items() if left(row)]
    if len(clips) != 1 or not builds:
        raise ValueError('Review changed residual scope')
    _, extra = study.between.samples()
    frames = [(t, q) for c, t, q in extra if c in clips]

    def run(key):
        task = subprocess.run(['node', str(JS)], text=True, input=json.dumps(dict(id=key, frames=frames)),
                              capture_output=True, timeout=180, check=True)
        rows = json.loads(task.stdout)
        if len(rows) != left(prior['byBuild'][key]):
            raise ValueError('Residual count changed')
        return rows

    with ThreadPoolExecutor(max_workers=4) as pool:
        groups = list(pool.map(run, builds))
    cases = [r for group in groups for r in group]
    times = {r['time'] for r in cases}
    if len(cases) != prior['between']['curveAgreement']['bothThigh'] or before != hashes():
        raise ValueError('Changed cases or sources')
    return dict(sources=before, clip=clips[0], builds=len(builds), n=len(cases), distinctTimes=len(times),
                consecutiveRuns=sum(t-1 not in times for t in times),
                grids={n: {k: sum(row[n][k] for row in cases) for k in cases[0][n]} for n in ('28','56','84')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh destination')
    output = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(output, indent=2, allow_nan=False), file=dest)
