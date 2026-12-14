'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const gear=require('../desk/fixed'),carried=require('../desk/carried'),bands=require('../desk/rig-bands');
const relax=require('../desk/panel-relax'),rims=require('../desk/waist-rims');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {height}=require('../project/belt-joint'),{scores}=require('./share_grid'),{vector}=require('./path_axis');
const {audit}=require('./rig_audit'),source=require('./shoulder_map'),map=require('./belt_map');

function inspect(scene,boxes,targets){
  const upper=scene.panels.filter(p=>p.family==='upper');
  const a=audit(upper,[]);
  if(a.degenerate.length)throw Error('Degenerate panel');
  const hits=a.self.map(k=>k+' / fold');
  const ends=[];
  const all=targets.concat(source.targets(scene.panels));
  for(const [i,p] of upper.entries()){
    const others=all.filter(z=>z.mesh!==p&&!upper.slice(0,i).includes(z.mesh));
    for(const [k,faces] of Object.entries(map.trace(p,others))){
      const label=p.name+' / '+k;
      if(k==='Chest'&&faces.every(j=>j>=56))ends.push(label);
      else hits.push(label);
    }
    for(const [j,box] of boxes.entries())if(carried.crosses(box,p))hits.push(p.name+' / box '+(j+1));
  }
  return {hits,ends};
}
function evaluate(p,g,rest,scene,gearRef,variants){
  const boxes=gear.follow(gearRef,gear.sample(scene),gear.scale(p),true);
  const targets=source.targets([...scene.body,...scene.zones.filter(bands.primary)]);
  const result={},cache={},original=vector(p,scene.panels);
  for(const [key,[method,count]] of Object.entries(variants)){
    const ref=cache[method]??=relax.targets(rest,scene,method);
    const moved=count?relax.solve(scene,g,ref,count):scene;
    const vals=count?vector(p,moved.panels):original;
    const shape=key==='original'||count?inspect(moved,boxes,targets):result.original;
    result[key]={...scores(vals,vector(p,ref)),hits:shape.hits,ends:shape.ends,
      step:Math.max(...moved.panels.filter(t=>t.family==='upper').map(t=>t.step||0))};
  }
  return result;
}
function run(p,frames,n,variants){
  const w=curve.reference(p,n),read=q=>curve.build(p,q,w,height,n);
  const rest=read(m.standing()),gearRef=gear.reference(p,rest);
  return frames.map(q=>evaluate(p,m.shape(p,q),rest,read(q),gearRef,variants));
}
if(require.main===module){
  const {tasks,frames,n,variants,mode}=JSON.parse(fs.readFileSync(0,'utf8'));
  const jobs=tasks.map(task=>mode==='recorded'?run(profiles.find(p=>p.id===task.id),
    frames.slice(task.start,task.end),n,variants):run(task,frames||poses,n,variants));
  process.stdout.write(JSON.stringify(jobs));
}
module.exports={inspect,evaluate,run};
