"""Translation-independent bounds on rectangular regions in the sampled torso field."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import subprocess

from scripts import nine_map_transfer as transfer

ROOT, read, require, grid = transfer.ROOT, transfer.read, transfer.require, transfer.grid
OUTPUT = 'project/nine-map-bound.json'
FINE = [32,24,16]


def refined():
    # World geometry is unchanged. Subdivide each original cell eight ways.
    worker = grid.WORKER
    for a,b in [('dims=[16,12,8]','dims=[32,24,16]'),('z<8&&','z<16&&'),('y<12&&','y<24&&'),
                ('x<16&&','x<32&&'),('x+16*(y+12*z)','x+32*(y+24*z)'),
                ('-3*step]),step};','-3*step]),step:step/2};'),('z+.5],step)),','z+.5],step/2)),'),
                ('m.mul(half,step)','m.mul(half,step/2)'),
                ('const body=new Set()', 'const openTube=new Set(),body=new Set()'),
                ('for(const v of s.body)mark(v,frame,n,body,uncertain);',
                 'for(const v of s.body){mark(v,frame,n,body,uncertain);mark(v,frame,0,openTube,uncertain);}'),
                ('body:sorted(body)', 'openTube:sorted(openTube),body:sorted(body)')]:
        require(worker.count(a)==1, 'Unexpected field code '+a)
        worker = worker.replace(a,b)
    return worker


def inputs():
    pin = transfer.sources()
    require(read(transfer.OUTPUT)['sources']==pin,'Changed transfer')
    pin[transfer.OUTPUT] = sha256((ROOT/transfer.OUTPUT).read_bytes()).hexdigest()
    pin['worker'] = sha256(refined().encode()).hexdigest()
    return pin


def generate(folder):
    stamp = inputs()
    folder.mkdir()
    first, _ = grid.samples()
    extra = transfer.records()
    batches = [('original',first)]+[(k,[a['pose'] for a in extra if a['clip']==k]) for k in transfer.CLIPS]
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    layout = grid.e.prior.pair.cases.prior.rows.geometry('LBD',10)
    def one(shape):
        for key,poses in batches:
            args = dict(tasks=[profiles[shape]],turns=poses,layout=layout)
            row = json.loads(subprocess.check_output(['node','-e',refined()],input=json.dumps(args,allow_nan=False),
                                                    cwd=ROOT,timeout=300,text=True))
            with (folder/(shape+'-'+key+'.json')).open('x',encoding='utf8') as fp:
                json.dump(dict(row=row,key=transfer.digest(poses),stamp=stamp),fp,allow_nan=False)
            print(shape,key,flush=True)
    with ThreadPoolExecutor(max_workers=3) as workers:
        list(workers.map(one,transfer.SHAPES))
    require(stamp==inputs(),'Changed inputs')


def bound(dims,blocked):
    """Necessary complete-cell conditions. A true flag never establishes feasibility."""
    nx,ny,nz = dims
    require(all(type(n) is int and n>0 for n in dims),'Invalid dimensions')
    bits = [[0]*ny for _ in range(nz)]
    for i in blocked:
        require(type(i) is int and 0<=i<nx*ny*nz,'Invalid index')
        bits[i//(nx*ny)][i//nx%ny] |= 1<<(i%nx)
    # If any projection contains no full interval, it spans less than two cells.
    maximum = max(min(n,2)*prod(dims)//n for n in dims)
    scale = 2 if list(dims)==FINE else 1
    cube = wide = False
    for z0 in range(nz):
        rows = [0]*ny
        for z1 in range(z0+1,nz+1):
            rows = [a|b for a,b in zip(rows,bits[z1-1],strict=True)]
            d = min(nz,z1+1)-max(0,z0-1)
            for y0 in range(ny):
                mask = 0
                for y1 in range(y0+1,ny+1):
                    mask |= rows[y1-1]
                    if mask==(1<<nx)-1:
                        break
                    h = min(ny,y1+1)-max(0,y0-1)
                    x0 = 0
                    for x1 in range(nx+1):
                        if x1!=nx and not mask&(1<<x1):
                            continue
                        if x0<x1:
                            w = min(nx,x1+1)-max(0,x0-1)
                            maximum = max(maximum,w*h*d)
                            cube |= min(x1-x0,y1-y0,z1-z0)>=6*scale-1
                            wide |= x1-x0>=12*scale-1 and y1-y0>=6*scale-1 and z1-z0>=3*scale-1
                        x0 = x1+1
    return dict(maxCells=maximum,cubePossible=cube,widePossible=wide)


def sources():
    pin = inputs()
    del pin['worker']
    k = 'scripts/nine_map_bound.py'
    pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def summarize(dims,cohort,name,mask):
    result = bound(dims,mask)
    step = grid.STEP/(2 if dims==FINE else 1)
    return dict(dims=dims,cohort=cohort,mask=name,blockedHex=format(sum(1<<i for i in mask),'x'),
                maxLitres=result['maxCells']*step**3/1e6,**result)


def report(folder,transfer_folder):
    pin,stamp = sources(),inputs()
    first, _ = grid.samples()
    extra = transfer.records()
    coarse = read(grid.OUTPUT)
    pooled = transfer.report(transfer_folder)
    require(pooled==read(transfer.OUTPUT),'Changed pooled results')
    joint, = [r for r in pooled['rows'] if r['shape']=='common']
    masks = {}
    rows = []
    for key in ('original',*transfer.CLIPS):
        selected = first if key=='original' else [a['pose'] for a in extra if a['clip']==key]
        ref = coarse if key=='original' else json.loads((transfer_folder/(key+'.json')).read_bytes())
        for shape in transfer.SHAPES:
            raw = json.loads((folder/(shape+'-'+key+'.json')).read_bytes())
            require(raw['key']==transfer.digest(selected) and raw['stamp']==stamp,'Changed pose replay')
            row = raw['row']
            base, = [s for s in ref['rows'] if s['shape']==shape]
            require(row['shape']==shape and row['originMm']==base['originMm'],'Changed body or origin')
            for n in ('28','56'):
                v = row['byMesh'][n]
                require(v['control']==base['byMesh'][n]['control'],'Different original box contacts')
                body = set(v['openTube'])
                surface = set(v['body'])|set(v['harness'])|set(v['gear'])
                require(body<=set(v['body']) and surface|set(v['possibleOnly'])==set(v['blocked']),
                        'Inconsistent masks')
                for label,mask in [('guarded',v['blocked']),('surface',surface),('openTube',body),('open'+n,body)]:
                    masks.setdefault(label,set()).update(mask)
        if key==transfer.CLIPS[0]:
            continue
        original = key=='original'
        cohort = 'original' if original else 'combined'
        guard = coarse['common'] if original else joint['pooled']
        surface = coarse['withoutContainment'] if original else pooled['surfaceOnly']
        for name,item in [('guarded',guard),('surface',surface)]:
            rows.append(summarize(grid.DIMS,cohort,name,set(item['blocked'])))
        parent = {i%32//2+16*((i//32%24)//2+12*(i//1536)) for i in masks['surface']}
        require(sorted(parent)==surface['blocked'],'Refined surface masks differ from the original field')
        for name,mask in masks.items():
            rows.append(summarize(FINE,cohort,name,mask))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,stepMm=grid.STEP,refinedStepMm=grid.STEP/2,
                nominalL=read(grid.e.OUTPUT)['reserveL'],original=len(first),additional=len(extra),
                scope='Shared axis-aligned box inside the earlier torso field. Maxima are upper bounds. '
                      'Flags are necessary subgrid checks only. Each integer mask sets bit i at blocked cell i.',
                arbitraryOrientation=None,continuousSweep=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--transfer-folder',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        if args.output.exists() or not args.transfer_folder:
            parser.error('Use a fresh output and the recorded transfer folder')
        result = report(args.folder,args.transfer_folder)
        with args.output.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(result,fp,indent=2,allow_nan=False)
            fp.write('\n')
