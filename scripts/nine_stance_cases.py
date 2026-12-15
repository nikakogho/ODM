"""Compare an ideal current stance observation against the two earlier length estimates."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_stance as s

f,b,require = s.f,s.b,s.require
r = f.r


def sources():
    return {**s.sources(),'scripts/nine_stance_cases.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def execute(args):
    folder,pair,row = args
    job = s.case(pair,row)
    kg,name,dt,branch = job
    cfg,model,_,_ = f.geometry(job)
    advance = r.floor.advance
    old = r.climb.schedule
    early = pair['name']=='earlier'
    seen = {}
    tick = 0
    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick
        out,values = advance(ctx,m,q,v,paid,speed,step,mu)
        # A separate 12-second ascent including both endpoints runs first.
        if tick==round(12/dt)+1+round(22/dt):
            require(model==m and step==dt and mu==.3 and values['mode']=='stick'
                    and values['floor']>0,'Unexpected observation')
            edge = 'front' if q[2]>m.flat else 'rear'
            location = s.slip.location(m,dict(lower=q[2],z=q[1],mode=edge))
            selected = s.select(s.solve(m,cfg,location))
            seen.update(location=location,pivot=edge,loadN=values['floor'],pullN=values['pull'],
                        paidMm=paid*1000,estimateMm=selected['paidMm'])
        tick += 1
        return out,values
    def finish(curve,t,match,first,second):
        require(seen and t>22.,'Premature observation')
        # Only the stance measured at 22 s affects this comparison.
        return curve(t,match,seen['estimateMm']*.001)
    def outward(t,start,match):
        return old(t+.5 if early and 1.<t<2.5 else t,start,match)
    def both(t,start,match):
        if t<=12:
            return outward(t,start,match)
        length,rate = old(max(0.,23.-t),start,match)
        return length,-rate
    with patch.object(r.floor,'advance',observe),patch.object(f.old.second,'corrected',finish), \
         patch.object(r.climb,'schedule',outward),patch.object(r,'schedule',both):
        result = f.experiment(job)
    # Retain the readings taken by the old logger, without labelling them as commands.
    trip = result['trip']
    require(trip is not None and trip['samples'][0]==row['trip']['load']['readings'][0]
            and trip['prefixChecked']==481 and trip['firstTouch']['s']==row['trip']['load']['firstS'],
            'Different approach')
    trip['method'] = 'observed-stance'
    trip['unusedEstimates'] = trip.pop('samples')
    result['observed'] = seen
    with f.filename(folder,job).open('x',encoding='utf8') as stream:
        json.dump(result,stream,allow_nan=False)
    print(job,trip['stop'],trip['end'],trip['pause'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    pin = sources()
    args.folder.mkdir()
    (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
    with ProcessPoolExecutor(max_workers=8) as pool:
        list(pool.map(execute,[(args.folder,*item) for item in s.baselines()],timeout=600))
    require(pin==sources(),'Inputs changed')
