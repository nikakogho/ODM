"""Change only the outbound pause on the revised case that lost foot clearance."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_floor_cases as f

b,r,require = f.b,f.r,f.require


def sources():
    return {**f.sources(),'scripts/nine_pause.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def jobs():
    return [(120,'short',dt,1.9) for dt in r.timed.STEPS]


def execute(payload):
    folder,job = payload
    old = b.read(f.filename(folder,job))['ascent']
    require(old['stop']=='ground returned' and 1<old['end']<1.5,'Unexpected control')
    initial = r.climb.schedule
    def outward(t,start,match):
        # Both ramps have zero first and second derivatives at their ends.
        if 1.<t<2.5:
            return initial(t+.5,start,match)
        return initial(t,start,match)
    def both(t,start,match):
        if t<=12:
            return outward(t,start,match)
        length,rate = initial(max(0.,23.-t),start,match)
        return length,-rate
    with patch.object(r.climb,'schedule',outward),patch.object(r,'schedule',both):
        changed = f.experiment(job)
    before = [x for x in old['trace'] if x['s']<=1]
    require(len(before)==41 and before==changed['ascent']['trace'][:41],'Changed first ramp')
    result = changed['trip'] or changed['ascent']
    print(job,result['end'],result['stop'],flush=True)
    with f.filename(folder/'early',job).open('x',encoding='utf8') as stream:
        json.dump(changed,stream,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    pin = sources()
    require(b.read(args.folder/'identity.json')==f.sources(),'Changed baseline inputs')
    path = args.folder/'early'
    path.mkdir()
    (path/'identity.json').write_text(json.dumps(pin),encoding='utf8')
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(execute,[(args.folder,job) for job in jobs()],timeout=600))
    require(pin==sources(),'Changed inputs')
