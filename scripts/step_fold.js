'use strict';
// Rebuild just the implicated sample on a finer body grid and vary the solver passes.
const fs=require('node:fs'),m=require('../desk/rig-model'),panels=require('../desk/rig-panels');
const step=require('../desk/thigh-step'),{audit,crossingFaces}=require('./rig_audit');
const {build}=require('./turn_direction'),curve=require('../desk/belt-curve'),rim=require('../desk/waist-rims');
const shape=require('../desk/shoulder-shape'),{height}=require('../project/belt-joint');
function check(p,q,n){
  const g=m.shape(p,q),w=curve.reference(p,n),s=m.shape(p,m.standing());
  const base=panels.simulate(p,q,'wrap',{iterations:12,resolution:n,drop:.25,matchGap:true});
  const [left,right]=base.body.filter(z=>z.name.endsWith(' thigh'));
  const out={cross:!!crossingFaces(left,[right]).length};
  const ends=step.endpoints(g,n);
  for(const t of step.steps){
    const expected=build(p,q,n,g,t,w,base).panels.find(z=>z.name==='L hip');
    const rest=step.seeds(s,t),moving=step.seeds(g,t);
    const key=String(t);
    out[key]={};
    for(const count of [0,6,12,24,48,96]){
      const parts=base.panels.map((z,i)=>{
        if(!moving[i])return z;
        const positions=moving[i].flat(2);
        panels.relax(positions,panels.lengths(rest[i]),count,null);
        return {...z,positions,score:undefined};
      });
      const raw={panels:parts,body:base.body,zones:step.bands(ends,t)};
      const scene=curve.change(shape.apply(rim.build(raw,g,true),g,'medium'),w,height);
      const panel=scene.panels.find(z=>z.name==='L hip');
      if(count===12&&panel.positions.some((x,i)=>x!==expected.positions[i]))throw Error('Changed panel');
      const v=audit([panel],[]);
      if(v.degenerate.length)throw Error('Degenerate panel');
      out[key][count]=!!v.self.length;
    }
  }
  return out;
}
if(require.main===module){
  const {p,q}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(Object.fromEntries([28,56,112,224].map(n=>[n,check(p,q,n)]))));
}
module.exports={check};
