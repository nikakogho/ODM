"""Render alternative inert positions in the unchanged three-profile viewer frames."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_reserve_view as sides

ROOT, read, require, view = sides.ROOT, sides.read, sides.require, sides.view
OUTPUT = 'project/nine-position-view.json'
VARIANTS = ('front-compact','front-wide','rear-compact','rear-wide')


def sources():
    pins = sides.sources()
    require(read(sides.OUTPUT)['sources']==pins,'Stale side control')
    for name in (sides.OUTPUT,'scripts/nine_place.js','scripts/nine_position_view.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pins


OVERLAY = r"""
 const placement=require('./scripts/nine_place');
 const original=panels.view({...s,panels:changed,zones,scores:[]});
 const meshes=original.map(exportMesh), additions={};
 for(const variant of placement.variants){
   const control=variant==='sides';
   const inputs=placement.boxes(p,variant);
   check(inputs.length===(control?2:1),'Missing occupancy');
   const extra=inputs.map((box,index)=>{
     const {center,half}=box;
     const mm=half.map(h=>h*2*p.stature/640);
     const volume=mm.reduce((v,x)=>v*x,1);
     check(Math.abs(volume*inputs.length-2*sideMm**3)<1e-6,'Occupancy volume');
     if(control){
       check(center.every((x,i)=>Math.abs(x*p.stature/640-centresMm[index][i])<1e-7),
             'Changed sides');
     }else{
       const standing=m.shape(p,m.standing()),sign=variant.startsWith('front')?1:-1;
       const expected=Math.max(standing.D,standing.Q,standing.B)+10;
       check(center[0]===0&&center[1]===standing.h+5&&
             Math.abs(sign*center[2]-half[2]-expected)<1e-8,'Wrong alternative centre');
       check(half[0]/half[2]===(variant.endsWith('wide')?4:1),'Changed aspect');
     }
     const part=envelope({...box,index,reserve:true,mm});
     return {...part,group:'Reserve',name:control?(index?'Right reserve':'Left reserve'):variant};
   });
   const combined=panels.view({...s,panels:changed,zones:[...zones,...extra],scores:[]});
   const existing=combined.filter(b=>b.group!=='Reserve');
   check(JSON.stringify(existing)===JSON.stringify(original),'Changed original transform');
   additions[variant]=combined.filter(b=>b.group==='Reserve').map(b=>{
     const out=exportMesh(b);
     for(let i=0;i<out.positions.length;i+=3){
       const [x,y,z]=out.positions.slice(i,i+3);
       check(Math.hypot(x,z)<285&&Math.hypot(x,y-162,z)<367.5,'Clipped projection');
     }
     return {...out,color:control?'#ae365e':'#8557bb',group:'reserve'};
   });
 }
"""


def worker(name,side,centres):
    code = sides.worker(name,side,centres)
    for old,new in ((sides.OVERLAY,OVERLAY),('mm:[sideMm,sideMm,sideMm]','mm:box.mm')):
        require(code.count(old)==1,'Changed control exporter')
        code = code.replace(old,new)
    return code


def report():
    pins = sources()
    controls,views = read(sides.reserve.OUTPUT),read(sides.named.OUTPUT)
    prior = read(sides.OUTPUT)
    views['middle'] = read(view.OUTPUT)
    profiles = {p['id']:p for p in read(view.PROFILES)['profiles']}
    turns = []
    for record,group in zip(views['middle']['poses'][1:],view.pair.scheduled(),strict=True):
        pose = group[record['scheduledIndex']]
        require(pose['group']==record['id'] and pose['scheduled'],'Changed turn')
        turns.append(dict(q=pose['pose'],**{k:v for k,v in record.items() if k!='meshes'}))
    variants = {key:{} for key in VARIANTS}
    layout = view.pair.prior.rows.geometry('LBD',10)
    for record in controls['rows']:
        name = record['shape']
        code = worker(name,controls['sideMm'],record['centresMm'])
        inputs = dict(tasks=[profiles[name]],layout=layout,turns=turns)
        exported = json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,timeout=60,
                              input=json.dumps(inputs,allow_nan=False),text=True))
        require(exported['planeMm']==views[name]['planeMm']==record['planeMm'],'Wrong plane')
        for pose,base,control in zip(exported['poses'],views[name]['poses'],prior[name],strict=True):
            extras = pose.pop('additions')
            require(pose==base and dict(id=pose['id'],meshes=extras.pop('sides'))==control,
                    'Changed base or side overlay')
            require(set(extras)==set(VARIANTS),'Missing alternative')
            for variant,meshes in extras.items():
                part, = meshes
                require(part['group']=='reserve' and part['color']=='#8557bb','Wrong highlight')
                variants[variant].setdefault(name,[]).append(dict(id=pose['id'],meshes=meshes))
    require(pins==sources(),'Changed view inputs')
    return dict(sources=pins,variants=variants)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
