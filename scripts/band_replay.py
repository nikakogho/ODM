"""Check frozen standing choices against the original two-clip sample clock."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from scripts import rig_replay as sampler

ROOT = sampler.ROOT
JS = Path(__file__).with_suffix('.js')


def sources():
    saved = json.loads((ROOT/'project/band-settings.json').read_bytes())
    paths = [Path(__file__), JS, ROOT/'project/band-settings.json']
    hashes = {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}
    for name, expected in saved['sources'].items():
        if sha256((ROOT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('Changed panel model')
    return {**hashes, **sampler.sources()}


def worker(**payload):
    run = subprocess.run(['node', str(JS)], text=True, input=json.dumps(payload, allow_nan=False),
                         capture_output=True, timeout=180, check=True)
    return json.loads(run.stdout)


def report():
    hashes = sources()
    schedule, frames = sampler.sample()
    if len(frames) != 662:
        raise ValueError('Unexpected sample count')
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = list(pool.map(lambda i: worker(index=i, frames=frames), range(13)))
    result = worker(parts=parts)
    if hashes != sources():
        raise ValueError('Changed inputs during collection')
    return dict(scope=__doc__, sources=hashes, schedule=schedule, **result)


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if dest.exists():
        raise FileExistsError('Use a fresh path')
    payload = json.dumps(report(), allow_nan=False, indent=2)
    with dest.open('x', encoding='utf-8', newline='\n') as output:
        print(payload, file=output)
