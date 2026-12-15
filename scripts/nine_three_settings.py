"""Freeze a three-position standing selector before scoring movement or storage."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_donning_range as screen, nine_holdout_complete as store

ROOT, read, require, prior = screen.ROOT, screen.read, screen.require, screen.prior
OUTPUT = 'project/nine-three-settings.json'
SETTINGS = (155,160,175)
RULES = ('original','nearest','ceiling','standing')


def choose(q,kind,eligible):
    require(type(q) is int and q>0 and q%5==0 and kind in RULES and eligible<=set(SETTINGS),
            'Invalid selector inputs')
    if kind=='original':
        return q
    if kind=='ceiling':
        return next((p for p in SETTINGS if p>=q), SETTINGS[-1])
    pool = eligible if kind=='standing' and eligible else SETTINGS
    return min(pool,key=lambda p:(abs(p-q),-p))


def worker():
    # Preserve the exact pose construction, the right hip and the #655
    # pelvis-fixed storage grid. Recompute the only moving input, the nine
    # boxes. The box-to-cell comparison is independent of body mesh density.
    code = store.study.WORKER
    start = code.index('      const existing=divided.boxes')
    stop = code.index('      out.byMesh[n].push')
    original = code[start:stop]
    collision = original[original.index('      for(const v of existing)'):]
    lead = code[:start].replace('function evaluate(p){','function evaluate({profile:p,settings}){')
    lead = lead.replace('kits=boxes.place(layout,boxes.setting(p)+10)',
                        'placed=settings.map(d=>boxes.place(layout,d))')
    return lead + """
      out.byMesh[n].push(placed.map(kits=>{
        const hit=boxes.check(p,q,{...s,panels:fixed},kits);
        const contact=Boolean(hit.body.length||hit.harness.length);
        if(n===56)return [contact,null];
        const existing=divided.boxes(p,q,kits);
        if(existing.length!==9)throw Error('Gear count');
        gear.clear();
""" + collision + """
        return [contact,Array.from(gear).some(i=>cells.has(i))];
      }));
    });
  }
  return out.byMesh;
}
const cells=new Set(tests.cellIndices);
process.stdout.write(JSON.stringify(tasks.map(evaluate)));
"""


WORKER = worker()
HASH = sha256(WORKER.encode()).hexdigest()


def grid():
    shape = read(prior.hold.TRIM)
    require(shape['dims']==[48,24,24] and shape['offsets']==[-24,-12,-12],'Unexpected field')
    left,right = store.study.mirrored(shape['cells'],shape['dims'])
    mask = left|right
    return dict(originMm=shape['originMm'],stepMm=shape['stepMm'],
                cellIndices=[i for i in range(mask.bit_length()) if mask>>i&1])


def prepare(folder,ten,paired):
    inputs,sample,storage,scores,_ = prior.prepare(ten,paired)
    geometry,checks = prior.classifications(folder,inputs,sample)
    archive = read(prior.OUTPUT)
    baseline = prior.combine(geometry,storage,scores)
    require(all(archive[k]==v for k,v in {**baseline,**checks}.items())
            and archive['baseline']['gear']==0 and prior.HASH==archive['workerHash'],
            'Changed joint cohort')
    ref = read(store.OUTPUT)
    require(ref['workerHash']==store.study.HASH and ref['rows'][-1]['trimmed']['gear']==0
            and ref['queries']['inside']==ref['queries']['unresolved']==0,
            'Cannot reuse fixed storage masks')
    planes = [r['planeMm'] for r in sample]
    kept = {i for i in geometry&storage['trimmed'] if scores['trimmed'][i][0]==60}
    gear = screen.equipment(sample,inputs[0][1]['layout'],planes)
    floor = screen.floors(sample,planes,scores['trimmed'])
    frozen = read(screen.OUTPUT)
    require(all(frozen[k]==v for k,v in screen.summarize(planes,gear,floor,kept).items())
            and frozen['cover']['settings']==list(SETTINGS),'Lost standing controls')
    choices = []
    for i,q in enumerate(planes):
        eligible = {p for p in SETTINGS if i in gear[p]&floor[p]}
        choices.append({kind:choose(q,kind,eligible) for kind in RULES})
    return inputs,geometry,storage['trimmed'],gear,floor,choices


def jobs(inputs,choices):
    tests = grid()
    for start,args in inputs:
        require(len(args['turns'])==59 and len(args['tasks'])==4,'Missing poses or drawings')
        tasks = [dict(profile=p,settings=sorted(set(choices[i].values())))
                 for i,p in enumerate(args['tasks'],start)]
        yield start,dict(args,tasks=tasks,tests=tests,turns=[None,*args['turns']])


def generate(folder,items):
    require(folder.resolve().is_relative_to((ROOT/'tmp').resolve()),'Private cache outside tmp')
    folder.mkdir()
    def one(job):
        start,args = job
        raw = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,text=True,
                         input=json.dumps(args,allow_nan=False),timeout=450))
        with (folder/f'{start}.json').open('x',encoding='utf8',newline='\n') as fp:
            json.dump(dict(worker=HASH,digest=prior.earlier.digest(args),results=raw),fp,allow_nan=False)
        print(start,flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(one,items))



def sources():
    pins = screen.sources()
    require(pins==read(screen.OUTPUT)['sources'],'Changed standing replay')
    for k,v in store.sources().items():
        require(pins.setdefault(k,v)==v,'Conflicting source '+k)
    for k in (screen.OUTPUT,'scripts/nine_three_settings.py'):
        pins[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pins


def decode(raw,settings):
    require(set(raw)=={'28','56'} and settings and len(settings)==len(set(settings)),
            'Missing meshes or positions')
    hits = {p:[False,False,False] for p in settings}
    for n,poses in raw.items():
        require(len(poses)==60 and all(len(v)==len(settings) for v in poses),'Incomplete pose grid')
        for j,results in enumerate(poses):
            for p,(gear,store_hit) in zip(settings,results,strict=True):
                require(type(gear) is bool and (type(store_hit) is bool if n=='28' else store_hit is None),
                        'Missing intersection result')
                if not j:
                    hits[p][0] |= gear
                hits[p][1] |= gear
                if n=='28':
                    hits[p][2] |= store_hit
    return {p:tuple(row) for p,row in hits.items()}


def summarize(geometry,storage,gear,floor,choices,hits):
    ids = set(range(len(choices)))
    require(ids and geometry<=ids and storage<=ids and len(hits)==len(ids)
            and all(set(r)==set(RULES) for r in choices),'Incomplete comparisons')
    for i,c in enumerate(choices):
        require(set(c.values())==set(hits[i]),'Incomplete drawing')
        for p,(stand,any_hit,reserve) in hits[i].items():
            require(all(type(b) is bool for b in (stand,any_hit,reserve))
                    and stand==(i not in gear[p]) and (not stand or any_hit),
                    'Changed standing control')
        require(not any(hits[i][c['original']]),'Original equipment result changed')
    rows = []
    for kind in RULES:
        selected = [c[kind] for c in choices]
        gear_miss = {i for i,p in enumerate(selected) if hits[i][p][1]}
        storage_miss = {i for i,p in enumerate(selected) if hits[i][p][2]}
        body = geometry-gear_miss
        space = storage-storage_miss
        flat = {i for i,p in enumerate(selected) if i in floor[p]}
        static = {i for i,p in enumerate(selected) if i in gear[p] and i in flat}
        joint = body&space&flat
        if kind=='original':
            original = joint
        rows.append(dict(rule=kind,changed=sum(p!=choices[i]['original'] for i,p in enumerate(selected)),
                         staticClear=len(static),gearMiss=len(gear_miss),storageGearMiss=len(storage_miss),
                         geometry60=len(body),storage60=len(space),standing=len(flat),joint60=len(joint),
                         retained=len(original&joint),gained=len(joint-original),lost=len(original-joint),
                         priorStaticLoss=len(original-static),priorGearLoss=len(original&gear_miss),
                         priorStorageLoss=len(original&storage_miss),priorFloorLoss=len(original-flat)))
    return rows


def report(cache,folder,ten,paired,generate_batches=False):
    pin = sources()
    inputs,geometry,storage,gear,floor,choices = prepare(folder,ten,paired)
    items = list(jobs(inputs,choices))
    if generate_batches:
        generate(cache,items)
    hits = []
    for start,args in items:
        raw = json.loads((cache/f'{start}.json').read_bytes())
        require(start==len(hits) and raw['worker']==HASH and raw['digest']==prior.earlier.digest(args),
                'Changed cache input')
        hits.extend(decode(row,task['settings']) for row,task in zip(raw['results'],args['tasks'],strict=True))
    rows = summarize(geometry,storage,gear,floor,choices,hits)
    old = read(prior.OUTPUT)
    require(all(rows[0][k]==old['rows'][1][k] for k in ('joint60','geometry60','standing','storage60'))
            and len(hits)==old['drawings']==128 and not rows[-1]['priorStaticLoss'],
            'Changed joint or standing controls')
    require(pin==sources(),'Changed source bytes')
    return dict(sources=pin,workerHash=HASH,primary='nearest',settingsMm=list(SETTINGS),
                poses=60,drawings=len(hits),wearerKg=old['wearerKg'],gearKg=old['gearKg'],rows=rows,
                scope='Three positions chosen on this same cohort. Frozen per drawing before movement. '
                      'Flat-floor balance and sampled geometric crossings only.',
                adjustmentVerified=None,physicalFit=None,loadedMotion=None,actualPacking=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('cache','folder','ten','paired','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report(args.cache,args.folder,args.ten,args.paired,args.generate)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
