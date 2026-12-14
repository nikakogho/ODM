'use strict';
// The selection uses standing only. Every subsequent frame reuses the same setting.
const fs=require('node:fs'),m=require('../desk/rig-model'),r=require('../desk/rig-panels');
const bands=require('../desk/rig-bands'),curve=require('../desk/belt-curve');
const {steps}=require('../desk/thigh-step'),trial=require('./turn_steps'),direction=require('./turn_direction');
const {inspect,reference}=require('./waist_rims'),{crossingFaces}=require('./rig_audit');
const {poses}=require('../project/rig-poses');
function assess(p,g,scene,rest){
  const v=inspect(p,g,scene,rest),pairs=[];
  for(const part of [...scene.panels,...scene.zones.filter(bands.primary)]){
    if(!v.issues.includes(part.name))continue;
    for(const body of scene.body)if(crossingFaces(part,[body]).length)pairs.push(part.name+' / '+body.name);
  }
  const belt=v.hip.concat(v.upper).map(name=>name+' / Waist');
  const growth=Math.max(...scene.scores.filter((_,i)=>scene.panels[i].family==='lower').map(w=>w.elongation));
  return {harness:v.harness,gear:v.gear,growth,pairs,issues:[...v.issues,...v.detail,...belt]};
}
function replay(p,actions,n,pick){
  const w=curve.reference(p,n),rest={};
  return [m.standing(),...actions].map((q,i)=>{
    const base=r.simulate(p,q,'wrap',{resolution:n,...bands.combined,iterations:12}),g=m.shape(p,q);
    const [left,right]=base.body.filter(v=>v.name.endsWith(' thigh'));
    const row={cross:!!crossingFaces(left,[right]).length};
    for(const [name,t] of [['current',0],['small',steps[pick]],['full',1]]){
      const scene=direction.build(p,q,n,g,t,w,base);
      if(!i)rest[name]=reference(p,scene);
      row[name]=assess(p,g,scene,rest[name]);
    }
    return row;
  });
}
function run(p,frames){
  const pick=trial.choices(p,28).five,actions=[...poses,...frames.map(f=>f.pose)];
  return {pick,28:replay(p,actions,28,pick),56:replay(p,actions,56,pick)};
}
if(require.main===module){
  const {tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,frames))));
}
module.exports={run,replay,assess};
