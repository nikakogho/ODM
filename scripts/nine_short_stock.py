"""Transfer the original lower inventory reduction to the short 60 kg return."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts import nine_range_landing as landing, nine_row_motion as prior

stock = landing.stock
model,cases = stock.model,prior.cases
ROOT,read,require = stock.ROOT,stock.read,stock.require
KG,DELTA = 60,stock.DELTA
OUTPUT = 'project/nine-short-stock.json'


def lighter(case):
    cfg,m,tips,_ = cases.prepare(case)
    ref, = [r['model'] for r in read(cases.study.cases.d.p.OUTPUT)['cases']
            if r['kg']==KG and r['profile']=='short']
    old = KG+m.gearKg-m.upperMass
    new = old-DELTA
    # Remove the same pre-frame point as the tall experiment. Its local
    # centre is -delta before recentering. Keep joint-relative geometry.
    delta = np.array([0.,*ref['lower']])-np.array([0.,*m.lower])
    shift = DELTA*delta/new
    def diag(v):
        return v@v-v*v
    def move(v):
        return tuple(map(float,np.array(v)-shift[-len(v):]))
    bd,gear,geometry = (cfg[k] for k in ('body','equipment','geometry'))
    inertia = old*np.square(bd['lower_radius_gyration_m'])-DELTA*diag(delta)-new*diag(shift)
    require(np.all(inertia>0),'Invalid lower inertia')
    m = replace(m,gearKg=m.gearKg-DELTA,lower=move(m.lower),eye=move(m.eye),
                tips=tuple(map(move,m.tips)))
    gear.update(mass_kg=m.gearKg,lower_fraction=(gear['lower_fraction']*gear['mass_kg']-DELTA)/m.gearKg)
    bd.update(lower_com_to_joint_local_m=[0.,*m.lower],lower_radius_gyration_m=np.sqrt(inertia/new).tolist())
    for side in ('left','right'):
        key = side+'_eye_lower_local_m'
        geometry[key] = list(move(geometry[key]))
    require(cfg['cable']['available_length_each_m']==25.,'Changed baseline inventory')
    cfg['cable']['available_length_each_m'] = 5.
    return cfg,m,tuple(map(move,tips))


def record(job):
    folder,dt,setup,target = job
    floor = cases.study.r.floor
    advance = floor.advance
    tick = -round(12/dt)-1
    rows = []
    bounds = [float('inf'),0.]
    def capture(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick
        require(step==dt and 0<paid<=5.,'Different step or inventory exceeded')
        bounds[0],bounds[1] = min(bounds[0],paid),max(bounds[1],paid)
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        if tick>=round(12/dt):
            rows.append([tick,r['mode'],r['floor'],r['rear'],r['front'],r['wall'],
                         r['gap']*1000,r['work'],r['pull'],r['com'],v[0],paid])
        tick += 1
        return out,r
    with patch.object(floor,'advance',capture):
        cases.run((folder,'revised',dt,setup,target))
    with (folder/f'floor-{round(1e6*dt)}.json').open('x',encoding='utf8') as out:
        json.dump(rows,out,allow_nan=False,separators=(',',':'))
    return bounds


def generate(path):
    path.mkdir(parents=True)
    with patch.multiple(model,KG=KG,model=lighter):
        trial = dict(model.row('revised'),kg=KG)
    (path/'static.json').write_text(json.dumps(trial,allow_nan=False),encoding='utf8')
    print(trial['heelMm'],trial['stop'],flush=True)
    if not trial['stop']:
        cfg,m,tips = lighter('revised')
        setup = cfg,m,tips,model.states(cfg,m)[-1]
        target = cases.experiment.targets(setup)[cases.K]
        require(target['referenceM']==trial['referenceM'],'Different reference')
        folder = path/str(KG)
        folder.mkdir()
        jobs = [(folder,dt,setup,target) for dt in sorted(cases.STEPS)]
        with ProcessPoolExecutor(max_workers=2) as pool:
            bounds = list(pool.map(record,jobs,timeout=1200))
        (path/'bounds.json').write_text(json.dumps(bounds,allow_nan=False),encoding='utf8')


def sources():
    pin = landing.sources()
    for module in (stock,prior):
        expected = module.sources()
        require(read(module.OUTPUT)['sources']==expected,'Changed control sources')
        for name,digest in expected.items():
            require(pin.setdefault(name,digest)==digest,'Conflicting source '+name)
    for name in (stock.OUTPUT,prior.OUTPUT,'project/nine-stock-moments.json',
                 'project/nine-light-landing.json','scripts/nine_short_stock.py'):
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pin.setdefault(name,digest)==digest,'Changed source '+name)
    return pin


def baseline(path):
    original = [r for r in read(prior.OUTPUT)['rows'] if r['case']=='revised']
    require(sorted(r['dt'] for r in original)==sorted(cases.STEPS),'Lost baseline pair')
    target = cases.experiment.targets(cases.prepare('revised'))[cases.K]
    limits = []
    for ref in original:
        dt = ref['dt']
        require(prior.row(path,'revised',dt,target)==ref,'Changed 50 m trajectory')
        trip = read(cases.filename(path,'revised',dt))['result']['trip']
        window = [r['wallN'] for r in trip['trace'] if 22<=r['s']<23]
        require(len(window)==10 and trip['pause']['count']==round(1/dt)+1,'Unmatched transfer')
        limits.append(dict(dt=dt,rawHash=ref['rawHash'],pause=trip['pause'],
                           transferSamples=len(window),sampledMinWallN=min(window),zeroWallMs=None))
    return original,limits


def summarize(path,ref,dt,bounds,target):
    folder = path/str(KG)
    raw = cases.filename(folder,'revised',dt).read_bytes()
    data = json.loads(raw)
    r = data['result']
    # Keep the original result verifier intact except for its lookup of
    # the *old* equipment mass. The new mass is independently checked below.
    def lookup(name):
        old = read(name)
        return dict(old,gearKg=ref['gearKg']) if name==cases.frame.OUTPUT else old
    if data['ascent']['stop']:
        require(r['trip'] is None,'Continued after ascent stop')
        return dict(kg=KG,shape='short',dt=dt,gearKg=r['gearKg'],body=data['body'],
                    rawHash=sha256(raw).hexdigest(),events=r['events'],landing=None,pause=None,
                    summary=dict(stage='ascent',endS=data['ascent']['end'],stop=data['ascent']['stop']))
    with patch.object(prior,'read',lookup):
        row = prior.row(folder,'revised',dt,target)
    trip = r['trip']
    require(0<bounds[0]<=bounds[1]<=5,'Inventory bounds')
    row.update(kg=KG,shape='short',availableEachM=5.,paidRangeM=bounds,
               pause=trip['pause'] if trip else None,landing=None)
    if row['summary']['stage']=='complete':
        with patch.object(landing.prior,'KG',KG):
            row['landing'] = landing.summarize(path,row)
    else:
        # A stopped run has no final hold. Keep only the observed prefix.
        end = round(row['summary']['endS']/dt)
        samples = read(folder/f'floor-{round(1e6*dt)}.json')
        require(all(x[0]<=end for x in samples),'Post-stop sample')
        row['lastObserved'] = samples[-1][:7] if samples else None
    return row


def report(path,control):
    pin = sources()
    original,limits = baseline(control)
    ref = read(path/'static.json')
    rows = []
    if not ref['stop']:
        cfg,m,tips = lighter('revised')
        setup = cfg,m,tips,model.states(cfg,m)[-1]
        target = cases.experiment.targets(setup)[cases.K]
        require(target['matchM']==ref['matchM'] and target['referenceM']==ref['referenceM'],
                'Different static targets')
        for dt,bounds in zip(sorted(cases.STEPS),read(path/'bounds.json'),strict=True):
            row = summarize(path,ref,dt,bounds,target)
            old, = [r for r in original if r['dt']==dt]
            exact, = [r['lighter'] for r in read('project/nine-stock-moments.json')['rows']
                      if r['rawHash']==old['rawHash']]
            body = row['body']
            for key in ('upperKg','lowerKg','upperInertia','lowerInertia',
                        'upperCentre','lowerCentre','totalKg'):
                np.testing.assert_allclose(body[key],exact[key],atol=1e-10,rtol=0)
            require(abs(old['gearKg']-DELTA-row['gearKg'])<1e-10 and
                    abs(exact['heelMm']-ref['heelMm'])<1e-8 and
                    abs(row['events'][0]['loadN']-ref['start']['loadN'])<1e-6,'Different setup')
            rows.append(row)
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,rows=rows,control=original,controlSupport=limits,static=ref,
                savedKg=DELTA,physicalFit=None,rangeValidated=None,requiredReserveM=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',type=Path)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--control',type=Path,default=ROOT/'tmp/row-motion')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.generate:
        generate(args.generate)
    elif args.folder and args.output:
        result = report(args.folder,args.control)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
    else:
        parser.error('Choose --generate or both --folder and --output')
