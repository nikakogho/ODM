"""Transfer the retained static frame to the short 120 kg virtual return."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts import nine_bias as bias, nine_spans_replay as spans

s,b,f,require = bias.s,bias.b,bias.f,bias.require
r,d = f.r,spans.d
KEY = (120,'short',1.9)


def sources():
    pin = spans.sources()
    require(b.read(spans.OUTPUT)['sources']==pin,'Changed route')
    earlier = bias.sources()
    require(b.read(bias.OUTPUT)['sources']==earlier,'Changed moving reference')
    require(all(v==pin.get(k,v) for k,v in earlier.items()),'Different common sources')
    return {**pin,**earlier,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                             for k in (spans.OUTPUT,bias.OUTPUT,'scripts/nine_revised_cases.py')}}


def transfer():
    case, = [c for c in d.prepare() if (c[1].kg,c[0])==KEY[:2]]
    shape,base,_,R,_,_ = case
    with f.p.h.run.replay.inputs() as dirs:
        cfg = f.p.h.config(dirs['reference'],120,f.h.STEP)
    eyes = d.shifted_eyes([cfg['geometry'][side+'_eye_lower_local_m'] for side in ('left','right')])
    ends = np.array(d.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    trade = b.read(spans.inputs.trade.OUTPUT)
    control, = [x for x in trade['results'] if (x['kg'],x['shape'])==KEY[:2]]
    result,trial = spans.inputs.replay.refit(case,eyes,ends,trade['via'])
    require(json.loads(json.dumps(result))==control['geometry'],'Wrong starting path')
    selected = b.read(spans.OUTPUT)['reports']['sameJunction']
    choice = b.read(spans.screen.OUTPUT)['options'][selected['low']*49+selected['high']]
    route,info = spans.geometry(case,dict(trial=trial),control['geometry'],choice,ends)
    ref, = [x for x in selected['results'] if (x['kg'],x['shape'])==KEY[:2]]
    require(json.loads(json.dumps(info))==ref['geometry'],'Changed revised balance')
    fixed = np.array([p for j in range(2) for p in
        [*trial['segments'][5*j:5*j+3],*route['low'][3*j:3*j+3],*route['high'][2*j:2*j+2]]])
    length,centre = d.centroid(fixed,R)
    require(length==info['lengthMm'],'Projected path substituted')
    mass = info['frameKg']
    m,delta = d.distribute(base,centre,0.,mass)
    _,*_,shifted = f.h.n.v.s.geometry(case,eyes,f.h.n.v.SHIFT,True)
    cfg['equipment']['lower_fraction'] += mass/30
    for side,eye in zip(('left','right'),shifted-delta,strict=True):
        cfg['geometry'][side+'_eye_lower_local_m'] = eye.tolist()
    cfg['body']['lower_com_to_joint_local_m'] = [0.,*m.lower]
    cfg['body']['joint_to_upper_com_local_m'] = [0.,*m.upper]
    tips = tuple(tuple(map(float,v)) for v in np.array(f.p.read_tips())-delta)
    require(np.allclose(np.array(tips)[:,1:],m.tips,atol=1e-12,rtol=0) and
            np.allclose((shifted-delta)[:,1:],m.eye,atol=1e-12,rtol=0),'Local coordinates')
    dx = ends[0][0]-cfg['geometry']['left_eye_lower_local_m'][0]
    state = list(r.drive.slip.solve(m,.3,200))[-1]
    match,_,_ = r.drive.prior.equal.line.measure(m,state,1.,cfg['cable'],dx)
    return cfg,m,tips,match


def run(args):
    folder,dt,error,setup = args
    job = (120,'short',dt,1.9)
    cfg,model,tips,match = setup
    advance,old = r.floor.advance,r.climb.schedule
    seen = {}
    tick = 0
    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick
        out,values = advance(ctx,m,q,v,paid,speed,step,mu)
        if tick==round(12/dt)+1+round(22/dt):
            require(model==m and step==dt and mu==.3 and values['mode']=='stick'
                    and values['floor']>0,'Unexpected observation')
            edge = 'front' if q[2]>m.flat else 'rear'
            location = s.slip.location(m,dict(lower=q[2],z=q[1],mode=edge))
            selected = s.select(s.solve(m,cfg,location+error/1000))
            seen.update(location=location,pivot=edge,loadN=values['floor'],pullN=values['pull'],
                        paidMm=paid*1000,estimateMm=selected['paidMm'])
        tick += 1
        return out,values
    def finish(curve,t,match,first,second):
        require(seen and t>22.,'Premature observation')
        return curve(t,match,seen['estimateMm']*.001)
    def outward(t,start,match):
        return old(t+.5 if 1.<t<2.5 else t,start,match)
    def both(t,start,match):
        if t<=12:
            return outward(t,start,match)
        length,rate = old(max(0.,23.-t),start,match)
        return length,-rate
    with patch.object(r.floor,'advance',observe),patch.object(f.old.second,'corrected',finish), \
         patch.object(r.climb,'schedule',outward),patch.object(r,'schedule',both), \
         patch.object(f,'geometry',lambda key:setup):
        result = f.experiment(job)
    result['observed'] = seen
    trip = result['trip']
    if trip:
        trip['method'] = 'observed-stance'
        trip['unusedEstimates'] = trip.pop('samples')
    with f.filename(folder/str(error),job).open('x',encoding='utf8') as stream:
        json.dump(result,stream,allow_nan=False)
    end = trip or result['ascent']
    print(folder.name,dt,error,end['stop'],end['end'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    revised = transfer()
    pin = sources()
    args.folder.mkdir()
    jobs = []
    for label,setup,errors in [('control',f.geometry((120,'short',.0005,1.9)),[-2]),
                               ('revised',revised,[-2,0,2])]:
        for error in errors:
            (args.folder/label/str(error)).mkdir(parents=True)
            for dt in (.0005,.00025):
                jobs.append((args.folder/label,dt,error,setup))
    with ProcessPoolExecutor(max_workers=8) as pool:
        list(pool.map(run,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
