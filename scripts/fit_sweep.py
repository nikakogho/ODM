"""Check every eligible survey drawing in memory. Persist only paired aggregates."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import fit_forms

ROOT = fit_forms.ROOT
PROTOCOL = ROOT/'work/fit-sweep-v1/protocol.json'
PLAN = json.loads(PROTOCOL.read_bytes())


def manifest():
    pinned = {**PLAN['inputs'], **{k: v for k, v in fit_forms.PLAN['sources'].items() if k != 'revision'}}
    paths = [*pinned, 'scripts/fit_intersections.js', 'scripts/fit_sweep.py', 'scripts/fit_sweep.js',
             'project/fit-forms.json', PROTOCOL.relative_to(ROOT).as_posix()]
    files = {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
    for p, digest in pinned.items():
        if files[p] != digest:
            raise ValueError('Source changed: '+p)
    return files


def worker(batch):
    proc = subprocess.run(['node', 'scripts/fit_sweep.js'], input=json.dumps(batch, allow_nan=False),
                          text=True, cwd=ROOT, stdout=subprocess.PIPE, check=True)
    result = json.loads(proc.stdout)
    validate(result, len(batch))
    return result


def add(total, values):
    for key, v in values.items():
        if isinstance(v, dict):
            add(total.setdefault(key, {}), v)
        elif type(v) is int and v >= 0:
            total[key] = total.get(key, 0)+v
        else:
            raise ValueError('Expected nonnegative aggregate counts only')


def validate(data, expected):
    n, valid, pairs = data['n'], data['valid'], data['paired']
    errors = data['errors']
    if not (n == expected == valid+data['errorCases']+sum(data['invalid'].values())
            and max(errors.values()) <= data['errorCases'] <= sum(errors.values())
            and sum(pairs.values()) == valid):
        raise ValueError('Invalid paired totals')
    for mode in PLAN['variants']:
        m = data[mode]
        if not (m['contact'] == pairs['both']+pairs[mode+'Only'] == valid-m['clear']
                and m['pairs'] >= m['contact']
                and all(max(m[k].values(), default=0) <= m['contact'] <= sum(m[k].values())
                        for k in ['byGroup','byPart','byKind'])):
            raise ValueError('Inconsistent mode counts')


def report(workers):
    sources = manifest()
    grid = fit_forms.source_grid()
    rows = fit_forms.survey()
    cells = fit_forms.group(rows, grid)
    if len(cells) != grid['distinct_pairs'] or len(rows) != 5428:
        raise ValueError('Changed grid')
    aggregate = {}
    print(f'Verified {len(rows)} rows in {len(cells)} cells. Starting {workers} workers.', flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        batches = [rows[i::workers] for i in range(workers)]
        for counts in pool.map(worker,batches):
            add(aggregate, counts)
            print('Paired audit processed', aggregate['n'], flush=True)
    validate(aggregate,len(rows))
    if manifest() != sources:
        raise ValueError('Source changed while processing')
    return dict(scope=PLAN['limits'], hashes=sources, ratio=PLAN['ratio'], gridCells=len(cells),
                surveySha256={k:v[1] for k,v in fit_forms.fit_study.FILES.items()}, **aggregate)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, choices=range(1,7), default=6)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output path required')
    result = report(args.workers)
    with args.output.open('x', encoding='utf-8', newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
    print(result['paired'])
