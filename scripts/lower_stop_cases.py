"""Rerun the unoccupied approach at the one resolved time step with a lower virtual cap."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import limited_stop as cap

ROOT,read,require,replay = cap.ROOT,cap.read,cap.require,cap.replay
LIMIT = 32.
STEP = .00025


def sources():
    old = read(cap.OUTPUT)
    require(old['sources']==cap.sources() and old['limitNm']==replay.LIMIT==40 and
            old['rows'][0]['dt']==STEP and read('project/stop-room.json')['examples'][0]['serviceNm']==LIMIT,
            'Changed comparison')
    return {**cap.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                              for k in ['scripts/lower_stop_cases.py',cap.OUTPUT,'project/stop-room.json']}}


def generate(original,folder):
    identity = sources()
    folder.mkdir()
    with patch.object(replay,'LIMIT',LIMIT):
        replay.run((original,folder,False))
    require(identity==sources(),'Changed intervention or inputs')
    with (folder/'experiment.json').open('x',encoding='utf8') as f:
        json.dump(dict(limitNm=LIMIT,dt=STEP,sources=identity),f,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('original','folder'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
