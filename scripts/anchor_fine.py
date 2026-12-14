"""Refine the virtual lower-edge comparison and verify its common controls."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import waist_anchor as anchor


def hashes():
    paths = [Path(__file__), Path(anchor.__file__), Path(anchor.__file__).with_suffix('.js')]
    return {**anchor.hashes(), **{p.relative_to(anchor.study.ROOT).as_posix():
                                 sha256(p.read_bytes()).hexdigest() for p in paths}}


def report():
    js = Path(__file__).with_suffix('.js')
    before = hashes()
    viewer = json.loads(subprocess.run(['node', str(js), 'viewer'], capture_output=True,
                                       text=True, timeout=90, check=True).stdout)
    result = anchor.study.report(js)
    if before != hashes():
        raise ValueError('Sources changed during audit')
    result['sources'].update(before)
    result['viewer'] = viewer
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    payload = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(payload, file=dest)
