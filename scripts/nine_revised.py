"""Audit matched stance observations on the previous and revised virtual returns."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
from scripts import nine_revised_cases as cases

b,require,bias = cases.b,cases.require,cases.bias
OUTPUT = 'project/nine-revised.json'


def sources():
    k = 'scripts/nine_revised.py'
    return {**cases.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def describe(data,zero,job):
    trip = data['trip']
    ascent = data['ascent']
    require(ascent==zero['ascent'],'Different lift')
    if trip is None:
        require(ascent['stop'] and zero['trip'] is None,'Missing trip')
        return dict(stage='ascent',stop=ascent['stop'],endS=ascent['end'],load=None)
    require(trip['prefixChecked']==481,'Missing ascent checks')
    if not data['observed']:
        require(trip['stop'] and trip['end']<=22 and trip==zero['trip'],'Missing observation')
        return dict(stage='before reading',stop=trip['stop'],endS=trip['end'],load=None)
    reading,baseline = data['observed'],zero['observed']
    require(dict(reading,estimateMm=baseline['estimateMm'])==baseline,'Changed measurement')
    motion = bias.recovery.summary(data,zero,job)
    return dict(motion,stage='after reading',deltaMm=reading['estimateMm']-baseline['estimateMm'],
                observation=reading)


def calibration():
    # Verify the planar return reference against a separate two-line hold.
    f = cases.f
    h = f.h
    cfg,m,tips,match = cases.transfer()
    def layout(case,branch,config):
        require(case[0]=='short' and case[1].kg==120 and branch==1.9,'Unexpected hold')
        config.update(cfg)
        return m,tips
    with patch.object(h,'layout',layout):
        row = h.evaluate(('short',120,1.9,h.STEP))
    dx = f.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0][0]
    dx -= cfg['geometry']['left_eye_lower_local_m'][0]
    state = list(cases.r.drive.slip.solve(m,.3,200))[-1]
    length,pull,_ = cases.r.drive.prior.equal.line.measure(m,state,1.,cfg['cable'],dx)
    require(row['passed'] and length==match and
            max(abs(x-match) for x in row['initial']['paidM'])<1e-9 and
            max(abs(x-pull) for x in row['initial']['tensionN'])<1e-6,'Reference disagrees')
    old = f.geometry((120,'short',.0005,1.9))
    return dict(hold=row,oldMatchM=old[3],matchM=match,pullN=pull,
                lowerMassChangeKg=old[1].upperMass-m.upperMass)


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json')=={k:v for k,v in pin.items()
            if k!='scripts/nine_revised.py'},'Stale runs')
    check = calibration()
    earlier = b.read(bias.OUTPUT)
    results = []
    for dt in (.0005,.00025):
        job = (120,'short',dt,1.9)
        ref, = [x for x in earlier['rows'] if x['variant']=='earlier' and x['kg']==120 and x['dt']==dt]
        def read(label,error):
            path = cases.f.filename(folder/label/str(error),job)
            data = b.read(path)
            require(data['job']==list(job),'Different job')
            return data,sha256(path.read_bytes()).hexdigest()
        ctrl,digest = read('control',-2)
        previous, = [x for x in ref['motion'] if x['biasMm']==-2]
        require(ctrl['trip']['stop']==previous['motion']['stop'] and
                bias.recovery.digest(ctrl['trip']['trace'])==previous['motion']['traceHash']
                and ctrl['trip']['end']==previous['motion']['endS'],'Control failed to reproduce')
        zero,_ = read('revised',0)
        rows = []
        for error in (-2,0,2):
            data,key = read('revised',error)
            motion = describe(data,zero,job)
            rows.append(dict(biasMm=error,rawHash=key,motion=motion))
        results.append(dict(dt=dt,controlHash=digest,controlTrace=previous['motion']['traceHash'],
                            ascentStop=zero['ascent']['stop'],rows=rows))
    require(sources()==pin,'Changed inputs')
    return dict(sources=pin,calibration=check,kg=120,shape='short',equipmentKg=30,results=results,
                validatedRange=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
