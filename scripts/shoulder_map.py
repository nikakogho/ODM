"""Map the direct-rim shoulder intersections on the fixed clock and paired wrist assumptions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import hand_replay, panel_motion as study


def hashes(script, extra):
    paths = [Path(__file__), Path(hand_replay.__file__), Path(study.__file__),
             Path(__file__).with_suffix('.js'), *[study.ROOT/name for name in (
                 'desk/waist-rims.js', 'scripts/rig_arms.js', 'desk/hand.js',
                 'project/rig-bands.json', 'project/waist-width.json',
                 'project/wrist-replay.json', 'project/combined.json', *extra)]]
    return {**study.hashes(script), **{p.relative_to(study.ROOT).as_posix():
                                      sha256(p.read_bytes()).hexdigest() for p in paths}}


def report(script, extra=()):
    before = hashes(script, extra)
    viewer = json.loads(subprocess.run(['node', str(script), 'viewer'], capture_output=True,
                                       text=True, timeout=90, check=True).stdout)
    schedule, poses = hand_replay.replay.sample()
    frames = [(r['clip'], r['group'], r['pose'], r['arms']) for r in hand_replay.inputs() if r.get('scheduled')]
    if len(frames) != 662 or [r[:3] for r in frames] != poses:
        raise ValueError('Changed clock or pose')
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = list(pool.map(lambda i: study.worker(script, index=i, frames=frames), range(13)))
    result = study.worker(script, parts=parts)
    if before != hashes(script, extra):
        raise ValueError('Sources changed during audit')
    return dict(sources=before, schedule=schedule, viewer=viewer, **result)


def run(script, extra=()):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    payload = json.dumps(report(script, extra), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(payload, file=dest)


if __name__ == '__main__':
    run(Path(__file__).with_suffix('.js'))
