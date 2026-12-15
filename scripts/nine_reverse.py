"""Vary only the last return reference after an identical virtual approach."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_weighted as prior, nine_partial as partial, nine_dwell as hold

cases, study, b, require = prior.cases, prior.study, prior.b, prior.require
OUTPUT = 'project/nine-reverse.json'


def sources():
    pin = hold.sources()
    require(pin==b.read(hold.OUTPUT)['sources'], 'Changed hold replay')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in
                   (hold.OUTPUT,'scripts/nine_partial.py','scripts/nine_reverse.py')}}


def run(job):
    folder, case, dt, method, setup, reference = job
    cfg, m, _, match = setup
    label = (60,'short',dt,1.9)
    saved, digest = prior.read(folder,case,'pitch',label,setup)
    ref, = [x for x in b.read(prior.OUTPUT)['rows'] if x['case']==case and x['dt']==dt]
    require(digest==ref['pitch']['rawHash'], 'Changed ascent')
    def archived(job):
        require(tuple(job)==label[:3], 'Unexpected request')
        return saved['ascent']
    make, replay, advance = cases.kernel.experiment, study.r.run, study.r.floor.advance
    bodies, events = [], []
    tick = 0
    def checked(*args):
        ctx = make(*args)
        bodies.append(cases.inspect(ctx,cfg,m))
        return ctx
    def observe(ctx,model,q,v,paid,speed,step,mu):
        nonlocal tick
        out, values = advance(ctx,model,q,v,paid,speed,step,mu)
        if not events or events[-1]['mode']!=values['mode']:
            events.append(dict(s=tick*step,mode=values['mode'],loadN=values['floor']))
        tick += 1
        return out, values
    def changed(job):
        baseline = study.r.schedule
        def schedule(t,start,old):
            if t<=20.5:
                return baseline(t,start,old)
            if t>22:
                return baseline(t,start,reference)
            length, rate = baseline(t,start,old)
            x = (t-20.5)/1.5
            delta = reference-old
            return (length+delta*x**3*(10+x*(-15+6*x)),
                    rate+delta*30*x*x*(1-x)**2/1.5)
        with patch.object(study.r,'schedule',schedule):
            result = replay(job)
        if 'firstTouch' not in result:
            require(result['stop'].startswith('Floor solve returned'), 'Unexpected stop')
            first = next((e for e in events if e['s']>=12 and e['mode']!='free'),None)
            result['firstTouch'] = first
        return result
    with patch.object(study.r.climb,'run',archived), patch.object(study.r,'run',changed), \
         patch.object(cases.kernel,'experiment',checked), patch.object(study.r.floor,'advance',observe):
        data = study.experiment(label,method,setup)
    require(len(bodies)==1 and json.loads(json.dumps(bodies[0]))==saved['body'],'Wrong scene')
    trip = data['trip']
    if trip:
        require(trip['prefixChecked']==481,'Wrong prefix')
        trip['gearKg'] = m.gearKg
    else:
        require('noEstimate' in data and tick==round(22/dt)+1,'Missing reading')
    data.update(case=case,dt=dt,gearKg=m.gearKg,matchM=match,referenceM=reference,
                events=events,ascentHash=ref['ascentHash'])
    del data['ascent']
    return data


def report(folder):
    pin = sources()
    evidence = partial.report()
    work = []
    for row in evidence['cases']:
        case, target = row['case'],row['reverseFromFull']
        setup = cases.prepare(case)
        require(target['stationaryReading'] and target['targetStop'] is None,'No static candidate')
        work.extend((folder,case,dt,method,setup,target['paidMm']/1000)
                    for dt in study.STEPS for method in cases.METHODS)
    with ProcessPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run,work,timeout=600))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,static=evidence,rows=rows,physicalFit=None,pricedDrive=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(data,fp,allow_nan=False,separators=(',',':'))
        fp.write('\n')
