"""Overlay the tested grid box, plus a full scene for the intervening conflict."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_high_view as high, nine_box_frames as frames

ROOT, read, require, view = high.ROOT, high.read, high.require, high.view
OUTPUT = 'project/nine-box-view.json'


def sources():
    pins = high.sources()
    require(read(high.OUTPUT)['sources']==pins,'Changed chest views')
    for key in (frames.witness.OUTPUT,frames.OUTPUT):
        for source,digest in read(key)['sources'].items():
            require(pins.setdefault(source,digest)==digest,'Conflicting source '+source)
    for name in (frames.witness.OUTPUT,frames.OUTPUT,high.OUTPUT,'scripts/nine_box_view.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    for source,digest in pins.items():
        require(sha256((ROOT/source).read_bytes()).hexdigest()==digest,'Changed source '+source)
    return pins


BOX = r"""
 const unit=high.half[0]/6;
 const {lo,hi}=tested;
 const center=carried.world(high,lo.map((x,k)=>((x+hi[k])/2-[16,12,6][k])*unit));
 const box={axes:high.axes,center,half:lo.map((x,k)=>(hi[k]-x)*unit/2)};
 const lengths=box.half.map(v=>v*p.stature/320);
 check(Math.abs(lengths.reduce((a,b)=>a*b,1)/1e6-tested.litres)<1e-9,'Wrong box volume');
 const expect=record.id==='conflict'?['R hand','R thumb']:[];
 for(const n of [28,56]){
   const body=n===28?s.body:m.figure(g,n,.5,true).body;
   const hits=body.filter(v=>carried.crosses(box,v)).map(v=>v.name).sort();
   check(JSON.stringify(hits)===JSON.stringify(expect),'Unexpected overlap '+hits);
 }
 const shape={...envelope({...box,index:0,reserve:true,mm:lengths}),name:'Tested box',group:'Reserve'};
 const drawn=panels.view({...s,panels:changed,zones:[...zones,shape],scores:[]});
 check(JSON.stringify(drawn.filter(v=>v.group!=='Reserve'))===JSON.stringify(original),
       'Changed projection');
 const [part]=drawn.filter(v=>v.group==='Reserve');
 const overlay={...exportMesh(part),group:'reserve',color:'#148276'};
 for(let i=0;i<overlay.positions.length;i+=3){
   const [x,y,z]=overlay.positions.slice(i,i+3);
   check(Math.hypot(x,z)<285&&Math.hypot(x,y-162,z)<367.5,'Clipped overlay');
 }
 return {...record,meshes,additions,high:{...out,color:'#8557bb',group:'reserve'},overlay};
"""


def export(name,turns,layout,profile,control,raised,box):
    code = high.worker(name,control['sideMm'],control['centresMm'],
                       raised['litres'],raised['standingBox'])
    previous = "return {...record,meshes,additions,high:{...out,color:'#8557bb',group:'reserve'}};"
    require(code.count(previous)==1,'Changed chest exporter')
    code = code.replace(previous,'const tested='+json.dumps(box)+';\n'+BOX)
    inputs = dict(tasks=[profile],turns=turns,layout=layout)
    return json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,timeout=60,
                      input=json.dumps(inputs,allow_nan=False),text=True))['poses']


def report():
    pins = sources()
    box = read(frames.witness.OUTPUT)['box']
    require(box==frames.witness.choose(),'Different grid box')
    found = read(frames.OUTPUT)['found']
    conflict = frames.records()[found['index']]
    require((found['shape'],found['clip'],found['frame'])==('short','01_02',790) and
            (conflict['clip'],conflict['frame'])==('01_02',790) and
            frames.witness.field.transfer.digest(conflict['pose'])==found['poseDigest'],
            'Changed conflict frame')
    bases = read(high.positions.sides.named.OUTPUT)
    bases['middle'] = read(view.OUTPUT)
    archive = read(high.OUTPUT)
    profiles = {p['id']:p for p in read(view.PROFILES)['profiles']}
    controls = read(high.positions.sides.reserve.OUTPUT)
    cases = read(high.elevation.OUTPUT)
    groups = view.pair.scheduled()
    turns = []
    for record,group in zip(bases['middle']['poses'][1:],groups,strict=True):
        sample = group[record['scheduledIndex']]
        require(sample['group']==record['id'] and sample['scheduled'],'Different turn')
        turns.append(dict(id=record['id'],q=sample['pose']))
    turns.append(dict(id='hand',q=groups[0][high.HAND-2]['pose']))
    layout = view.pair.prior.rows.geometry('LBD',10)
    variants,scene = {},None
    for row in controls['rows']:
        name = row['shape']
        raised, = [r for r in cases['rows'] if (r['shape'],r['level'],r['frame'],r['variant'],r['litres'])
                   ==(name,'chest','torso','front-compact',controls['reserveL'])]
        samples = turns+[dict(id='conflict',q=conflict['pose'])] if name=='short' else turns
        projected = export(name,samples,layout,profiles[name],
                           dict(row,sideMm=controls['sideMm']),raised,box)
        if name=='short':
            last = projected.pop()
            require(last['id']=='conflict' and len(last['meshes'])==47,'Missing frame')
            meshes = last['meshes']
            for mesh in meshes:
                if mesh['name'] in ('R hand','R thumb'):
                    mesh['color'] = '#cd452b'
            scene = dict(id='conflict',profile=name,clip=conflict['clip'],frame=conflict['frame'],
                         meshes=[*meshes,last['overlay']])
        variants[name] = []
        for i,(pose,prior) in enumerate(zip(projected,archive[name],strict=True)):
            base = bases[name]['poses'][i]['meshes'] if i<3 else prior['meshes'][:-1]
            require(pose['id']==prior['id'] and pose['meshes']==base and
                    pose['high']==prior['meshes'][-1],'Changed original geometry')
            variants[name].append(dict(id=pose['id'],meshes=[pose['overlay']]))
    require(scene is not None and pins==sources(),'Missing or stale comparison')
    return dict(sources=pins,variants=variants,conflict=scene)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
