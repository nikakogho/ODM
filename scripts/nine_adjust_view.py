"""Project the height-adjusted mirrored pair into four existing poses."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

from scripts import nine_lower_view as lower, nine_band_adjust as adjust

ROOT, read, require, high = lower.ROOT, lower.read, lower.require, lower.high
view, field = lower.view, lower.study.base
OUTPUT = 'project/nine-adjust-view.json'


def sources():
    pins = lower.sources()
    require(pins == read(lower.OUTPUT)['sources'], 'Changed lower overlays')
    current = adjust.sources()
    require(current == read(adjust.OUTPUT)['sources'], 'Changed height adjustment')
    for k, digest in current.items():
        require(pins.setdefault(k, digest) == digest, 'Different source '+k)
    for k in (lower.OUTPUT, adjust.OUTPUT, 'scripts/nine_adjust_view.py'):
        pins[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pins


def check_cells(shape, turns, drawing):
    """Recompute both guarded meshes only on the four displayed poses."""
    args = field.args_for(shape, [None]+[r['q'] for r in turns])
    raw = json.loads(subprocess.check_output(['node','-e',field.WORKER],cwd=ROOT,text=True,
                     input=json.dumps(args,allow_nan=False),timeout=60))
    require(raw['shape']==shape and set(raw['byMesh'])=={'28','56'},'Different source drawing')
    selected = drawing['results'][drawing['selected']]
    start = selected['starts'][drawing['shapes'].index(shape)]
    nx,ny,nz = drawing['dims']
    cells = set()
    for x,y,z in product(*(range(i,i+n) for i,n in zip(start,selected['size'],strict=True))):
        require(0<=x<nx//2 and 0<=y<ny and 0<=z<nz,'Outside lower map')
        cells.update(c+nx*(y+ny*z) for c in (x,nx-1-x))
    require(len(cells)==selected['cells'],'Different pair size')
    for mesh in raw['byMesh'].values():
        for key in ('body','harness','gear','blocked'):
            require(cells.isdisjoint(mesh[key]), 'Occupied adjustment cell on '+shape+' '+key)


def report():
    pins = sources()
    drawing = adjust.report()
    require(drawing==read(adjust.OUTPUT) and drawing['selected']=='height','Different selection')
    original = read(lower.OUTPUT)['variants']
    fixed = read(lower.study.OUTPUT)['representative']
    sides = read(high.positions.sides.reserve.OUTPUT)
    raised = read(high.elevation.OUTPUT)
    profiles = {r['id']:r for r in read(view.PROFILES)['profiles']}
    groups = view.pair.scheduled()
    turns = []
    for record,group in zip(read(view.OUTPUT)['poses'][1:],groups,strict=True):
        scene = group[record['scheduledIndex']]
        require(scene['scheduled'] and scene['group']==record['id'],'Changed turn')
        turns.append(dict(id=record['id'],q=scene['pose']))
    turns.append(dict(id='hand',q=groups[0][high.HAND-2]['pose']))
    layout = view.pair.prior.rows.geometry('LBD',10)
    variants = {}
    for row in sides['rows']:
        name = row['shape']
        check_cells(name,turns,drawing)
        ref, = [r for r in raised['rows'] if (r['shape'],r['level'],r['frame'],r['variant'],r['litres'])
                ==(name,'chest','torso','front-compact',sides['reserveL'])]
        code = high.worker(name,sides['sideMm'],row['centresMm'],ref['litres'],ref['standingBox'])
        marker = "return {...record,meshes,additions,high:{...out,color:'#8557bb',group:'reserve'}};"
        require(code.count(marker)==1,'Changed pose exporter')
        # Run both sets through the exact same mesh and camera transforms.
        overlay = ('function comparePair(pair){'+lower.LOWER+'}\n'
                   'const control=comparePair('+json.dumps(fixed,allow_nan=False)+');\n'
                   'const next=comparePair('+json.dumps(drawing['chosen'][name],allow_nan=False)+');\n'
                   'return {id:record.id,base:control.lowerPair,meshes:next.lowerPair};')
        inputs = dict(tasks=[profiles[name]],turns=turns,layout=layout)
        data = json.loads(subprocess.check_output(['node','-e',code.replace(marker,overlay)],
                          cwd=ROOT,timeout=60,input=json.dumps(inputs,allow_nan=False),text=True))
        variants[name] = []
        for pose,old in zip(data['poses'],original[name],strict=True):
            require(pose['id']==old['id'] and pose.pop('base')==old['meshes'],'Changed fixed view')
            for mesh in pose['meshes']:
                mesh.update(color='#497dde',name=mesh['name'].replace('lower','adjusted'))
            variants[name].append(pose)
    require(set(variants)==set(drawing['shapes']) and pins==sources(),'Incomplete or changed inputs')
    return dict(sources=pins,variants=variants)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(data,out,separators=(',',':'),allow_nan=False)
        out.write('\n')
