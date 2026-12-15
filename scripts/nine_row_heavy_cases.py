"""Record a fresh short 120 kg trip with pitch, contact and energy at every step."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_row_heavy as static, nine_power_cases as power

motion, study, require = static.motion, static.study, static.require
STEPS, CASES, filename = motion.STEPS, motion.CASES, motion.filename
read, ROOT = static.read, static.ROOT


def sources():
    pin = static.sources()
    require(pin==read(static.OUTPUT)['sources'],'Changed 120 kg setup')
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (static.OUTPUT,'scripts/nine_power_cases.py','scripts/nine_row_heavy_cases.py')}}


def run(job):
    folder,case,dt,setup,target = job
    cfg,m,tips,match = setup
    reference = target['referenceM']
    key = (m.kg,static.SHAPE,dt,1.9)
    make,advance = motion.cases.kernel.experiment,study.r.floor.advance
    replay,battery = study.r.run,power.ports.battery_state
    bodies,rotations,events,flow = [],[],[],[]

    def checked(*args):
        ctx = make(*args)
        bodies.append(motion.cases.inspect(ctx,cfg,m))
        if len(bodies)==2:
            require(len(rotations)==round(12/dt)+1,'Missing independent ascent')
            rotations.clear()
            events.clear()
        return ctx

    def observe(ctx,model,q,v,paid,speed,step,mu):
        require(step==dt and mu==.3 and model.kg==120,'Wrong run')
        out,values = advance(ctx,model,q,v,paid,speed,step,mu)
        if not events or events[-1]['mode']!=values['mode']:
            events.append(dict(s=len(rotations)*dt,mode=values['mode'],loadN=values['floor']))
        rotations.append(float(q[2]-q[3]))
        return out,values

    def record(self,drive,soc,watts):
        out = battery(self,drive,soc,watts)
        amps,bus,_,limited = out
        require(abs(amps*bus-watts)<1e-7 and not limited,'Power audit failed')
        flow.append((float(amps),float(bus),float(watts),float(drive.ocv_v(soc)*amps)))
        return out

    def changed(label):
        original = study.r.schedule
        def schedule(t,start,old):
            if t<=20.5:
                return original(t,start,old)
            if t>22:
                return original(t,start,reference)
            length,rate = original(t,start,old)
            x = (t-20.5)/1.5
            delta = reference-old
            return (length+delta*x**3*(10+x*(-15+6*x)),
                    rate+delta*30*x*x*(1-x)**2/1.5)
        with patch.object(study.r,'schedule',schedule),patch.object(power.ports,'battery_state',record):
            result = replay(label)
        if 'firstTouch' not in result:
            require(result['stop'].startswith('Floor solve returned'),'Unexpected stop')
            result['firstTouch'] = next((e for e in events if e['s']>=12 and e['mode']!='free'),None)
        return result

    with patch.object(study.r,'run',changed),patch.object(study.r.floor,'advance',observe), \
         patch.object(motion.cases.kernel,'experiment',checked):
        data = study.experiment(key,'pitch',setup)
    ascent,trip = data.pop('ascent'),data['trip']
    require(len(bodies)==(1 if ascent['stop'] else 2) and all(b==bodies[0] for b in bodies),
            'Changed loaded model')
    for segment in (ascent,trip):
        if segment:
            require(segment['kg']==120 and segment['gearKg']==30,'Unexpected solver label')
            segment['gearKg'] = m.gearKg
    phases = None
    if trip and not trip['stop']:
        require(len(flow)==round(24/dt) and abs(sum(x[3]*dt for x in flow)-trip['packJ'])<1e-7
                and abs(sum(x[2]*dt for x in flow)-trip['dcJ'])<1e-7,'Energy mismatch')
        half = len(flow)//2
        phases = [power.summarize(chunk,dt) for chunk in (flow[:half],flow[half:])]
    digest = motion.experiment.previous.prior.compare.recovery.digest(ascent['trace'])
    data.update(case=case,dt=dt,gearKg=m.gearKg,matchM=match,referenceM=reference,
                events=events,ascentHash=digest)
    order,step = CASES[case]
    raw = dict(case=case,dt=dt,order=order,stepMm=step,planeMm=static.PLANE,body=bodies[0],
               target=target,ascent=ascent,result=data,rotationRad=rotations,phases=phases)
    with filename(folder,case,dt).open('x',encoding='utf8') as fp:
        json.dump(raw,fp,separators=(',',':'),allow_nan=False)
    print(case,dt,len(rotations),data.get('noEstimate') or (trip or ascent)['stop'],flush=True)


def generate(folder):
    pin = sources()
    jobs = []
    for row in read(static.OUTPUT)['rows']:
        setup = static.prepare(row['case'])
        target = motion.experiment.targets(setup)[motion.K]
        require(not row['stop'] and row['referenceM']==target['referenceM']
                and row['matchM']==setup[-1],'Missing static gate')
        jobs.extend((folder,row['case'],dt,setup,target) for dt in STEPS)
    folder.mkdir()
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,jobs,timeout=1200))
    require(pin==sources(),'Changed study inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
