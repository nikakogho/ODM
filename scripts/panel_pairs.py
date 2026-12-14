"""Recheck individual panel contacts at two body resolutions without changing the recorded sample."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from scripts import panel_motion as study


def hashes():
    paths = [Path(__file__), Path(study.__file__), study.ROOT/'project/panel-spacing.json',
             study.ROOT/'desk/panel-spacing.js', Path(__file__).with_name('panel_spacing.js')]
    return {p.relative_to(study.ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths}


def report():
    before = hashes()
    output = study.report(Path(__file__).with_suffix('.js'))
    if before != hashes():
        raise ValueError('Changed checks')
    output['sources'].update(before)
    return output


if __name__ == '__main__':
    dest = Path(sys.argv[1])
    if dest.exists():
        raise FileExistsError('Use a fresh path')
    text = json.dumps(report(), allow_nan=False, indent=2)
    with dest.open('x', encoding='utf-8', newline='\n') as out:
        print(text, file=out)
