"""Run the earlier active floor model with the redistributed frame and wider origins."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_hold as h, shape_return as old

b,p,require = h.b,h.p,h.require
r = old.study.replay
LIGHT = 'project/shape-return-light.json'


def sources():
    pin = h.sources()
    require(pin==b.read(h.OUTPUT)['sources'] and b.read(h.OUTPUT)['passed'],'Changed balances')
    require(old.sources()==b.read(old.OUTPUT)['sources']==b.read(LIGHT)['sources'],'Changed control')
    files = (LIGHT,old.OUTPUT,h.OUTPUT,'scripts/nine_floor_cases.py','scripts/shape_return.py',
             'scripts/second_reading.py','scripts/stance_return.py','scripts/landing_check.py',
             'scripts/shape_climb.py',old.shapes.OUTPUT)
    return {**pin,**r.sources(),**{k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in files}}


def jobs(branches):
    return [(kg,shape,dt,branch) for dt in reversed(r.timed.STEPS)
            for shape,kg in h.CORNERS for branch in branches]


def control(job):
    kg,name,dt,_ = job
    return old.run((kg,name,dt,'second'))


def verify(job,record):
    kg,name,dt,_ = job
    expected, = [t for t in b.read(LIGHT if kg==60 else old.OUTPUT)['runs']
                 if (t['profile'],t['dt'],t['method'])==(name,dt,'second')]
    require(record==expected and record['stop'] is None,'Changed return control')


def geometry(job):
    kg,name,dt,branch = job
    case, = [c for c in h.d.prepare() if (c[0],c[1].kg)==(name,kg)]
    row, = [t for t in b.read(h.OUTPUT)['rows']
            if (t['kg'],t['shape'],t['branch'],t['dt'])==(kg,name,branch,h.STEP)]
    with p.h.run.replay.inputs() as folders:
        cfg = p.h.config(folders['reference'],kg,h.STEP)
        m,tips = h.layout(case,branch,cfg)
    require(list(map(list,tips))==row['tips'] and
            [cfg['geometry'][s+'_eye_lower_local_m'] for s in ('left','right')]==row['eyes'],
            'Changed contact points')
    dx = p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0][0]-row['eyes'][0][0]
    q = list(r.drive.slip.solve(m,.3,200))[-1]
    length,pull,_ = r.drive.prior.equal.line.measure(m,q,1.,cfg['cable'],dx)
    require(max(abs(x-length) for x in row['initial']['paidM'])<1e-9 and
            max(abs(x-pull) for x in row['initial']['tensionN'])<1e-6,'Changed full-support reference')
    return cfg,m,tips,length


def experiment(job):
    kg,name,dt,branch = job
    cfg,m,tips,match = geometry(job)
    original = p.prior.hold.reference()[:3]
    feet = p.pitch.floor.shapes()[name]
    def initial(mass,profile):
        require((mass,profile)==(kg,name),'Wrong profile')
        ctx = r.floor.kernel.experiment(original,cfg,kg,feet)
        require(abs(ctx[0].i21.a5b.body.upper_mass_kg-m.upperMass)<1e-9,'Changed segment mass')
        return ctx,m,cfg,match
    with patch.object(r.climb,'initial',initial),patch.object(p,'read_tips',lambda:tips):
        up = r.climb.run((kg,name,dt))
        if up['stop'] or up['end']!=12:
            return dict(job=job,ascent=up,trip=None)
        # Supply the freshly calculated ascent to the archived prefix checks.
        def reference(key):
            require(key==old.shapes.OUTPUT,'Unexpected reference')
            return dict(runs=[up])
        with patch.object(r,'read',reference):
            trip = old.run((kg,name,dt,'second'))
    return dict(job=job,ascent=up,trip=trip)


def filename(folder,job):
    kg,name,dt,branch = job
    return folder/f'{name}-{kg}-{round(1e6*dt)}-{branch}.json'


def execute(payload):
    folder,job = payload
    data = control(job) if job[-1] is None else experiment(job)
    with filename(folder,job).open('x',encoding='utf8') as stream:
        json.dump(data,stream,allow_nan=False)
    if job[-1] is None:
        verify(job,b.read(filename(folder,job)))
        print(job,'verified',flush=True)
    else:
        record = data['trip'] or data['ascent']
        print(job,record['end'],record['stop'],record.get('pause'),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    pin = sources()
    args.folder.mkdir()
    (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
    with ProcessPoolExecutor(max_workers=8) as pool:
        for choices in ((None,),h.BRANCHES):
            list(pool.map(execute,[(args.folder,job) for job in jobs(choices)],timeout=600))
    require(pin==sources(),'Changed inputs')
