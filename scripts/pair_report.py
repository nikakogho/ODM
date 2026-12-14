"""Determine whether a smaller estimate alone reopens 60 kg balance."""
import argparse
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
from scripts import pair_proof as proof

replay,ROOT = proof.replay,proof.ROOT
cache,cells = replay.cache,replay.cells
prior = cells.prior
OUTPUT = 'project/pair-clearance.json'
PROOF = 'project/pair-witnesses.json'


def hashes():
    return {**proof.hashes(),'scripts/pair_report.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def capped(runs,name,key,caps):
    # Apply the upper limit even to the best location avoiding a shared
    # point. Recompute the penalties so a loss is never counted twice.
    base,alt = runs['wide'],runs[name]
    box = prior.mixed(base,alt,[key])
    best = []
    for i,v in enumerate(base['groups']):
        group = alt['groups'][i] if key==i else v
        best.append(min(group['z'][1],caps.get(i,350)))
    total = fsum(v['kg']*z for v,z in zip(base['groups'],best,strict=True))
    for a,b in zip(base['conflicts'],alt['conflicts'],strict=True):
        rows = []
        for u,v in zip(a['rows'],b['rows'],strict=True):
            i = u['group']
            without = (v if i==key else u)['without']
            rows.append(dict(group=i,kg=u['kg'],best=best[i],without=min(without,best[i])))
        total -= prior.bounds.charge(rows)
    box['z'][1] = total/box['kg']
    return box


def balance(motor,front):
    runs = prior.pitch.m.read(prior.OUTPUT)['cases']
    short, = [p for p in prior.pitch.m.profiles() if p['id']=='short']
    ref = prior.pitch.pb.references()[0]
    rows = []
    for key in (2,1,7):
        for name in ('five','ten'):
            cases = [capped(runs,name,key,{key:-85})]
            if key==7 and name=='ten':
                cases.append(capped(runs,name,key,{0:motor,7:front,8:0,9:0}))
            box = max(cases,key=lambda v:v['z'][1])
            limits = [prior.pitch.necessary(ref,short,k,box) for k in ('hip','waist')]
            rows.append(dict(group=key,scale=runs[name]['scale'],box=box,
                             branchMaxima=[v['z'][1] for v in cases],limits=limits))
    return rows


def verify_core(core,survivors):
    if core!=[[0,66,146],[63,185,230]] or not survivors:
        raise ValueError('Missing common volume')
    for cell in survivors:
        if cell['pair'] or cell['mm'][0]/2<core[1][0] or any(
            cell['high'][k]>core[0][k] or cell['low'][k]+cell['mm'][k]<core[1][k] for k in (1,2)):
            raise ValueError('Core not shared')
    return max(v['high'][2]+v['mm'][2]/2 for v in survivors)


def report(folder,mask,bins,scan,single):
    before = hashes()
    meta,initial,checked,witness = [json.loads(p.read_bytes()) for p in
        (folder/'metadata.json',bins,scan,single)]
    if (meta['sources']!=cache.hashes() or witness['sources']!=replay.hashes()
        or initial!=cells.report(mask) or witness['clear']!={'28':7927,'56':7927}):
        raise ValueError('Changed source')
    _,frames = replay.trials.frame_trials.frames()
    if meta['keys']!=[['poses',i] for i in range(17)]+[[c,i] for c,i,_ in frames]:
        raise ValueError('Motion mismatch')
    rows,archive,poses = [],[],{}
    core = initial['core']
    for v,w in zip(initial['cases'],checked,strict=True):
        if (v['group'],v['scale'],v['count'])!=(w['group'],w['scale'],w['total']):
            raise ValueError('Case mismatch')
        options = [dict(mm=o['mm'],runs=proof.encode(o['cells'])) for o in v['orientations']]
        row = dict(group=v['group'],scale=v['scale'],total=v['count'],pair=v['pair'],
                   cutoff=v['cutoff'],orientations=options,triangles=w['known'])
        leftover = proof.survivors(row)
        if leftover!=w['remainder'] or len(leftover)!=w['unresolved']:
            raise ValueError('Separating axis disagreement')
        if (v['group'],v['scale'])==(7,.9):
            front = verify_core(core,leftover)
            first = w['first']
            centre = [0]+[(first['low'][k]+first['high'][k]+first['mm'][k])/2 for k in (1,2)]
            if (first not in leftover or first['mm']!=witness['example']['mm']
                or centre!=witness['example']['centre']):
                raise ValueError('Unexpected example')
        elif leftover:
            raise ValueError('Unresolved translations')
        for tri in row['triangles']:
            i = tri['pose']
            if i<17:
                raise ValueError('Expected a recorded witness')
            poses[str(i)] = dict(key=meta['keys'][i],pose=frames[i-17][2])
        archive.append(row)
        count = sum(pos[2]>0 for t in v['orientations'] for pos in t['cells'])
        rows.append(dict(group=v['group'],scale=v['scale'],cutoff=v['cutoff'],total=v['count'],
                         whollyForward=count,unresolved=len(leftover),witnesses=len(w['known'])))
    grid,_ = cells.maps.load(mask,'short')
    grid[:63,216:335,566:650] = 1
    prefix = cells.space.integrals(grid)
    motor = max(v['z'][1] for v in prior.bounds.placements(cells.space.search.inventory()[0],prefix))
    cert = dict(poses=poses,cases=archive)
    raw = json.dumps(cert,separators=(',',':'),allow_nan=False)+'\n'
    if before!=hashes():
        raise ValueError('Changed inputs')
    data = dict(sources=before,proofSha=sha256(raw.encode()).hexdigest(),groups=rows,
                counts={n:sum(v['count'] for v in meta['batches'] if v['n']==n) for n in (28,56)},
                battery=dict(example=witness['example'],clear=witness['clear'],upperMm=front,
                             core=core,motorUpperMm=motor),balance=balance(motor,front))
    return data,raw


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('folder','mask','bins','scan','single','output','proof'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists() or args.proof.exists():
        parser.error('Use fresh destinations')
    result,text = report(args.folder,args.mask,args.bins,args.scan,args.single)
    with args.proof.open('x',encoding='utf-8',newline='\n') as stream:
        stream.write(text)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
