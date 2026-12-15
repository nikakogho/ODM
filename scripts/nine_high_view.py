"""Project the nominal torso-fixed chest box and a recorded hand crossing."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_elevation as elevation, nine_position_view as positions

ROOT, read, require, view = positions.ROOT, positions.read, positions.require, positions.view
OUTPUT = 'project/nine-high-view.json'
HAND = 18  # standing and right step precede the scheduled left turns


def sources():
    pins = positions.sources()
    require(read(positions.OUTPUT)['sources']==pins,'Changed position overlays')
    current = elevation.sources()
    require(read(elevation.OUTPUT)['sources']==current,'Changed height model')
    for key,digest in current.items():
        require(pins.setdefault(key,digest)==digest,'Different source '+key)
    for key in (positions.OUTPUT,elevation.OUTPUT,'scripts/nine_high_view.py'):
        pins[key] = sha256((ROOT/key).read_bytes()).hexdigest()
    return pins


HIGH = r"""
 const follow=require('./scripts/nine_follow');
 const high=elevated(p,'front-compact',litres,q,'torso','chest');
 const mm=high.half.map(x=>2*x*p.stature/640);
 check(mm.every(v=>Math.abs(v-Math.cbrt(litres*1e6))<1e-7),'Wrong nominal size');
 const local=g.spine.point(0,g.H,standingBox.center[2]);
 check(m.len(m.sub(local,high.center))<1e-8,'Wrong torso offset');
 for(const [i,axis] of [g.spine.x,g.spine.y,g.spine.z].entries()){
   check(m.len(m.sub(axis,high.axes[i]))<1e-8,'Wrong torso orientation');
 }
 if(record.id==='stand')check(m.len(m.sub(high.center,standingBox.center))<1e-8,'Moved box');
 if(record.id==='hand'){
   for(const n of [28,56]){
     const body=n===28?s.body:boxes.drawing(p,q,n,curve.reference(p,n),.5).body;
     const hand=body.filter(part=>part.name==='L hand');
     check(hand.length===1&&carried.crosses(high,hand[0]),'Missing left-hand crossing');
   }
 }
 const extra={...envelope({...high,index:0,reserve:true,mm}),name:'High reserve',group:'Reserve'};
 const sceneHigh=panels.view({...s,panels:changed,zones:[...zones,extra],scores:[]});
 check(JSON.stringify(sceneHigh.filter(b=>b.group!=='Reserve'))===JSON.stringify(original),
       'Changed high-view transform');
 const projected=sceneHigh.filter(b=>b.group==='Reserve');
 check(projected.length===1,'Expected one volume');
 const out=exportMesh(projected[0]);
 for(let i=0;i<out.positions.length;i+=3){
   const [x,y,z]=out.positions.slice(i,i+3);
   check(Math.hypot(x,z)<285&&Math.hypot(x,y-162,z)<367.5,'High-view projection');
 }
 return {...record,meshes,additions,high:{...out,color:'#8557bb',group:'reserve'}};
"""


def worker(name,side,centres,litres,standing):
    code = positions.worker(name,side,centres)
    rule = elevation.TRANSFORM[elevation.TRANSFORM.index('function elevated'):]
    old = 'return {...record,meshes,additions};'
    require(code.count(old)==1,'Changed exporter')
    return code.replace(old,f'const litres={litres},standingBox={json.dumps(standing)};\n'+rule+HIGH)


def report():
    pin = sources()
    controls = read(positions.sides.reserve.OUTPUT)
    prior = read(positions.OUTPUT)['variants']
    prior['sides'] = read(positions.sides.OUTPUT)
    cases = read(elevation.OUTPUT)
    require(controls['reserveL']==cases['reserveL'] and cases['poses']==51,'Changed volume or poses')
    views = read(positions.sides.named.OUTPUT)
    views['middle'] = read(view.OUTPUT)
    profiles = {p['id']:p for p in read(view.PROFILES)['profiles']}
    turns = []
    groups = view.pair.scheduled()
    for record,group in zip(views['middle']['poses'][1:],groups,strict=True):
        pose = group[record['scheduledIndex']]
        require(pose['group']==record['id'] and pose['scheduled'],'Changed scheduled turn')
        turns.append(dict(q=pose['pose'],**{k:v for k,v in record.items() if k!='meshes'}))
    hand = groups[0][HAND-2]
    require(hand['group']=='left-turn' and hand['scheduled'],'Wrong crossing pose')
    turns.append(dict(id='hand',q=hand['pose']))
    layout = view.pair.prior.rows.geometry('LBD',10)
    result = {}
    for record in controls['rows']:
        name = record['shape']
        row, = [r for r in cases['rows'] if (r['shape'],r['level'],r['frame'],r['variant'],r['litres'])
                ==(name,'chest','torso','front-compact',controls['reserveL'])]
        require(HAND in row['hitPoseIndices']['both'],'Missing recorded crossing')
        code = worker(name,controls['sideMm'],record['centresMm'],row['litres'],row['standingBox'])
        inputs = dict(tasks=[profiles[name]],layout=layout,turns=turns)
        data = json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,timeout=60,
                          input=json.dumps(inputs,allow_nan=False),text=True))
        require(data['planeMm']==views[name]['planeMm'] and len(data['poses'])==4,'Changed view')
        result[name] = []
        for i,pose in enumerate(data['poses']):
            alternatives,high = pose.pop('additions'),pose.pop('high')
            require(set(alternatives)==set(prior),'Missing alternative')
            if i<3:
                require(pose==views[name]['poses'][i] and
                        all(prior[k][name][i]==dict(id=pose['id'],meshes=v)
                            for k,v in alternatives.items()),'Changed control mesh')
                result[name].append(dict(id=pose['id'],meshes=[high]))
            else:
                require(pose['id']=='hand' and len(pose['meshes'])==47,'Incomplete crossing view')
                result[name].append(dict(id='hand',meshes=[*pose['meshes'],high],
                                         alternatives=alternatives))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
