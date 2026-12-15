"""Direct whole-volume replay of the best surface-only grid box."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_map_bound as field

ROOT, read, require, grid = field.ROOT, field.read, field.require, field.grid
OUTPUT = 'project/nine-box-witness.json'
WORKER = grid.WORKER.split('function visit(')[0]+(ROOT/'scripts/nine_box_witness.js').read_text(encoding='utf8')


def choose():
    data = read(field.OUTPUT)
    r, = [a for a in data['rows'] if a['dims']==field.FINE and a['mask']=='surface' and a['cohort']=='combined']
    bits = int(r['blockedHex'],16)
    blocked = {i for i in range(32*24*16) if bits>>i & 1}
    return grid.solve(field.FINE,blocked,data['refinedStepMm'])['box']


def generate(folder):
    folder.mkdir()
    earlier,_ = grid.samples()
    poses = earlier+[r['pose'] for r in field.transfer.records()]
    require(len(poses)==730,'Unexpected samples')
    profiles = {r['id']:r for r in read('project/rig-profiles.json')['profiles']}
    layout = grid.e.prior.pair.cases.prior.rows.geometry('LBD',10)
    box = choose()

    def one(shape):
        args = dict(tasks=[profiles[shape]],turns=poses,layout=layout,tests=dict(box=box))
        out = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,
                        input=json.dumps(args,allow_nan=False),text=True,timeout=400))
        with (folder/(shape+'.json')).open('x',encoding='utf8') as f:
            json.dump(dict(digest=field.transfer.digest(args),worker=sha256(WORKER.encode()).hexdigest(),
                           rows=out),f,allow_nan=False)
        print(shape,[(len(r['body']),len(r['possible']),len(r['harness']),len(r['equipment'])) for r in out],flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(one,field.transfer.SHAPES))


STOCK = 'project/nine-stock-trade.json'


def sources():
    pin = field.sources()
    require(pin==read(field.OUTPUT)['sources'],'Changed field')
    for k in (field.OUTPUT,STOCK,grid.hand.space.OUTPUT,'scripts/nine_box_witness.js','scripts/nine_box_witness.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    for k,v in read(STOCK)['sources'].items():
        require(pin.setdefault(k,v)==v,'Conflicting source')
    for k,v in pin.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Changed input '+k)
    return pin


def report(folder):
    pin = sources()
    earlier,_ = grid.samples()
    extra = field.transfer.records()
    poses = earlier+[r['pose'] for r in extra]
    profiles = {r['id']:r for r in read('project/rig-profiles.json')['profiles']}
    layout = grid.e.prior.pair.cases.prior.rows.geometry('LBD',10)
    box = choose()
    data = read(field.OUTPUT)
    guard, = [a for a in data['rows'] if a['dims']==field.FINE and a['mask']=='guarded' and a['cohort']=='combined']
    bits = int(guard['blockedHex'],16)
    x,y,z = [range(a,b) for a,b in zip(box['lo'],box['hi'],strict=True)]
    guards = sum(bits>>(i+32*(j+24*k)) & 1 for i in x for j in y for k in z)
    start = read(grid.OUTPUT)
    evidence = read(field.transfer.holdout.OUTPUT)
    audit = read(grid.hand.space.OUTPUT)
    rows = []
    for shape in field.transfer.SHAPES:
        args = dict(tasks=[profiles[shape]],turns=poses,layout=layout,tests=dict(box=box))
        part = json.loads((folder/(shape+'.json')).read_bytes())
        require(part['digest']==field.transfer.digest(args) and part['worker']==sha256(WORKER.encode()).hexdigest()
                and [r['mesh'] for r in part['rows']]==[28,56],'Changed drawing')
        for r in part['rows']:
            n = r['mesh']
            require(r['shape']==shape and r['samples']==len(poses)==len(r['wall'])==730,'Missing pose')
            base, = [s for s in start['rows'] if s['shape']==shape]
            ref, = [s for s in evidence['rows'] if (s['shape'],s['mesh'])==(shape,n)]
            hits = {(v['clip'],v['frame']) for v in ref['events']}
            indices = base['byMesh'][str(n)]['control']+[
                len(earlier)+i for i,p in enumerate(extra) if (p['clip'],p['index']) in hits]
            require(indices==r.pop('control'),'Lost nominal overlaps')
            r['controlCount'] = len(indices)
            r['walls'] = []
            reach = r.pop('wall')
            for w in audit['standing']:
                if (w['shape'],w['mesh'])!=(shape,n):
                    continue
                limit = w['wallFromJointMm']
                require([i for i,(b,_) in enumerate(reach[:51]) if b>limit]==w['pastIndices'],'Wall control changed')
                gaps = [limit-c for b,c in reach if b<=limit]
                r['walls'].append(dict(kg=w['kg'],withinBody=len(gaps),boxPastWhenBodyWithin=sum(g<0 for g in gaps),
                                       minGapWhenBodyWithinMm=min(gaps)))
            rows.append(r)
    require(pin==sources(),'Changed inputs during replay')
    counts = [dict(carriedM=r['carriedM'],idealWithin=r['idealL']<=box['litres'],
                   labelsWithin=sum(v<=box['litres'] for v in r['labelL'])) for r in read(STOCK)['rows']]
    return dict(sources=pin,box=box,guardedInside=guards,rows=rows,volumeOnly=counts,physicalFit=None,
                requiredM=None,continuousClearance=None,installedVolume=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        result = report(args.folder)
        with args.output.open('x',encoding='utf8',newline='\n') as out:
            json.dump(result,out,indent=2,allow_nan=False)
            out.write('\n')
