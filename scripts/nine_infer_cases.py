"""Replay both 22-second estimates with the same approach as the revised return."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_infer as inv

ref,s,b,require = inv.ref,inv.s,inv.b,inv.require
cases = ref.cases


def sources():
    control = b.read(ref.OUTPUT)
    keys = [*control['sources'],ref.OUTPUT,'scripts/nine_infer.py','scripts/nine_infer_cases.py']
    pin = {k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in keys}
    require(all(pin[k]==v for k,v in control['sources'].items()),'Changed reference sources')
    return pin


def execute(job):
    folder,dt,method,setup = job
    step = cases.r.floor.advance
    solve = s.solve
    observed = {}
    tick = 0
    def capture(ctx,m,q,v,paid,speed,h,mu):
        nonlocal tick
        out,forces = step(ctx,m,q,v,paid,speed,h,mu)
        if tick==round(12/dt)+1+round(22/dt):
            observed.update(paidMm=1000*paid,loadN=forces['floor'],pullN=forces['pull'])
        tick += 1
        return out,forces
    def replace(m,cfg,unused_position):
        roots = inv.estimate(m,cfg,observed)[method]
        choice, = inv.feasible(roots)
        require(choice['wallN']>0,'Lost wall pressure')
        return solve(m,cfg,choice['positionM'])
    with patch.object(cases.r.floor,'advance',capture),patch.object(s,'solve',replace):
        cases.run((folder/method,dt,0,setup))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    args = parser.parse_args()
    pin = sources()
    setup = cases.transfer()
    args.folder.mkdir()
    jobs = []
    for method in inv.METHODS:
        (args.folder/method/'0').mkdir(parents=True)
        for dt in (.00025,.0005):
            jobs.append((args.folder,dt,method,setup))
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(execute,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
