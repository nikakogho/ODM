"""Check both lower storage boxes against the nine equipment volumes and primary harness."""
from collections import Counter
from hashlib import sha256
import json
import subprocess
from scripts import nine_lower_offset as prior

ROOT,read,require = prior.ROOT,prior.read,prior.require
OUTPUT = 'project/nine-offset-guard.json'
WORKER = prior.WORKER.split('function scan(p,q,n)')[0]+(ROOT/'scripts/nine_offset_guard.js').read_text()


def sources():
    pin = prior.sources()
    require(pin==read(prior.OUTPUT)['sources'],'Changed body comparison')
    for k in (prior.OUTPUT,'scripts/nine_offset_guard.py','scripts/nine_offset_guard.js'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def inputs(records):
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    layout = prior.base.trim.prior.witness.grid.e.prior.pair.cases.prior.rows.geometry('LBD',10)
    return dict(tasks=[profiles[k] for k in prior.base.transfer.SHAPES],turns=[r['pose'] for r in records],
                layout=layout,tests=dict(pair=prior.representative()))


def sweep(args):
    raw = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                             cwd=ROOT,text=True,timeout=450))
    return dict(digest=prior.base.transfer.digest(args),worker=sha256(WORKER.encode()).hexdigest(),rows=raw)


def witness(args,rows):
    # Repeat only flagged frames with successively smaller, concentric boxes.
    worker = WORKER.replace('r.events.push([i,side,v.name]);', r"""{
      let lo=0,hi=Math.min(...b.half);
      for(let step=0;step<28;step++){
        const cut=(lo+hi)/2;
        if(carried.crosses({...b,half:b.half.map(v=>v-cut)},v))lo=cut;
        else hi=cut;
      }
      r.events.push([i,side,v.name,Math.floor(lo*mm*1e6)/1e6]);
    }""")
    for p,item in zip(args['tasks'],rows,strict=True):
        ids = sorted({i for r in item['rows'] for i,_,_ in r['events']})
        if not ids:
            continue
        subset = dict(args,tasks=[p],turns=[args['turns'][i] for i in ids])
        hit, = json.loads(subprocess.check_output(['node','-e',worker],input=json.dumps(subset),
                                                  cwd=ROOT,text=True,timeout=60))
        for r,check in zip(item['rows'],hit['rows'],strict=True):
            require(r['mesh']==check['mesh'] and r['events']==[[ids[i],s,v] for i,s,v,_ in check['events']],
                    'Changed crossing')
            r['shrinkMm'] = [v[3] for v in check['events']]


def report(data=None):
    pin = sources()
    ref = read(prior.OUTPUT)
    records = prior.records()
    args = inputs(records)
    require(ref['representative']==args['tests']['pair'] and ref['omittedFrames']==len(records)==7178
            and ref['search']['complete'],'Changed selection')
    if data is None:
        data = sweep(args)
    require(data['digest']==prior.base.transfer.digest(args) and data['worker']==sha256(WORKER.encode()).hexdigest(),
            'Changed geometry or pose inputs')
    rows = data['rows']
    require([r['shape'] for r in rows]==list(prior.base.transfer.SHAPES),'Missing shape')
    witness(args,rows)
    def mapped(events):
        return [dict(clip=records[i]['clip'],frame=records[i]['frame'],side='LR'[side],target=part)
                for i,side,part in events]
    targets = {'Chest','Waist'} | {s+' '+k for s in 'LR' for k in ('front','back','hip','yoke','thigh band')}
    for row in rows:
        gear = row['gear']
        require(gear['checks']==2*9*len(records),'Missing equipment')
        gear['events'] = mapped(gear['events'])
        require([r['mesh'] for r in row['rows']]==[28,56],'Missing mesh')
        for r in row['rows']:
            require(r['counts']==dict.fromkeys(targets,len(records)*2),'Unexpected primary surfaces')
            r['events'] = mapped(r['events'])
    require(pin==sources(),'Changed source pins')
    return dict(sources=pin,inputHash=data['digest'],workerHash=data['worker'],rows=rows,
                pair=args['tests']['pair'],litres=ref['representativeL'],originalPoses=ref['gridPoses'],
                omitted=Counter(r['clip'] for r in records),continuousClearance=None,
                mountingSpace=None,loadedMotion=None,physicalFit=None)


if __name__=='__main__':
    (ROOT/OUTPUT).write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
