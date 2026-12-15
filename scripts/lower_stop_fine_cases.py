"""One half-step check at 32 Nm using the original fine interruption time and watchdog."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import lower_stop as lower

run,read,require,ROOT = lower.run,lower.read,lower.require,lower.ROOT


def sources():
    d = read(lower.OUTPUT)
    require(d['sources']==lower.sources() and d['intervention']['passed'] and
            run.cap.loss.extra.PLAN['dt']==run.STEP/2,'Review first grid')
    return {**lower.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [lower.OUTPUT,'scripts/lower_stop_fine_cases.py']}}


def generate(original,folder):
    identity = sources()
    folder.mkdir()
    with patch.object(run.replay,'LIMIT',run.LIMIT):
        run.replay.run((original,folder,True))
    require(identity==sources(),'Changed inputs')
    with (folder/'experiment.json').open('x',encoding='utf8') as f:
        json.dump(dict(limitNm=run.LIMIT,dt=run.STEP/2,sources=identity),f,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('original','folder'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
