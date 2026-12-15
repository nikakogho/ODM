"""Cross-check both pitch branches at the returned feet with the articulated model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts import nine_stance as s

p,b,f,require = s.p,s.b,s.f,s.require
OUTPUT = 'project/nine-balance-return.json'


def sources():
    k = 'scripts/nine_balance_return.py'
    return {**s.sources(),k:sha256((b.ROOT/k).read_bytes()).hexdigest()}


def load(folder,pair,row):
    job = s.case(pair,row)
    path = f.filename(folder/'early' if pair['name']=='earlier' else folder,job)
    require(sha256(path.read_bytes()).hexdigest()==row['rawHash'],'Changed reference trip')
    return b.read(path)


def evaluate(folder,pair,row,feet):
    data = load(folder,pair,row)
    trip = data['trip']
    job = s.case(pair,row)
    kg,name,dt,branch = job
    cfg,m,tips,_ = f.geometry(job)
    tension = cfg['drive']['tail_tension_n']
    start,length = s.drive.standing(m,cfg,tension)
    angle = start['lower']+trip['positionChange'][2]
    final = dict(lower=angle,z=start['z']+trip['positionChange'][1],
                 mode='front' if angle>m.flat else 'rear')
    position = s.slip.location(m,final)
    initial = s.slip.location(m,start)
    shift = 1000*(position-initial)
    require(abs(shift-trip['observation']['edgeShiftMm'][int(angle>m.flat)])<1e-6,'Incorrect pivot')
    # The earlier start is flat, before the wall takes any pressure.
    control, = [x for x in s.solve(m,cfg,initial) if x['pose']['mode']==start['mode']=='flat']
    require(control['rowsLoaded']==0 and control['reasons']==['off wall'],'Changed start')
    require(abs(control['paidMm']-length*1000)<1e-7 and
            abs(control['pose']['ground']-trip['initialLoadN'])<1e-6,'Changed standing balance')
    roots = s.solve(m,cfg,position)
    fine = s.solve(m,cfg,position,.005)
    require(len(roots)==len(fine),'Different root counts')
    original = p.prior.hold.reference()[:3]
    scene,state,ports,_ = f.r.floor.kernel.experiment(original,cfg,kg,feet)
    R = p.pitch.floor.frame.registration(kg)[0]
    eyes = tuple(tuple(cfg['geometry'][k+'_eye_lower_local_m']) for k in ('left','right'))
    checks = []
    for root,other in zip(roots,fine,strict=True):
        q = root['pose']
        require(abs(root['tiltDeg']-other['tiltDeg'])<1e-8 and
                abs(root['paidMm']-other['paidMm'])<1e-7 and root['reasons']==other['reasons'],
                'Changed equilibrium')
        dx = p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0][0]-eyes[0][0]
        line = s.drive.prior.equal.line
        solved = line.measure(m,q,q['share'],cfg['cable'],dx)
        forceError = line.check_lines(scene,state,eyes,ports,q,solved)
        with patch.object(p,'read_tips',lambda:tips):
            lin,ang,joint,use = p.validate(scene,state,eyes,np.asarray(feet['dense'])/1000,
                                          R,q,q['share'],q['horizontal'])
        checks.append(dict(forceErrorN=forceError,linear=lin,angular=ang,jointNm=joint,wallUse=use,
                           frictionRoomN=.3*q['ground']-abs(q['horizontal']),
                           jointRoomRad=m.limit-abs(q['upper']-q['lower'])))
    selected = s.select(roots)
    estimate = trip['samples'][-1]['targetMm']
    return dict(kg=kg,shape=name,dt=dt,branch=branch,variant=pair['name'],startLengthMm=length*1000,
                startN=trip['initialLoadN'],tensionN=tension,finalPivot=final['mode'],shiftMm=shift,
                position=position,roots=roots,audit=checks,selected=roots.index(selected),
                estimateMm=estimate,differenceMm=selected['paidMm']-estimate,
                share=selected['pose']['ground']/trip['initialLoadN'])


def report(folder):
    pin = sources()
    feet = p.pitch.floor.shapes()
    rows = []
    for pair,row in s.baselines():
        info = evaluate(folder,pair,row,feet[pair['shape']])
        print(info['shape'],info['dt'],info['variant'],info['differenceMm'],info['share'],flush=True)
        rows.append(info)
    require(len(rows)==8 and pin==sources(),'Incomplete check')
    return dict(sources=pin,rows=rows,stability=None,exhaustive=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(args.baseline),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
