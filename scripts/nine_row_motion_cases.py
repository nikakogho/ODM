"""Fresh pitch-inferred returns at two time steps for the two 30.51 kg layouts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
from unittest.mock import patch

from scripts import nine_near as near, nine_row_frame as frame

experiment, b, require = near.experiment, near.b, near.require
cases = experiment.cases
study = cases.study
STEPS = study.STEPS
CASES = dict(control=('LDB',0), revised=('LBD',10))
PLANE = 155
K = 2


def sources():
    pins = {}
    for study_path in (near.OUTPUT,frame.OUTPUT):
        for key,value in b.read(study_path)['sources'].items():
            require(pins.setdefault(key,value)==value,'Conflicting pins '+key)
    for name in (near.OUTPUT,frame.OUTPUT,'scripts/nine_row_motion_cases.py'):
        pins[name] = sha256((b.ROOT/name).read_bytes()).hexdigest()
    for name,value in pins.items():
        require(sha256((b.ROOT/name).read_bytes()).hexdigest()==value,'Changed input '+name)
    return pins


def prepare(case):
    cfg,m,tips,match = cases.prepare('revised')
    order,step = CASES[case]
    check, = [r for r in b.read(frame.OUTPUT)['rows']
              if (r['order'],r['stepMm'],r['planeMm'])==(order,step,PLANE)]
    require(check['entry']=='flat' and not check['stop'],'Missing static reference')
    if case=='control':
        require(list(m.upper)==check['upper'],'Changed original centre')
        return cfg,m,tips,match
    before, after = frame.rows.geometry('LDB'), frame.rows.geometry(order,step)
    weights,_ = frame.depth.inventory()
    delta = frame.rows.shift(after,'nominal')
    centre = tuple(x+d/m.upperMass for x,d in zip(m.upper,delta,strict=True))
    require(list(centre)==check['upper'],'Changed revised centre')
    updated = deepcopy(cfg)
    body = updated['body']
    # Transfer diagonal moments about the same joint. Each box keeps its
    # intrinsic inertia and only the parallel-axis terms change.
    def point(item):
        x,y,z = item['centre']
        return x/1000,y/1000,(z-PLANE)/1000
    radii = []
    for axis,radius in enumerate(body['upper_radius_gyration_m']):
        def squared(v):
            return sum(x*x for k,x in enumerate(v) if k!=axis)
        inertia = m.upperMass*(radius**2+squared((0.,*m.upper)))
        inertia += sum(w*(squared(point(new))-squared(point(old)))
                       for (w,_,_),old,new in zip(weights,before,after,strict=True))
        radii.append(sqrt(inertia/m.upperMass-squared((0.,*centre))))
    body.update(joint_to_upper_com_local_m=[0.,*centre],upper_radius_gyration_m=radii)
    model = replace(m,upper=centre)
    pose,_ = cases.drive.standing(model,updated,updated['drive']['tail_tension_n'])
    require(abs(pose['ground']-check['groundN'])<1e-8,'Wrong standing support')
    dx = cases.load.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0][0]
    dx -= updated['geometry']['left_eye_lower_local_m'][0]
    end = list(cases.drive.slip.solve(model,.3,200))[-1]
    new,_,_ = cases.drive.prior.equal.line.measure(model,end,1.,updated['cable'],dx)
    return updated,model,tips,new


def filename(folder,case,dt):
    return folder/f'{case}-{round(dt*1e6)}.json'


def run(job):
    folder,case,dt,setup,target = job
    cfg,m,_,match = setup
    label = (60,'short',dt,1.9)
    reference = target['referenceM']
    make,replay,advance = cases.kernel.experiment,study.r.run,study.r.floor.advance
    bodies,events,rotations = [],[],[]

    def checked(*args):
        ctx = make(*args)
        bodies.append(cases.inspect(ctx,cfg,m))
        if len(bodies)==2:
            require(len(rotations)==round(12/dt)+1,'Missing fresh ascent')
            # The return solver independently replays the full ascent.
            rotations.clear()
            events.clear()
        return ctx

    def observe(ctx,model,q,v,paid,speed,step,mu):
        require(dt==step and mu==.3,'Changed grid or contact')
        out,values = advance(ctx,model,q,v,paid,speed,step,mu)
        if not events or events[-1]['mode']!=values['mode']:
            events.append(dict(s=len(rotations)*step,mode=values['mode'],loadN=values['floor']))
        rotations.append(float(q[2]-q[3]))
        return out,values

    def changed(key):
        baseline = study.r.schedule
        def schedule(t,start,old):
            if t<=20.5:
                return baseline(t,start,old)
            if t>22:
                return baseline(t,start,reference)
            length,rate = baseline(t,start,old)
            x = (t-20.5)/1.5
            delta = reference-old
            return (length+delta*x**3*(10+x*(-15+6*x)),
                    rate+delta*30*x*x*(1-x)**2/1.5)
        with patch.object(study.r,'schedule',schedule):
            result = replay(key)
        if 'firstTouch' not in result:
            require(result['stop'].startswith('Floor solve returned'),'Unexpected stop')
            result['firstTouch'] = next((e for e in events if e['s']>=12 and e['mode']!='free'),None)
        return result

    with patch.object(study.r,'run',changed), patch.object(cases.kernel,'experiment',checked), \
         patch.object(study.r.floor,'advance',observe):
        data = study.experiment(label,'pitch',setup)
    ascent = data.pop('ascent')
    require(len(bodies)==(1 if ascent['stop'] else 2) and all(v==bodies[0] for v in bodies),
            'Changed moving body')
    for record in (ascent,data['trip']):
        if record:
            require(record['gearKg']==30,'Unexpected legacy label')
            record['gearKg'] = m.gearKg
    digest = experiment.previous.prior.compare.recovery.digest(ascent['trace'])
    data.update(case=case,dt=dt,gearKg=m.gearKg,matchM=match,referenceM=reference,
                events=events,ascentHash=digest)
    order,step = CASES[case]
    raw = dict(case=case,dt=dt,order=order,stepMm=step,planeMm=PLANE,body=bodies[0],
               target=target,ascent=ascent,result=data,rotationRad=rotations)
    with filename(folder,case,dt).open('x',encoding='utf8') as fp:
        json.dump(raw,fp,separators=(',',':'),allow_nan=False)
    if case=='control':
        require(json.loads(json.dumps(dict(data,case='revised')))==near.original('revised',dt),
                'Previous pitch replay did not reproduce')
    print(case,dt,len(rotations),data.get('noEstimate') or (data['trip'] or ascent)['stop'],flush=True)


def generate(folder):
    pin = sources()
    setups = {k:prepare(k) for k in CASES}
    targets = {k:experiment.targets(v)[K] for k,v in setups.items()}
    folder.mkdir()
    jobs = [(folder,k,dt,setups[k],targets[k]) for dt in STEPS for k in CASES]
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=1200))
    require(pin==sources(),'Changed inputs during replay')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
