"""Probe one virtual right hip panel contour in three fixed poses."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_fit_misses as ref

require, read, ROOT = ref.require, ref.read, ref.ROOT
SHIFTS = (0,-.25,.25,.5)
POSES = (0,22,26)
GRIDS = (28,56,112,224)
WORKER = r"""
const boxes=require('./scripts/nine_boxes'),m=require('./desk/rig-model'),curve=require('./desk/belt-curve');
const belt=require('./scripts/nine_waist_arm'),together=require('./scripts/nine_bands_together');
const chest=require('./scripts/nine_chest_dip'),bands=require('./desk/rig-bands');
const {crossingFaces,audit}=require('./scripts/rig_audit');
const {tasks,turns,layout,shifts}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const find=(list,name)=>list.find(v=>v.name===name);
const position=(v,i)=>v.positions.slice(3*i,3*i+3);
function compare(panel,shift){
 const positions=panel.positions.slice();
 for(const [row,weight] of [[3,.25],[4,.75],[5,1],[6,.5]]){
  positions[3*(5*row+3)]+=shift*weight*.5;
  positions[3*(5*row+4)]+=shift*weight;
 }
 const next={...panel,positions};
 let minCos=1,maxEdge=0,area=0,prior=0;
 for(let j=0;j<panel.indices.length;j+=3){
  const ids=panel.indices.slice(j,j+3);
  const edges=v=>ids.map((i,k)=>m.sub(position(v,ids[(k+1)%3]),position(v,i)));
  const before=edges(panel),after=edges(next);
  for(let k=0;k<3;k++)maxEdge=Math.max(maxEdge,Math.abs(m.len(after[k])/m.len(before[k])-1));
  const n=m.cross(before[0],before[1]),z=m.cross(after[0],after[1]);
  minCos=Math.min(minCos,m.dot(n,z)/(m.len(n)*m.len(z)));
  area+=m.len(z);prior+=m.len(n);
 }
 if(!(minCos>0&&positions.length===135&&panel.indices.length===192&&
      positions.every((x,i)=>(i>=15&&i<120)||x===panel.positions[i])))throw Error('Invalid bow or join');
 return {next,minCos,maxEdge,areaChange:Math.abs(area/prior-1)};
}
function run(p){
 const kits=boxes.place(layout,boxes.setting(p)+10),out={};
 for(const n of [28,56]){
  const w=curve.reference(p,n),ref=belt.reference(p,n);
  out[n]=[m.standing(),...turns].map(q=>{
   const g=m.shape(p,q),scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
   const {after:s,error}=together.variants(scene,g,ref);
   if(error>1e-8)throw Error('Unmatched joins');
   const panel=find(s.panels,'R hip');
   const rest=[...s.panels.filter(v=>v!==panel),...s.zones.filter(bands.primary)];
   const other=s.body.filter(v=>v.name!=='R thigh');
   const legs=[28,56,112,224].map(gcount=>find(m.figure(g,gcount,.5,true).body,'R thigh'));
   return shifts.map(shift=>{
    const {next,minCos,maxEdge,areaChange}=compare(panel,shift);
    const a=audit([next],[]);
    if(a.degenerate.length)throw Error('Collapsed panel');
    const conflicts=[];
    if(a.self.length)conflicts.push('self');
    if(crossingFaces(next,rest).length)conflicts.push('harness');
    if(crossingFaces(next,other).length)conflicts.push('other body');
    if(boxes.check(p,q,{body:[],zones:[],panels:[next]},kits).harness.length)conflicts.push('gear');
    return {minCos,maxEdge,areaChange,conflicts,thigh:legs.map(t=>crossingFaces(next,[t]).length)};
   });
  });
 }
 return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pin = ref.sources()
    require(read(ref.OUTPUT)['sources']==pin,'Changed miss screen')
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                    for k in (ref.OUTPUT,'scripts/nine_hip_cell_cases.py')}}


def replay(count=128):
    turns = [r['pose'] for r in ref.prior.step.dip.prior.band.prior.turn_check.hand.inputs()
             if r.get('scheduled') and r['group']=='left-turn']
    require(len(turns)==25,'Wrong motion')
    records = ref.prior.sample()
    args = dict(turns=[turns[i-2] for i in POSES[1:]],layout=ref.d.rows.geometry('LBD',10),shifts=SHIFTS)
    def worker(rows):
        data = dict(args,tasks=[r['profile'] for r in rows])
        result = subprocess.check_output(['node','-e',WORKER],input=json.dumps(data,allow_nan=False),
                                         cwd=ROOT,timeout=150,text=True)
        return json.loads(result)
    with ThreadPoolExecutor(max_workers=3) as pool:
        return [v for batch in pool.map(worker,[records[i:min(i+8,count)] for i in range(0,count,8)])
                for v in batch]


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    pin = sources()
    rows = replay()
    require(len(rows)==128 and pin==sources(),'Missing observations or changed inputs')
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open('x',encoding='utf8') as fp:
        json.dump(dict(sources=pin,rows=rows),fp,allow_nan=False)
