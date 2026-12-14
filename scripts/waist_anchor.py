"""Compare three virtual belt widths with the lower edge held still."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import panel_motion as study


def hashes():
    paths = [Path(__file__), Path(study.__file__), study.ROOT/'desk/rig-joins.js',
             study.ROOT/'project/band-joins.json', study.ROOT/'desk/waist-ring.js',
             study.ROOT/'scripts/panel_spacing.js', study.ROOT/'desk/panel-spacing.js',
             study.ROOT/'scripts/waist_ring.js', study.ROOT/'project/waist-ring.json',
             study.ROOT/'desk/waist-rims.js', study.ROOT/'scripts/waist_rims.js',
             study.ROOT/'project/waist-rims.json', study.ROOT/'desk/waist-width.js',
             study.ROOT/'desk/waist-anchor.js', study.ROOT/'scripts/waist_width.js',
             study.ROOT/'scripts/width_check.js', study.ROOT/'project/rim-grid.json']
    return {p.relative_to(study.ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}


def report():
    js = Path(__file__).with_suffix('.js')
    before = hashes()
    viewer = json.loads(subprocess.run(['node', str(js), 'viewer'], capture_output=True,
                                       text=True, timeout=90, check=True).stdout)
    result = study.report(js)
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
