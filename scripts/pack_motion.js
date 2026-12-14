'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),fixed=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles'),{step}=require('./band_order'),front=require('./belt_front');
const space=require('../desk/pack-size'),volume=require('../project/block-volume'),fit=require('../project/block-fit');
const dimensions={viewer:volume.viewerMm,smallest:fit.smallest.mm,turned:fit.turned.mm,leastDepth:fit.leastDepth.mm};
function hits(scene,boxes){
  const parts=space.inspect(scene,boxes);
  const names=k=>[...new Set(parts.flatMap(v=>v[k]))].sort();
  return {body:names('body'),harness:names('harness')};
}
function run(p,frames,n){
  const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
  const stand=read(m.standing()),neutral=fixed.reference(p,stand);
  return frames.map(q=>{
    const scene=q.id==='stand'?stand:read(q),out={};
    for(const mode of ['pivot','trunk']){
      const base=space.base(p,q,scene,neutral,mode);
      out[mode]=Object.fromEntries(Object.entries(dimensions).map(([k,d])=>[k,hits(scene,space.resize(base,p,d))]));
    }
    return out;
  });
}
if(require.main===module){
  const {mode,tasks,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(t=>mode==='recorded'?
    run(profiles.find(p=>p.id===t.id),frames.slice(t.start,t.end),n):
    run(t,[m.standing(),step],n))));
}
module.exports={dimensions,hits,run};
