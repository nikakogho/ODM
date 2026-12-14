'use strict';
// Only the thigh sections, bands and hip panels follow the optional axial rotation.
const fs=require('node:fs'),m=require('../desk/rig-model'),r=require('../desk/rig-panels');
const step=require('../desk/thigh-step'),trial=require('./turn_steps'),{rotate}=require('./hip_cases');
const curve=require('../desk/belt-curve'),rims=require('../desk/waist-rims');
const {height}=require('../project/belt-joint'),{crossingFaces}=require('./rig_audit');
const shape=require('../desk/shoulder-shape');
function build(p,q,n,g,t,weights,base){
  const rest=step.seeds(m.shape(p,m.standing()),t),moving=step.seeds(g,t);
  const input=step.endpoints(g,n);
  const panels=base.panels.map((z,i)=>{
    if(!moving[i])return z;
    const positions=moving[i].flat(2);
    r.relax(positions,r.lengths(rest[i]),12,null);
    return {...z,positions,score:undefined};
  });
  const raw={body:input.figure.body,zones:step.bands(input,t),panels};
  return curve.change(shape.apply(rims.build(raw,g,true),g,'medium'),weights,height);
}
function run(p,{poses,turns}){
  const choice=trial.choices(p,28).five,weights=Object.fromEntries([28,56].map(n=>[n,curve.reference(p,n)]));
  const out={};
  for(const [k,q] of Object.entries(poses)){
    const fixed=m.shape(p,q);
    for(const [variant,g] of [['fixed',fixed],['weighted',rotate(fixed,turns[k])]]){
      const item=out[k+'-'+variant]={};
      for(const n of [28,56]){
        const base=r.simulate(p,q,'wrap',{resolution:n,drop:.25,matchGap:true,iterations:12});
        const scenes=[0,choice,4].map(j=>build(p,q,n,g,step.steps[j],weights[n],base));
        const [l,right]=scenes[0].body.filter(z=>z.name.endsWith(' thigh'));
        item[n]={thighs:!!crossingFaces(l,[right]).length,cases:scenes.map(trial.score)};
      }
    }
  }
  return out;
}
if(require.main===module){
  const {tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,frames[0]))));
}
module.exports={build,run};
