'use strict';
// Isolate the orientation assumption while preserving the waist's shape and centre.
const fs=require('node:fs'),path=require('node:path');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),c=require('../desk/carried');
const f=require('../desk/fixed'),panels=require('../desk/rig-panels');
const {score}=require('./rig_bands');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {add,sub,mul,dot,cross,len}=m;
const conditions=[['none',0,false],['quarterPelvis',.25,false],['quarterTorso',.25,true],
  ['halfPelvis',.5,false],['halfTorso',.5,true]];
const tilts={original:0,half:.5,full:1};
function center(scene){
  const v=scene.zones.find(z=>z.name==='Waist').positions;
  let sum=[0,0,0];
  for(let i=0;i<v.length;i+=3)sum=add(sum,v.slice(i,i+3));
  return mul(sum,3/v.length);
}
function tilt(scene,g,ref,amount){
  if(!amount)return scene;
  const normal=g.spine.y,v=cross(m.Y,normal),s=len(v),d=dot(m.Y,normal);
  if(s<1e-10){
    if(d<0)throw Error('Ambiguous tilt');
    return scene;
  }
  const a=mul(v,1/s),theta=amount*Math.atan2(s,d),o=center(scene);
  function rotate(part,weight){
    const p=part.positions.slice();
    for(let i=0;i<p.length;i+=3){
      const t=theta*weight(Math.floor(i/15)/8);
      if(t===0)continue;
      const r=sub(p.slice(i,i+3),o);
      const u=add(mul(r,Math.cos(t)),add(mul(cross(a,r),Math.sin(t)),mul(a,dot(a,r)*(1-Math.cos(t)))));
      const w=add(o,u);
      for(let k=0;k<3;k++)p[i+k]=w[k];
    }
    return {...part,positions:p};
  }
  const zones=scene.zones.map(z=>z.name.startsWith('Waist')?rotate(z,()=>1):z);
  const parts=scene.panels.map(p=>{
    if(p.positions.length!==135)throw Error('Unexpected panel grid');
    return rotate(p,p.family==='upper'?t=>1-t:t=>t);
  });
  const scores=parts.map((p,i)=>{
    p.score=panels.stats(p.positions,ref[i]);
    return {...p.score,name:p.name};
  });
  return {...scene,zones,panels:parts,scores};
}
function evaluate(scene,g,start,size){
  const result=score(scene);
  const hits=f.inspect(scene,g,start,f.sample(scene),'pivot',size);
  const equipment=hits.some(h=>h.body.length||h.harness.length);
  return {waist:result.hits.includes('Waist'),harness:result.flags.any,equipment,
    either:result.flags.any||equipment,growth:result.growth,shortening:result.shortening};
}
function summarize(rows){
  const count=fn=>rows.filter(fn).length;
  const variants={};
  for(const key of Object.keys(tilts)){
    const out=variants[key]={};
    for(const flag of ['waist','harness','equipment','either']){
      out[flag]={total:count(r=>r[key][flag]),added:count(r=>r[key][flag]&&!r.original[flag]),
        cleared:count(r=>!r[key][flag]&&r.original[flag])};
    }
    for(const k of ['growth','shortening'])out[k]=+Math.max(...rows.map(r=>r[key][k])).toFixed(4);
  }
  return {n:rows.length,persistentWaist:count(r=>Object.values(r).every(v=>v.waist)),variants};
}
function run(builds=profiles,library=poses){
  const groups=Object.fromEntries(conditions.map(([k])=>[k,[]]));
  for(const p of builds){
    const ref=b.reference(p),start=f.reference(p),size=f.scale(p);
    for(const q of library){
      const g=m.shape(p,q),scene=b.shoulders(b.simulate(p,q,{},ref),g,-1);
      for(const [name,rise,along] of conditions){
        const base=c.shifted(scene,ref,rise,along?g.spine.y:m.Y),row={};
        for(const [key,t] of Object.entries(tilts))row[key]=evaluate(tilt(base,g,ref,t),g,start,size);
        groups[name].push(row);
      }
    }
  }
  const shifted=summarize(Object.entries(groups).filter(([k])=>k!=='none').flatMap(([,rows])=>rows));
  const byCondition=Object.fromEntries(Object.entries(groups).map(([k,rows])=>[k,summarize(rows)]));
  const eligible=['half','full'].filter(k=>{
    const r=shifted.variants[k],old=shifted.variants.original;
    return r.waist.total<old.waist.total&&r.harness.total<old.harness.total&&
      Object.values(byCondition).every(g=>!g.variants[k].harness.added&&!g.variants[k].equipment.added);
  });
  return {byCondition,shifted,eligible};
}
if(require.main===module)fs.writeFileSync(path.join(__dirname,'../project/waist-tilt.json'),JSON.stringify(run(),null,2)+'\n');
module.exports={center,tilt,run,summarize};
