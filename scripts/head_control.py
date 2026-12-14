"""Retain mannequin self-intersections and compare against the earlier 13 synthetic controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import head_turn as head

JS = Path(__file__).with_suffix('.js')


def hashes():
    return {**head.hashes(), **{name: sha256((head.ROOT/name).read_bytes()).hexdigest() for name in
            ('scripts/head_control.py', 'scripts/head_control.js', 'project/head-turn.json')}}


def worker(profile, matrices):
    job = subprocess.run(['node', str(JS)], input=json.dumps(dict(profile=profile, matrices=matrices),
                         allow_nan=False), text=True, capture_output=True, check=True, timeout=360)
    return json.loads(job.stdout)


def tally(rows):
    result = dict(n=len(rows), trunk=sum(r['trunk'] for r in rows))
    for k in ('long', 'short', 'three'):
        result[k] = dict(total=sum(r[k] for r in rows), both=sum(r[k] and r['trunk'] for r in rows),
                         alone=sum(r[k] and not r['trunk'] for r in rows))
    return result


def report():
    before = hashes()
    old = json.loads((head.ROOT/'project/head-turn.json').read_bytes())['pooled']['consistent']
    _, frames = head.samples()
    matrices = [r for _, ok, r in frames if ok]
    profiles = dict(switched=head.motion.selected(),
                    examples=json.loads((head.ROOT/'project/rig-profiles.json').read_bytes())['profiles'])
    result = dict(sources=before, times=len(matrices))
    if result['times'] != old['times']:
        raise ValueError('Marker selection changed')
    with ThreadPoolExecutor(max_workers=6) as pool:
        for group, records in profiles.items():
            parts = list(pool.map(lambda p: worker(p, matrices), records))
            out = result[group] = {}
            for n in head.motion.GRIDS:
                grid = out[n] = dict(fixed=tally([p[n]['fixed'] for p in parts]))
                for mode in ('base','upper'):
                    row = grid[mode] = tally([r for p in parts for r in p[n][mode]])
                    if row['n'] != len(records)*len(matrices):
                        raise ValueError('Incomplete results')
                    if group == 'switched':
                        for key in ('long','short','three'):
                            if row[key]['total'] != old[n][key][mode]['head']:
                                raise ValueError('Head control mismatch')
    if before != hashes():
        raise ValueError('Changed inputs')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(result, indent=2, allow_nan=False), file=dest)
