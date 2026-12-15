"""Signed deployment ranges for the original wall-constrained archives."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-inventory-runs.json'
GRID = {('short',60):('row-motion','row-motion'),('short',120):('row-heavy','row-heavy-motion'),
        ('tall',60):('tall-533/60','tall-motion'),('tall',90):('mid-541/90','mid'),
        ('tall',120):('tall-533/120','tall-motion')}
BASE = 'project/nine-line-cost.json'
MATRIX = 'project/nine-return-matrix.json'


def read(path):
    return json.loads((ROOT/path).read_bytes())


def require(test,msg):
    if not test:
        raise ValueError(msg)


def sources():
    names = [BASE,MATRIX,'scripts/nine_inventory_runs.py','scripts/nine_row_motion_cases.py',
             'scripts/nine_expand_cases.py','scripts/continuous_climb.py','scripts/timed_floor.py',
             'scripts/floor_return.py','scripts/stance_return.py']
    for _,name in GRID.values():
        names.append('project/nine-'+name+'.json')
    return {key:sha256((ROOT/key).read_bytes()).hexdigest() for key in names}


def row(shape,kg,dt):
    folder,name = GRID[shape,kg]
    ref, = [r for r in read('project/nine-'+name+'.json')['rows']
            if r.get('kg',kg)==kg and r['case']=='revised' and r['dt']==dt]
    source = read('project/nine-mid.json')['matrix'] if kg==90 else read(MATRIX)['rows']
    ctrl, = [r for r in source if not r['diagnostic'] and
              (r['shape'],r['kg'],r['stepMs'])==(shape,kg,dt*1000)]
    raw = (ROOT/f'tmp/{folder}/revised-{round(dt*1e6)}.json').read_bytes()
    require(sha256(raw).hexdigest()==ref['rawHash'],'Archive changed')
    d = json.loads(raw)
    up,r,s = d['ascent'],d['result'],ref['summary']
    trip,obs = r['trip'],r['observed']
    require(r['job']==[kg,shape,dt,1.9] and ctrl['endS']==s['endS'] and
            ctrl['gearKg']==ref['gearKg'] and len(up['trace'])==481 and up['end']==12
            and not up['stop'] and d['case']=='revised','Unmatched motion')
    match = r['matchM']
    # At 12 s the requested length is match minus 0.01 and 0.49 m.
    # Every recorded actualMm is signed retrieval relative to the start.
    goal_min = match-.5
    start = goal_min+up['trace'][-1]['requestMm']/1000
    require(match<=r['referenceM']<=start and abs(up['trace'][0]['actualMm'])<1e-10,
            'Request outside original limits')
    sample = {round(x['s']/dt):start-x['actualMm']/1000 for x in up['trace']}
    error = up['stats']['maxTrackMm']/1000
    observed = obs['paidMm']/1000
    if trip:
        require(not s['stop'] and s['endS']==trip['end']==24 and len(trip['trace'])==241
                and goal_min<=obs['estimateMm']/1000<=start,'Incomplete or changed schedule')
        for x in trip['trace']:
            tick = round(x['s']/dt)
            paid = start-x['actualMm']/1000
            require(abs(sample.setdefault(tick,paid)-paid)<1e-10,'Different ascent')
        require(abs(sample[round(22/dt)]-observed)<1e-10,'Absolute check failed')
        error = trip['stats']['maxTrackMm']/1000
    else:
        require((shape,kg)==('tall',120) and s['stop']=='No unique final equilibrium'
                and s['endS']==22,'Unexpected stop')
    # A complete signed range bound uses the recorded maximum absolute
    # tracking error over every tick, including the return where retained.
    lower,upper = goal_min-error,start+error
    require(lower<=min(sample.values())<=max(sample.values())<=upper,'Bad tracking bound')
    if not trip:
        sample[round(22/dt)] = observed
    lo,hi = min(sample.values()),max(sample.values())
    return dict(shape=shape,kg=kg,stepMs=dt*1000,gearKg=ctrl['gearKg'],rawHash=ref['rawHash'],
                stop=s['stop'],endS=s['endS'],samples=len(sample),startPaidM=start,reading22M=observed,
                minPaidM=lo,maxPaidM=hi,minTick=min(sample,key=sample.get),maxTick=max(sample,key=sample.get),
                swingM=hi-lo,bothSwingM=2*(hi-lo),boundedThroughS=24 if trip else 12,
                tickLowerM=lower,tickUpperM=upper,maxTrackMm=error*1000,
                fullBothSwingUpperM=2*(upper-lower) if trip else None)


def envelope(rows):
    lo = min(r['minPaidM'] for r in rows)
    hi = max(r['maxPaidM'] for r in rows)
    return 2*lo,2*hi,2*(hi-lo)


def report():
    pins = sources()
    rows = [row(shape,kg,dt) for shape,kg in GRID for dt in (.00025,.0005)]
    done = [r for r in rows if not r['stop']]
    _,_,old = envelope(read(BASE)['rows'])
    low,high,span = envelope(rows)
    upper = 2*(max(r['tickUpperM'] for r in done)-min(r['tickLowerM'] for r in done))
    require(len(done)==8 and old<envelope(done)[2]<=upper and pins==sources(),'Recheck transfer')
    return dict(sources=pins,rows=rows,oldPairSpanM=old,sampledPairMinM=low,sampledPairMaxM=high,
                sampledPairSpanM=span,completedPairSpanM=envelope(done)[2],
                completedPairSpanUpperM=upper,fullPairSpanUpperM=None,requiredReserveM=None,
                requiredInventoryM=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,allow_nan=False,indent=2)
        out.write('\n')
