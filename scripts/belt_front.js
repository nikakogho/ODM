'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const panels=require('../desk/rig-panels'),curve=require('../desk/belt-curve'),front=require('../desk/belt-front');
const chest=require('../desk/chest-rim'),rims=require('../desk/waist-rims');
const {step,inspect}=require('./band_order'),{height}=require('../project/belt-joint');
const {audit}=require('./rig_audit');
function reference(p,n){
  const q=m.standing(),g=m.shape(p,q);
  const raw=panels.simulate(p,q,'wrap',{iterations:12,resolution:n,...bands.combined});
  return {waist:front.prepare(raw,g),weights:curve.reference(p,n)};
}
function scenes(p,q,n,ref,amounts){
  const g=m.shape(p,q),original=curve.build(p,q,ref.weights,height,n);
  const direct=chest.join(chest.build(original,g),g,'direct');
  return Object.fromEntries(amounts.map(v=>[v,front.change(direct,g,ref.waist,v)]));
}
function run(p,n,amounts){
  const g=m.shape(p,step),out={};
  for(const [k,s] of Object.entries(scenes(p,step,n,reference(p,n),amounts))){
    const test=audit([rims.waist(s),...s.panels.filter(p=>p.name.endsWith('front'))],[]);
    if(test.degenerate.length)throw Error('Degenerate surface');
    out[k]={...inspect(s,g),fold:test.self};
  }
  return out;
}
if(require.main===module){
  const {tasks,n,amounts}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,n,amounts))));
}
module.exports={scenes,reference,run};
