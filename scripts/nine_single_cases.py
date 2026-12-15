"""Match the one-second finish ramp and log contact reactions for the 22 s observation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_stance_cases as cases

f,b,r,s,require = cases.f,cases.b,cases.r,cases.s,cases.require


def sources():
    return {**cases.sources(),'scripts/nine_single_cases.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def execute(args):
    folder,pair,row = args
    job = s.case(pair,row)
    kg,name,dt,branch = job
    advance,baseline,original = r.floor.advance,f.old.run,r.climb.schedule
    seen = {}
    tick = 0
    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal tick
        out,values = advance(ctx,m,q,v,paid,speed,step,mu)
        if tick==round(12/dt)+1+round(22/dt):
            seen.update(rearN=values['rear'],frontN=values['front'],angle=q[2]-m.flat,
                        z=q[1],mode=values['mode'],loadN=values['floor'])
        tick += 1
        return out,values
    def single(key):
        return baseline((*key[:3],'sample'))
    def upward(t,start,match):
        return original(t+.5 if pair['name']=='earlier' and 1.<t<2.5 else t,start,match)
    def both(t,start,match):
        if t<=12:
            return upward(t,start,match)
        length,rate = original(max(0.,23.-t),start,match)
        return length,-rate
    with patch.object(r.floor,'advance',observe),patch.object(f.old,'run',single), \
         patch.object(r.climb,'schedule',upward),patch.object(r,'schedule',both):
        result = f.experiment(job)
    trip = result['trip']
    require(trip['method']=='sample' and trip['samples']==row['trip']['load']['readings'][:1]
            and seen['loadN']==trip['samples'][0]['loadN'],'Changed observation')
    result['contact'] = seen
    with f.filename(folder,job).open('x',encoding='utf8') as stream:
        json.dump(result,stream,allow_nan=False)
    print(job,trip['end'],trip['stop'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    pin = sources()
    args.folder.mkdir()
    (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
    with ProcessPoolExecutor(max_workers=8) as pool:
        list(pool.map(execute,[(args.folder,*item) for item in s.baselines()],timeout=600))
    require(pin==sources(),'Changed sources')
