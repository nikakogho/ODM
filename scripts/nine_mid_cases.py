"""Apply the tall matched return to 90 kg, keeping the original wall criterion."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_tall_cases as tall

ROOT,read,require,static = tall.ROOT,tall.read,tall.require,tall.static
KG = 90
STEPS = tall.STEPS


def sources():
    return {**tall.sources(),'scripts/nine_mid_cases.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def admit():
    return patch.object(static,'MASSES',(*static.MASSES,KG))


def run(job):
    with admit():
        tall.run(job)


def generate(folder):
    pin = sources()
    folder.mkdir()
    with admit():
        ref = static.row((KG,'revised'))
    (folder/'static.json').write_text(json.dumps(ref,allow_nan=False),encoding='utf8')
    if not ref['stop']:
        raw = folder/str(KG)
        raw.mkdir()
        with ProcessPoolExecutor(max_workers=2) as pool:
            list(pool.map(run,[(raw,KG,dt,ref) for dt in sorted(STEPS)],timeout=1200))
    require(pin==sources(),'Inputs changed')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
