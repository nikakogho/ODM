"""Replay the previous short model's relative final request on two other virtual layouts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_infer_return as ref

b,require,prior = ref.b,ref.require,ref.ref
f,r = prior.cases.f,prior.cases.r
STEPS = (.0005,.00025)


def sources():
    pin = ref.sources()
    require(pin==b.read(ref.OUTPUT)['sources'],'Changed returns')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (ref.OUTPUT,'scripts/nine_same_request.py')}}


def delta_mm(dt):
    # A reference curve from an archived trial, fixed before each new replay.
    pair, = [p for p in b.read(prior.bias.recovery.OUTPUT)['pairs'] if p['variant']=='earlier']
    old, = [x for x in pair['runs'] if x['dt']==dt]
    match = b.read(prior.OUTPUT)['calibration']['oldMatchM']
    return old['observation']['estimateMm']-1000*match


def execute(job):
    folder,name,setup,dt,delta = job
    early = name=='revised'
    key = (120,'short',dt,1.9 if early else 0.)
    old = r.climb.schedule
    def finish(curve,t,match,first,second):
        require(t>22 and match==setup[3],'Unexpected reference')
        return curve(t,match,match+delta*.001)
    def outward(t,start,match):
        return old(t+.5 if early and 1.<t<2.5 else t,start,match)
    def both(t,start,match):
        if t<=12:
            return outward(t,start,match)
        length,rate = old(max(0.,23.-t),start,match)
        return length,-rate
    with patch.object(f.old.second,'corrected',finish),patch.object(r.climb,'schedule',outward), \
         patch.object(r,'schedule',both),patch.object(f,'geometry',lambda k:setup):
        result = f.experiment(key)
    trip = result['trip']
    require(trip and trip['prefixChecked']==481,'Missing earlier approach')
    trip['method'] = 'same-relative-request'
    trip['unusedEstimates'] = trip.pop('samples')
    result.update(deltaMm=delta,matchM=setup[3],layout=name)
    with f.filename(folder/name,key).open('x',encoding='utf8') as stream:
        json.dump(result,stream,allow_nan=False)
    print(name,dt,trip['stop'],trip['end'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    args = parser.parse_args()
    pin = sources()
    args.folder.mkdir()
    jobs = []
    for name,setup in [('original',f.geometry((120,'short',.0005,0.))),
                       ('revised',prior.cases.transfer())]:
        (args.folder/name).mkdir()
        for dt in STEPS:
            jobs.append((args.folder,name,setup,dt,delta_mm(dt)))
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(execute,jobs,timeout=600))
    require(sources()==pin,'Changed sources')
    (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
