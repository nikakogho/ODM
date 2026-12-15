"""Evaluate 25 left and 24 right turn records with independent hip panel choices."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_hip_joint as joint

ROOT,read,require = joint.ROOT,joint.read,joint.require
prior = joint.fit.prior
VARIANTS = ('baseline','right','paired')
original = joint.hip.pilot.WORKER
curve = original[original.index('function compare'):original.index('function run')]
curve = curve.replace('5*row+3','5*row+(shift<0?1:3)').replace('5*row+4','5*row+(shift<0?0:4)')
WORKER = curve + r"""
const boxes=require('./scripts/nine_boxes'),m=require('./desk/rig-model'),curve=require('./desk/belt-curve');
const belt=require('./scripts/nine_waist_arm'),together=require('./scripts/nine_bands_together');
const chest=require('./scripts/nine_chest_dip'),bands=require('./desk/rig-bands');
const {crossingFaces,audit}=require('./scripts/rig_audit');
const {trace}=require('./scripts/belt_map'),{targets}=require('./scripts/shoulder_map');
const {tasks,turns,layout}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const find=(list,name)=>list.find(v=>v.name===name);
const position=(v,i)=>v.positions.slice(3*i,3*i+3);
function run(p){
 const plane=boxes.setting(p)+10, kits=boxes.place(layout,plane);
 const out={plane,minCos:1,maxEdge:0,maxAreaChange:0};
 for(const n of [28,56]){
  const w=curve.reference(p,n),ref=belt.reference(p,n);
  out[n]=[m.standing(),...turns].map(q=>{
   const g=m.shape(p,q),scene=chest.change(boxes.drawing(p,q,n,w,.5),g,10.5).scene;
   const {after:s,error}=together.variants(scene,g,ref);
   if(error>1e-8)throw Error('Unmatched joins');
   const original=together.measure(p,q,s,kits);
   const other=s.panels.filter(v=>!v.name.endsWith(' hip'));
   const rest=targets([...s.body,...other,...s.zones.filter(bands.primary)]);
   const probes=[112,224].map(h=>m.figure(g,h,.5,true).body);
   const arms={}, base=original.harness.filter(label=>!label.includes(' hip'));
   const gear=original.equipment.filter(label=>!label.endsWith(' hip'));
   for(const side of ['L','R']){
    const panel=find(s.panels,side+' hip'), thigh=side+' thigh';
    const {next,minCos,maxEdge,areaChange}=compare(panel,side==='R'?.5:-.5);
    out.minCos=Math.min(out.minCos,minCos);
    out.maxEdge=Math.max(out.maxEdge,maxEdge);
    out.maxAreaChange=Math.max(out.maxAreaChange,areaChange);
    arms[side]=[panel,next].map(part=>{
     const check=audit([part],[]);
     if(check.degenerate.length)throw Error('Collapsed panel');
     const labels=Object.keys(trace(part,rest)).map(v=>part.name+' / '+v);
     if(check.self.length)labels.push(part.name+' / fold');
     const fine=probes.map(body=>crossingFaces(part,[find(body,thigh)]).length>0);
     const hits=boxes.check(p,q,{body:[],zones:[],panels:[part]},kits).harness;
     return {part,labels,fine,gear:hits.map(([i,name])=>'Box '+i+' / harness / '+name)};
    });
   }
   return [[0,0],[0,1],[1,1]].map(([l,r],k)=>{
    const a=arms.L[l],b=arms.R[r],labels=[...base,...a.labels,...b.labels];
    if(crossingFaces(a.part,[b.part]).length)labels.push('L hip / R hip');
    const eq=(x,y)=>JSON.stringify([...x].sort())===JSON.stringify([...y].sort());
    const hits=[...gear,...a.gear,...b.gear];
    if(k===0&&(!eq(labels,original.harness)||!eq(hits,original.equipment)))
      throw Error('Original panel masks changed '+JSON.stringify([labels,original.harness,hits,original.equipment]));
    return {labels,hits,L:a.fine,R:b.fine};
   });
  });
 }
 return out;
}
process.stdout.write(JSON.stringify(tasks.map(run)));
"""


def sources():
    pin = joint.sources()
    require(read(joint.OUTPUT)['sources']==pin,'Changed original adjustment')
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
                    (joint.OUTPUT,'scripts/nine_turn_pair_cases.py')}}


def scheduled():
    records = prior.step.dip.prior.band.prior.turn_check.hand.inputs()
    groups = [[r for r in records if r.get('scheduled') and r['group']==key]
              for key in ('left-turn','right-turn')]
    require(list(map(len,groups))==[25,24], 'Different turn sample')
    return groups


def generate(folder):
    pin = sources()
    left,right = scheduled()
    step, = [r for r in read('project/rig-poses.json')['poses'] if r['id']=='right-step']
    records = prior.sample()
    args = dict(turns=[step,*[r['pose'] for r in left+right]],layout=prior.rows.geometry('LBD',10))
    folder.mkdir()
    def worker(start):
        group = records[start:start+4]
        data = dict(args,tasks=[r['profile'] for r in group])
        result = json.loads(subprocess.check_output(['node','-e',WORKER],input=json.dumps(data,allow_nan=False),
                                                   cwd=ROOT,timeout=300,text=True))
        require(len(result)==len(group),'Missing output')
        with (folder/f'{start}.json').open('x',encoding='utf8') as fp:
            json.dump(result,fp,allow_nan=False,separators=(',',':'))
        print(start,flush=True)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(worker,range(0,128,4)))
    require(pin==sources(),'Changed inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
