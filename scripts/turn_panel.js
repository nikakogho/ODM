'use strict';
// Limit the wider survey to the moving hip panels and thigh bands versus every body part.
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {scene}=require('./thigh_choice'),source=require('./shoulder_map'),map=require('./belt_map');
const {centered}=require('../desk/hand'),{crossingFaces}=require('./rig_audit');
const distal=v=>/ (forearm|hand|thumb)$/.test(v.name);
function parts(s){
  return [...s.panels.filter(v=>v.family==='lower'),...s.zones.filter(v=>v.name.endsWith(' thigh band'))];
}
function test(meshes,targets){
  return meshes.flatMap(part=>Object.keys(map.trace(part,targets)).map(v=>part.name+' / '+v));
}
function score(p,q,arms,n,weights){
  const base=scene(p,q,n,weights,.25).current,low=scene(p,q,n,weights,.5).current;
  const midpoint=m.figure(m.shape(p,centered(q,arms)),n,.25,true);
  const shared=source.targets(base.body.filter(v=>!distal(v)));
  const original=source.targets(base.body.filter(distal)),alternate=source.targets(midpoint.body.filter(distal));
  const [l,r]=base.body.filter(v=>v.name.endsWith(' thigh'));
  const thighs=!!crossingFaces(l,[r]).length;
  const out={thighs};
  for(const [key,s] of [['before',base],['after',low]]){
    const moving=parts(s),fixed=test(moving,shared);
    const [a,b]=moving.slice(2);
    if(crossingFaces(a,[b]).length)fixed.push('Both bands');
    out[key]={original:fixed.concat(test(moving,original)),midpoint:fixed.concat(test(moving,alternate))};
  }
  return out;
}
function run(p,frames){
  const grids=[28,56],weights=Object.fromEntries(grids.map(n=>[n,curve.reference(p,n)]));
  return frames.map(({pose,arms})=>Object.fromEntries(grids.map(n=>[n,score(p,pose,arms,n,weights[n])])));
}
if(require.main===module){
  const {tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,frames))));
}
module.exports={parts,test,score,run};
