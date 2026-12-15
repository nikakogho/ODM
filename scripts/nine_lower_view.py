"""Project the fixed lower comparison in the four existing viewer poses."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import subprocess

from scripts import nine_high_view as high, nine_lower_offset as study

ROOT, read, require, view = high.ROOT, high.read, high.require, high.view
OUTPUT = 'project/nine-lower-view.json'


def sources():
    pins = high.sources()
    require(pins==read(high.OUTPUT)['sources'],'Changed viewer controls')
    for k,v in read(study.OUTPUT)['sources'].items():
        require(pins.setdefault(k,v)==v,'Conflicting source '+k)
    for k in (study.OUTPUT, high.OUTPUT, 'scripts/nine_lower_view.py'):
        pins[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    for k,digest in pins.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==digest,'Changed file '+k)
    return pins


LOWER = r"""
 const scale=640/p.stature;
 const extraPair=pair.map((v,index)=>{
   const center=m.add(g.spine.o,m.mul(v.centerMm,scale));
   const lower={index,center,axes:[m.X,m.Y,m.Z],half:m.mul(v.halfMm,scale)};
   check(m.len(m.sub(g.spine.o,m.shape(p,m.standing()).spine.o))<1e-8,'Hinge moved');
   const part=envelope({...lower,reserve:true,mm:m.mul(v.halfMm,2)});
   return {...part,group:'Reserve',name:index?'Right lower':'Left lower'};
 });
 const sceneLower=panels.view({...s,panels:changed,zones:[...zones,...extraPair],scores:[]});
 check(JSON.stringify(sceneLower.filter(v=>v.group!=='Reserve'))===JSON.stringify(original),
       'Changed original projection');
 const lowerPair=sceneLower.filter(v=>v.group==='Reserve').map(b=>{
   const part=exportMesh(b);
   for(let i=0;i<part.positions.length;i+=3){
     const [x,y,z]=part.positions.slice(i,i+3);
     check(Math.hypot(x,z)<285&&Math.hypot(x,y-162,z)<367.5,'Clipped lower projection');
   }
   return {...part,group:'reserve',color:'#e49b25'};
 });
 check(lowerPair.length===2,'Lost lower comparison');
 return {...record,meshes,high:{...out,color:'#8557bb',group:'reserve'},lowerPair};
"""


def project(pair):
    require(len(pair)==2 and abs(sum(8*prod(v['halfMm']) for v in pair)/1e6-1.90)<1e-9,
            'Unexpected comparison volume')
    archive = read(high.OUTPUT)
    bases = read(high.positions.sides.named.OUTPUT)
    bases['middle'] = read(view.OUTPUT)
    profiles = {r['id']:r for r in read(view.PROFILES)['profiles']}
    sides = read(high.positions.sides.reserve.OUTPUT)
    raised = read(high.elevation.OUTPUT)
    groups = view.pair.scheduled()
    turns = []
    for record,group in zip(bases['middle']['poses'][1:],groups,strict=True):
        scene = group[record['scheduledIndex']]
        require(scene['scheduled'] and scene['group']==record['id'],'Changed turn')
        turns.append(dict(id=record['id'],q=scene['pose']))
    turns.append(dict(id='hand',q=groups[0][high.HAND-2]['pose']))
    layout = view.pair.prior.rows.geometry('LBD',10)
    variants = {}
    for row in sides['rows']:
        name = row['shape']
        ref, = [r for r in raised['rows'] if (r['shape'],r['level'],r['frame'],r['variant'],r['litres'])
                ==(name,'chest','torso','front-compact',sides['reserveL'])]
        code = high.worker(name,sides['sideMm'],row['centresMm'],ref['litres'],ref['standingBox'])
        marker = "return {...record,meshes,additions,high:{...out,color:'#8557bb',group:'reserve'}};"
        require(code.count(marker)==1,'Changed high exporter')
        code = code.replace(marker,'const pair='+json.dumps(pair,allow_nan=False)+';\n'+LOWER)
        inputs = dict(tasks=[profiles[name]],turns=turns,layout=layout)
        data = json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,timeout=60,
                          input=json.dumps(inputs,allow_nan=False),text=True))
        variants[name] = []
        for i,(pose,old) in enumerate(zip(data['poses'],archive[name],strict=True)):
            original = bases[name]['poses'][i]['meshes'] if i<3 else old['meshes'][:-1]
            require(pose['meshes']==original and pose['id']==old['id'] and
                    pose['high']==old['meshes'][-1],'Altered comparison geometry')
            variants[name].append(dict(id=pose['id'],meshes=pose['lowerPair']))
    return variants


def report():
    pins = sources()
    pair = study.representative()
    require(pair==read(study.OUTPUT)['representative'],'Changed lower comparison')
    variants = project(pair)
    require(pins==sources(),'Changed inputs during export')
    return dict(sources=pins,variants=variants)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
