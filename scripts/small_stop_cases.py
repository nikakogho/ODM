"""Replay a hypothetical 16 Nm ceiling in the unchanged unoccupied model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import lower_stop_cases as prior

LIMIT = 16.


def sources():
    pin = prior.sources()
    prior.require(prior.LIMIT==32 and prior.STEP==.00025, 'Prior control changed')
    return {**pin,'scripts/small_stop_cases.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def generate(original,folder):
    pin = sources()
    folder.mkdir()
    with patch.object(prior.replay,'LIMIT',LIMIT):
        prior.replay.run((original,folder,False))
    prior.require(sources()==pin,'Changed source files')
    with (folder/'experiment.json').open('x',encoding='utf8') as stream:
        json.dump(dict(limitNm=LIMIT,dt=prior.STEP,sources=pin),stream,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('original','folder'):
        parser.add_argument('--'+key,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
