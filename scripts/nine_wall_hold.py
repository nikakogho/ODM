"""Read sparse wall-force samples separately from the recorded final-hold minimum."""
from hashlib import sha256
import json
from math import isfinite

from scripts import nine_inventory_runs as inventory

ROOT,read,require = inventory.ROOT,inventory.read,inventory.require
OUTPUT = 'project/nine-wall-hold.json'
SHORTER = {32:'range-motion',10:'stock-motion'}


def sources():
    pin = inventory.sources()
    require(read(inventory.OUTPUT)['sources']==pin,'Changed inventory references')
    names = ['scripts/nine_wall_hold.py','scripts/landing_check.py','scripts/nine_return_matrix.py',
             inventory.OUTPUT,*['project/nine-'+s+'.json' for s in SHORTER.values()]]
    for name in names:
        pin[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pin


def samples(trace,start):
    rows = trace[start*10:(start+1)*10]
    require(len(rows)==10 and all(isfinite(v[k]) and v[k]>=0 for v in rows for k in ('wallN','loadN')),
            'Incomplete samples or unexpected force')
    return dict(count=len(rows),minWallN=min(v['wallN'] for v in rows),
                zeros=[dict(s=v['s'],floorN=v['loadN']) for v in rows if v['wallN']==0])


def inspect(metres,folder,shape,kg,step,ref):
    raw = (ROOT/f'tmp/{folder}/revised-{round(step*1000)}.json').read_bytes()
    require(sha256(raw).hexdigest()==ref['rawHash'],'Changed archived run')
    result = json.loads(raw)['result']
    dt = step/1000
    require(result['job']==[kg,shape,dt,1.9] and result['gearKg']==ref['gearKg'],'Different return')
    row = dict(carriedM=metres,shape=shape,kg=kg,stepMs=step,rawHash=ref['rawHash'],gearKg=ref['gearKg'],
               stop=result.get('noEstimate'),transition=None,hold=None,endWallN=None,holdTickMinN=None)
    trip = result['trip']
    if not trip:
        require((metres,shape,kg)==(50,'tall',120) and row['stop']==ref['stop']=='No unique final equilibrium'
                and ref['endS']==22 and all('off wall' in t['reasons'] for t in result['observed']['targets']),
                'Changed failed control')
        return row
    trace = trip['trace']
    require(not row['stop'] and not trip['stop'] and trip['end']==24 and len(trace)==241 and
            all(abs(v['s']-i/10)<1e-10 for i,v in enumerate(trace)),'Changed saved clock')
    pause = trip['pause']
    require(pause['count']==round(1/dt)+1 and
            0<pause['minWallN']<=min(v['wallN'] for v in trace[230:]),'Changed hold')
    row.update(transition=samples(trace,22),hold=samples(trace,23),
               endWallN=trace[-1]['wallN'],holdTickMinN=pause['minWallN'])
    return row


def report():
    pin = sources()
    rows = [inspect(50,inventory.GRID[r['shape'],r['kg']][0],r['shape'],r['kg'],r['stepMs'],r)
            for r in read(inventory.OUTPUT)['rows']]
    for m,name in SHORTER.items():
        for r in read('project/nine-'+name+'.json')['rows']:
            rows.append(inspect(m,name+'/first/120','tall',120,r['dt']*1000,r))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,sampleMs=100,transitionTickDurationMs=None,
                scope='Half-open 22 to 23 and 23 to 24 s samples. Terminal reading separate. '
                      'The stored minimum covers every solver tick from 23 through 24 s.',
                physicalFit=None)


if __name__=='__main__':
    (ROOT/OUTPUT).write_text(json.dumps(report(),allow_nan=False,indent=2)+'\n',encoding='utf8',newline='\n')
