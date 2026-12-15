"""Project exposed faces of a mirrored cell field into the archived drawing frames."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_adjust_hit as hit

ROOT, read, require = hit.ROOT, hit.read, hit.require
adjusted, view = hit.adjusted, hit.adjusted.view
REGION = 'project/nine-region.json'
OUTPUT = 'project/nine-region-view.json'


def sources():
    pin = hit.sources()
    require(pin==read(hit.OUTPUT)['sources'],'Changed reach drawing')
    for key,digest in read(REGION)['sources'].items():
        require(pin.setdefault(key,digest)==digest and
                sha256((ROOT/key).read_bytes()).hexdigest()==digest,'Changed region input '+key)
    for key in (hit.OUTPUT,REGION,'scripts/nine_region_view.py'):
        pin[key] = sha256((ROOT/key).read_bytes()).hexdigest()
    return pin


def rectangles(tiles):
    """Cover an oriented plane with disjoint rectangles, never spanning a hole."""
    left = set(tiles)
    for u,v in sorted(tiles):
        if (u,v) not in left:
            continue
        end = u+1
        while (end,v) in left:
            end += 1
        top = v+1
        while all((i,top) in left for i in range(u,end)):
            top += 1
        for i in range(u,end):
            for j in range(v,top):
                left.remove((i,j))
        yield u,v,end,top
    require(not left,'Missing exterior tiles')


def surfaces(data):
    nx,ny,nz = data['dims']
    step,offsets,origin = (data[k] for k in ('stepMm','offsets','originMm'))
    left = {tuple(cell) for cell in data['cells']}
    require(nx%2==0 and step>0 and origin[0]==0 and offsets[0]==-nx//2,'Wrong reflection plane')
    require(len(left)==len(data['cells'])>0 and
            all(all(type(c) is int for c in (x,y,z)) and
                0<=x<nx//2 and 0<=y<ny and 0<=z<nz for x,y,z in left),'Invalid region cells')
    right = {(nx-1-x,y,z) for x,y,z in left}
    occupied = left | right
    meshes = []
    for name,half in (('Left region',left),('Right region',right)):
        planes = defaultdict(set)
        for point in half:
            for k in range(3):
                for sign in (-1,1):
                    neighbour = list(point)
                    neighbour[k] += sign
                    if tuple(neighbour) in occupied:
                        continue
                    plane = point[k]+int(sign==1)
                    planes[k,sign,plane].add((point[(k+1)%3],point[(k+2)%3]))
        positions,normals,indices = [],[],[]
        for (k,sign,plane),tiles in sorted(planes.items()):
            normal = [0,0,0]
            normal[k] = sign
            a,b = (k+1)%3,(k+2)%3
            for u,v,end,top in rectangles(tiles):
                start = len(positions)//3
                for j in ((v,top) if sign>0 else (top,v)):
                    for i in (u,end):
                        corner = [0,0,0]
                        corner[k],corner[a],corner[b] = plane,i,j
                        positions.extend(origin[d]+step*(offsets[d]+corner[d]) for d in range(3))
                        normals.extend(normal)
                indices.extend(start+i for i in (0,1,2,2,1,3))
        meshes.append(dict(name=name,group='reserve',color='#14a6a1',
                           positions=positions,normals=normals,indices=indices))
    return meshes


OVERLAY = r"""
 const extra=regions.map(v=>({...v,group:'VoxelBoundary',
   positions:v.positions.map((x,i)=>g.spine.o[i%3]+x*scale)}));
 const combined=panels.view({...s,panels:changed,zones:[...zones,...extra],scores:[]});
 check(JSON.stringify(combined.filter(v=>v.group!=='VoxelBoundary'))===JSON.stringify(original),
       'Region changed camera transform');
 const regionPair=combined.filter(v=>v.group==='VoxelBoundary').map((b,j)=>{
   const part=exportMesh(b);
   check(part.normals.every((v,i)=>v===regions[j].normals[i]),'Wrong face direction');
   for(let i=0;i<part.positions.length;i+=3){
     const [x,y,z]=part.positions.slice(i,i+3);
     check(Math.hypot(x,z)<285&&Math.hypot(x,y-162,z)<367.5,'Clipped region');
   }
   return {...part,group:'reserve',color:regions[j].color};
 });
 check(regionPair.length===2,'Lost one region');
"""


def worker(shape,pair):
    code = view.WORKER
    overlay = ('const pair='+json.dumps(pair)+';\n'
               'const original=panels.view({...s,panels:changed,zones,scores:[]});\n'
               'const meshes=original.map(exportMesh);\n'+
               adjusted.lower.LOWER.split(' return {...record,meshes,high:')[0]+OVERLAY)
    for old,new in (
        ("p.id==='middle'",'p.id==='+json.dumps(shape)),
        ('const [p]=tasks','const [p,regions]=tasks'),
        ('item=kits[index]',"item=box.reserve?{key:'reserve',mm:box.mm}:kits[index]"),
        ('const meshes=panels.view({...s,panels:changed,zones,scores:[]}).map(exportMesh);',overlay),
        ('return {...record,meshes};','return {...record,meshes,lowerPair,regionPair};')):
        require(code.count(old)==1,'Changed source exporter')
        code = code.replace(old,new)
    return code


def project(data):
    grid = read(adjusted.adjust.BASE)
    require(all(data[k]==grid[k] for k in ('originMm','offsets','dims','stepMm')),
            'Different hinge field')
    regions = surfaces(data)
    groups = view.pair.scheduled()
    turns = []
    middle = read(view.OUTPUT)
    for record,group in zip(middle['poses'][1:],groups,strict=True):
        scene = group[record['scheduledIndex']]
        require(scene['scheduled'] and scene['group']==record['id'],'Changed turn')
        turns.append(dict(id=record['id'],q=scene['pose']))
    turns.append(dict(id='hand',q=groups[0][adjusted.high.HAND-2]['pose']))
    chosen,records,_ = hit.replay.setup()
    special = read(hit.OUTPUT)['conflict']
    record, = [r for r in records if (r['clip'],r['frame'])==(special['clip'],special['frame'])]
    reach = dict(id=special['id'],q=record['pose'])
    profiles = {p['id']:p for p in read(view.PROFILES)['profiles']}
    controls = read(adjusted.OUTPUT)['variants']
    bases = read(adjusted.high.positions.sides.named.OUTPUT)
    bases['middle'] = middle
    hand = read(adjusted.high.OUTPUT)
    variants = {}
    for shape,blue in controls.items():
        extra = [reach] if shape==special['profile'] else []
        inputs = dict(tasks=[profiles[shape],regions],turns=turns+extra,
                      layout=view.pair.prior.rows.geometry('LBD',10))
        result = json.loads(subprocess.check_output(['node','-e',worker(shape,chosen[shape])],
                            input=json.dumps(inputs,allow_nan=False),text=True,cwd=ROOT,timeout=60))
        source = [p['meshes'] for p in bases[shape]['poses']]+[hand[shape][-1]['meshes'][:-1]]
        if extra:
            source.append(special['meshes'][:-2])
            blue = [*blue,dict(id=special['id'],meshes=special['meshes'][-2:])]
        variants[shape] = []
        for pose,old,boxes in zip(result['poses'],source,blue,strict=True):
            if pose['id']==special['id']:
                hand_mesh, = [m for m in pose['meshes'] if m['name']=='L hand']
                hand_mesh['color'] = '#cd452b'
            for mesh in pose['lowerPair']:
                mesh.update(color='#497dde',name=mesh['name'].replace('lower','adjusted'))
            require(pose['meshes']==old and pose['lowerPair']==boxes['meshes']
                    and pose['id']==boxes['id'],'Changed reference projection')
            variants[shape].append(dict(id=pose['id'],meshes=pose['regionPair']))
    last = variants['tall'].pop()
    require(last['id']=='adjust-hit' and all(len(v)==4 for v in variants.values()),
            'Missing camera frame')
    return dict(variants=variants,reach=last)


def report():
    pin = sources()
    grid = read(REGION)
    require(not grid.get('provisional') and
            abs(grid['perSideL']-len(grid['cells'])*grid['stepMm']**3/1e6)<1e-10,
            'Unverified cell count')
    result = project(grid)
    require(pin==sources(),'Changed region or camera inputs')
    return dict(sources=pin,**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(data,out,separators=(',',':'),allow_nan=False)
        out.write('\n')
