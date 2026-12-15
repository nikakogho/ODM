"""Carry the verified wide-frame ascent through a return, with all four load histories."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_rise as n
from scripts import return_cases as trip

run,b,require = n.run,n.b,n.require


def sources():
    pin = n.sources()
    rise = b.read(n.OUTPUT)
    require(rise['sources']==pin and rise['passed'],'Changed pilot ascents')
    files = (n.OUTPUT,'scripts/nine_trip_cases.py','scripts/return_cases.py',
             'simulation/scripts/run_e04_campaign.py')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in files}}


def stem(folder,row,dt):
    return folder/f"{n.mode(row)}-{row['kg']}-{round(dt*1e6)}"


def execute(job):
    folder,row,dt = job
    path = stem(*job)
    log = {}
    original,split = run.run,run.wide.split
    loads = np.empty((5*round(28/dt)+10,4),dtype=float)
    count = 0
    def observe(scene,kin,tips):
        nonlocal count
        wall,forces,error = split(scene,kin,tips)
        loads[count] = forces
        count += 1
        return wall,forces,error
    def extend(args):
        # The preparation runs unchanged. Extend only the mission supervisor.
        step = trip.supervisor(run.Shared._step,log)
        with patch.object(run.Shared,'_step',step),patch.object(run.wide,'split',observe):
            return original(args)
    with patch.object(run,'run',extend):
        n.execute(job)
    with path.with_suffix('.npz').open('xb') as stream:
        np.savez_compressed(stream,loads=loads[:count])
    paths = [path.with_suffix(s) for s in ('.npz','.json')]
    log['digests'] = [sha256(p.read_bytes()).hexdigest() for p in paths]
    with path.with_suffix('.trip').open('x',encoding='utf8') as stream:
        json.dump(log,stream,allow_nan=False)
    print(path.name,count,log.get('completed'),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    pin = sources()
    args.folder.mkdir()
    (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
    jobs = [(args.folder,row,dt) for row in n.selection() for dt in run.PLAN['steps']]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        list(pool.map(execute,jobs,timeout=600))
    require(pin==sources(),'Changed simulation code')
