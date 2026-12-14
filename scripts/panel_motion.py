"""Run paired virtual panel diagnostics on the verified sample clock and release aggregates only."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess

from scripts import band_replay as replay

ROOT = replay.ROOT


def hashes(script):
    paths = [Path(__file__), script, Path(replay.__file__), replay.JS, ROOT/'project/band-replay.json']
    result = replay.sources()
    for name, digest in json.loads(paths[-1].read_bytes())['sources'].items():
        if sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Changed replay source')
    if script.stem != 'panel_motion':
        paths += [Path(__file__).with_suffix('.js'), ROOT/'project/panel-motion.json']
    for path in paths:
        result[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return result


def worker(script, **payload):
    task = subprocess.run(['node', str(script)], text=True, input=json.dumps(payload, allow_nan=False),
                          capture_output=True, timeout=240)
    if task.returncode:
        raise ValueError(task.stderr[:500])
    return json.loads(task.stdout)


def report(script):
    before = hashes(script)
    schedule, frames = replay.sampler.sample()
    prior = json.loads((ROOT/'project/band-replay.json').read_bytes())
    if len(frames) != 662 or prior['schedule'] != schedule:
        raise ValueError('Unexpected sample grid')
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = list(pool.map(lambda i: worker(script, index=i, frames=frames), range(13)))
    result = worker(script, parts=parts)
    if before != hashes(script):
        raise ValueError('Changed sources during replay')
    return dict(sources=before, schedule=schedule, **result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--study', choices=('panel_motion', 'panel_spacing'), default='panel_motion')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    payload = json.dumps(report(Path(__file__).with_name(args.study+'.js')), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(payload, file=dest)
