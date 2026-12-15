"""One inert matched-volume control at the existing pelvis-side drawing positions."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import cbrt
from pathlib import Path
import subprocess

from scripts import nine_turn_pair as pair, nine_volume as volume

read,ROOT,require = pair.read,pair.ROOT,pair.require
OUTPUT = 'project/nine-reserve.json'
SHAPES = ('short','middle','tall')
WORKER = pair.cases.curve + r"""
const m=require('./desk/rig-model'),curve=require('./desk/belt-curve');
const belt=require('./scripts/nine_waist_arm'),together=require('./scripts/nine_bands_together');
const chest=require('./scripts/nine_chest_dip'),bands=require('./desk/rig-bands');
const boxes=require('./scripts/nine_boxes'),carried=require('./desk/carried');
const divided=require('./desk/divided-boxes');
const {tasks,turns,layout,sideMm}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const position=(v,i)=>v.positions.slice(3*i,3*i+3);
function overlap(a,b){
 const directions=[...a.axes,...b.axes,...a.axes.flatMap(x=>b.axes.map(y=>m.cross(x,y)))];
 for(const axis of directions){
  if(m.len(axis)<=1e-9)continue;
  const t=m.unit(axis);
  const reach=box=>box.axes.reduce((r,v,k)=>r+Math.abs(m.dot(v,t))*box.half[k],0);
  if(Math.abs(m.dot(m.sub(a.center,b.center),t))>=reach(a)+reach(b)-1e-7)return false;
 }
 return true;
}
function cubes(p,q){
 const g=m.shape(p,q),h=sideMm*320/p.stature;
 // Reuse the side rule's lateral offset and both remaining centre coordinates.
 return carried.boxes(g,'sides').map((v,i)=>{
  const x=(i?1:-1)*(Math.max(g.W,g.P)+10+h);
  if(Math.abs(v.center[0]+(i?1:-1)*(h-17)-x)>1e-8)throw Error('Changed side rule');
  return {...v,center:[x,v.center[1],v.center[2]],half:[h,h,h]};
 });
}
function run(p){
 const base=m.standing(),planeMm=boxes.setting(p)+10,kits=boxes.place(layout,planeMm);
 const mm=p.stature/640, pair=cubes(p,base);
 if(overlap(...pair))throw Error('Overlapping control');
 const out={shape:p.id,planeMm,centresMm:pair.map(v=>m.mul(v.center,mm)),
            spanMm:(pair[1].center[0]-pair[0].center[0])*mm+sideMm};
 for(const n of [28,56]){
  const w=curve.reference(p,n),ref=belt.reference(p,n);
  out[n]=[base,...turns].map(q=>{
   if(JSON.stringify(cubes(p,q))!==JSON.stringify(pair))throw Error('Moved local frame');
   const g=m.shape(p,q),scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
   const {after:s,error}=together.variants(scene,g,ref);
   if(error>1e-8)throw Error('Unmatched joins');
   const fixed=s.panels.map(v=>v.name==='R hip'?compare(v,.5).next:v);
   const harness=[...fixed,...s.zones.filter(bands.primary)];
   const gear=divided.boxes(p,q,kits),hits=[];
   if(gear.length!==9)throw Error('Changed inventory');
   const x=s.body.flatMap(z=>z.positions.filter((v,k)=>k%3===0));
   for(const [i,cube] of pair.entries()){
    const prefix=i?'R / ':'L / ';
    for(const [kind,targets] of [['body',s.body],['harness',harness]])
     for(const v of targets)if(carried.crosses(cube,v))hits.push(prefix+kind+' / '+v.name);
    for(const b of gear)if(overlap(cube,b))hits.push(prefix+'gear / '+b.index);
   }
   const lo=mm*Math.min(...x),hi=mm*Math.max(...x);
   return {hits,widthMm:hi-lo,excessMm:Math.max(hi,out.spanMm/2)-Math.min(lo,-out.spanMm/2)-(hi-lo)};
  });
 }
 return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pin = {}
    for study in (pair,volume):
        current = study.sources()
        require(current==read(study.OUTPUT)['sources'],'Changed inputs')
        for k,v in current.items():
            require(pin.setdefault(k,v)==v,'Conflicting input '+k)
    for k in (pair.OUTPUT,volume.OUTPUT,'project/rig-profiles.json','desk/carried.js',
              'desk/divided-boxes.js','scripts/nine_reserve.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def summarize(hits):
    require(len(hits)==51,'Incomplete poses')
    count = Counter(k for scene in hits for k in scene)
    def total(kind):
        return sum(any(label.split(' / ')[1]==kind for label in scene) for scene in hits)
    return dict(standing=sorted(hits[0]),poses=sum(map(bool,hits)),body=total('body'),
                harness=total('harness'),gear=total('gear'),old=sum(map(bool,hits[:27])),
                right=sum(map(bool,hits[27:])),byName=dict(sorted(count.items())),
                persistent=sorted(k for k in hits[0] if count[k]==51),
                laterOnly=sorted(set(count)-hits[0]))


def row(p,item):
    views = {g:[set(r['hits']) for r in item[g]] for g in ('28','56')}
    for k in ('either','both'):
        views[k] = [a|b if k=='either' else a&b for a,b in zip(views['28'],views['56'],strict=True)]
    widths = [v['widthMm'] for v in item['56']]
    excess = [v['excessMm'] for v in item['56']]
    require(item['shape']==p['id'] and min(widths)>0 and min(excess)>-1e-8,'Changed drawing or spread')
    return dict(shape=p['id'],statureMm=p['stature'],hipWidthMm=p['hipWidth'],waistWidthMm=p['waistWidth'],
                planeMm=item['planeMm'],centresMm=item['centresMm'],spanMm=item['spanMm'],
                standingBodyMm=widths[0],bodyRangeMm=[min(widths),max(widths)],
                standingExtraMm=excess[0],extraRangeMm=[min(excess),max(excess)],
                widerPoses=sum(v>1e-7 for v in excess),
                byMesh={g:summarize(v) for g,v in views.items()})


def report():
    pin = sources()
    reserve, = [x for x in read(volume.OUTPUT)['rows'] if x['carriedM']==50]
    litres = reserve['maxReserveL']
    side = cbrt(litres*1e6/2)
    profiles = {p['id']:p for p in read('project/rig-profiles.json')['profiles']}
    selected = [profiles[k] for k in SHAPES]
    left,right = pair.cases.scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    args = dict(tasks=selected,turns=[step,*[r['pose'] for r in left+right]],sideMm=side,
                layout=pair.cases.prior.rows.geometry('LBD',10))
    records = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(args,allow_nan=False),
                                                 cwd=ROOT,timeout=150,text=True))
    rows = [row(p,v) for p,v in zip(selected,records,strict=True)]
    require(pin==sources(),'Changed model')
    return dict(sources=pin,reserveL=litres,sideMm=side,poses=51,rows=rows,
                scope='One illustrative pair of inert cubes in pelvis coordinates, constant volume '
                      'on all drawings. Standard chest contour and right hip change. '
                      'Full body width includes arms, using the 56 mesh in each pose.',
                physicalFit=None,loadedMotion=None,materialResponse=None,installation=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
