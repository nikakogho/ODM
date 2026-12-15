"""Compare 22-second predictions on the same moving approach as the exact reading."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_observe as survey

cases,b,ref,require = survey.cases,survey.b,survey.ref,survey.require
OUTPUT = 'project/nine-infer-return.json'


def sources():
    pin = survey.sources()
    require(pin==b.read(survey.OUTPUT)['sources'],'Stale force comparison')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (survey.OUTPUT,'scripts/nine_infer_return.py')}}


def compare(folder,baseline,item,control,m,cfg):
    dt = item['dt']
    job = (120,'short',dt,1.9)
    exact, = [x for x in control['rows'] if x['biasMm']==0]
    path = cases.cases.f.filename(baseline/'revised'/'0',job)
    require(sha256(path.read_bytes()).hexdigest()==exact['rawHash'],'Wrong baseline replay')
    zero = b.read(path)
    predictions = {}
    for k in cases.inv.METHODS:
        path = cases.cases.f.filename(folder/k/'0',job)
        data = b.read(path)
        prediction, = cases.inv.feasible(item['roots'][k])
        target = cases.s.select(cases.s.solve(m,cfg,prediction['positionM'],.005))
        require(abs(target['paidMm']-data['observed']['estimateMm'])<1e-7,'Prediction mismatch')
        motion = ref.describe(data,zero,job)
        require(motion['prefixHash']==exact['motion']['prefixHash'],'Changed approach')
        predictions[k] = dict(rawHash=sha256(path.read_bytes()).hexdigest(),
                               errorMm=prediction['errorMm'],motion=motion)
    return dict(dt=dt,results=predictions)


def perturb(item,cfg,m):
    # Hold out the floor reading and perturb one model field at a time.
    out = []
    for field,offsets in [('paidMm',(-.3,-.1,-.01,.01,.1,.3)),('pullN',(-1.,-.1,.1,1.))]:
        for change in offsets:
            r = {k:item[k] for k in ('paidMm','pullN','loadN')}
            r[field] += change
            fine = cases.inv.estimate(m,cfg,r,.005)['pitch']
            survey.check_resolution(cases.inv.estimate(m,cfg,r,.01)['pitch'],fine)
            for q in fine:
                q['errorMm'] = (q['positionM']-item['locationM'])*1000
            out.append(dict(field=field,change=change,roots=fine))
    return out


def report(folder,baseline):
    pin = sources()
    require(b.read(folder/'identity.json')==cases.sources(),'Changed input files')
    cfg,m,*_ = cases.cases.transfer()
    revised, = [x for x in b.read(survey.OUTPUT)['studies'] if x['variant']=='revised']
    controls = b.read(ref.OUTPUT)['results']
    rows = []
    for item in revised['readings']:
        ctrl, = [x for x in controls if x['dt']==item['dt']]
        rows.append(dict(compare(folder,baseline,item,ctrl,m,cfg),sensitivity=perturb(item,cfg,m)))
    require(len(rows)==2 and pin==sources(),'Incomplete comparison')
    return dict(sources=pin,rows=rows,sensorAccuracy=None,validatedRange=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('folder','baseline','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    data = report(args.folder,args.baseline)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
