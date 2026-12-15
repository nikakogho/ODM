"""Append two inert volume envelopes without changing any existing display mesh."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_named_views as named, nine_reserve as reserve

ROOT, read, require, view = named.ROOT, named.read, named.require, named.view
OUTPUT = 'project/nine-reserve-view.json'
COLOR = '#ae365e'


def sources():
    pins = named.sources()
    require(read(named.OUTPUT)['sources']==pins,'Stale profile views')
    control = reserve.sources()
    require(read(reserve.OUTPUT)['sources']==control,'Stale volume comparison')
    for key,value in control.items():
        require(pins.setdefault(key,value)==value,'Conflicting pin '+key)
    for key in (named.OUTPUT,reserve.OUTPUT,'scripts/nine_reserve_view.py'):
        pins[key] = sha256((ROOT/key).read_bytes()).hexdigest()
    return pins


OVERLAY = r"""
 const extra=cubes(p,q).map((box,index)=>{
   const centre=m.mul(box.center,p.stature/640);
   check(centre.every((x,i)=>Math.abs(x-centresMm[index][i])<1e-7),'Moved pelvis centre');
   const part=envelope({...box,index,reserve:true});
   return {...part,group:'Reserve',name:(index?'Right':'Left')+' reserve'};
 });
 // Run the same centring code on the combined scene. Reject any change to
 // the original unrounded geometry as well as the archived rounded meshes.
 const base=panels.view({...s,panels:changed,zones,scores:[]});
 const combined=panels.view({...s,panels:changed,zones:[...zones,...extra],scores:[]});
 const existing=combined.filter(b=>b.group!=='Reserve');
 check(JSON.stringify(existing)===JSON.stringify(base),'Overlay changed display transform');
 const meshes=existing.map(exportMesh);
 const additions=combined.filter(b=>b.group==='Reserve').map(b=>{
   const out=exportMesh(b);
   for(let i=0;i<out.positions.length;i+=3){
     const [x,y,z]=out.positions.slice(i,i+3);
     check(Math.hypot(x,z)<285&&Math.hypot(x,y-162,z)<367.5,'Projected cube bounds');
   }
   return {...out,color:'#ae365e',group:'reserve'};
 });
 check(additions.length===2,'Missing volume pair');
"""


def worker(profile,side,centres):
    rule = reserve.WORKER.split('function cubes(p,q){')[1].split('function run(p){')[0]
    code = view.WORKER
    changes = [
        ("p.id==='middle'",'p.id==='+json.dumps(profile)),
        ('function envelope(box){',f'const sideMm={side},centresMm={json.dumps(centres)};\n'
         +'function cubes(p,q){'+rule+'function envelope(box){'),
        ('item=kits[index]',"item=box.reserve?{key:'reserve',mm:[sideMm,sideMm,sideMm]}:kits[index]"),
        ('const meshes=panels.view({...s,panels:changed,zones,scores:[]}).map(exportMesh);',OVERLAY),
        ('return {...record,meshes};','return {...record,meshes,additions};')]
    for old,new in changes:
        require(code.count(old)==1,'Changed exporter '+old)
        code = code.replace(old,new)
    return code


def report():
    pins = sources()
    controls,views = read(reserve.OUTPUT),read(named.OUTPUT)
    views['middle'] = read(view.OUTPUT)
    profiles = {p['id']:p for p in read(view.PROFILES)['profiles']}
    turns = []
    for record,group in zip(views['middle']['poses'][1:],view.pair.scheduled(),strict=True):
        pose = group[record['scheduledIndex']]
        require(pose['group']==record['id'] and pose['scheduled'],'Changed scheduled turn')
        turns.append(dict(q=pose['pose'],**{k:v for k,v in record.items() if k!='meshes'}))
    layout = view.pair.prior.rows.geometry('LBD',10)
    result = {}
    for record in controls['rows']:
        name = record['shape']
        code = worker(name,controls['sideMm'],record['centresMm'])
        inputs = dict(tasks=[profiles[name]],layout=layout,turns=turns)
        exported = json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,timeout=60,
                              input=json.dumps(inputs,allow_nan=False),text=True))
        require(exported['planeMm']==views[name]['planeMm']==record['planeMm'],'Wrong plane')
        result[name] = []
        for pose,base in zip(exported['poses'],views[name]['poses'],strict=True):
            additions = pose.pop('additions')
            require(pose==base,'Changed original meshes')
            require(all(v['color']==COLOR and v['group']=='reserve' for v in additions),
                    'Wrong highlight')
            result[name].append(dict(id=pose['id'],meshes=additions))
    require(set(result)==set(reserve.SHAPES) and pins==sources(),'Incomplete or stale overlay')
    return dict(sources=pins,**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
