'use strict';
// Compare panel geometry only. Each join uses its own standing edge lengths.
const fs=require('node:fs'), m=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const rim=require('../desk/chest-rim'), waist=require('../desk/waist-rims');
const {height}=require('../project/belt-joint'), {crossingFaces}=require('./rig_audit');
const {edges}=require('./fixed_targets'), {lengths}=require('./path_menu');
const methods=['original','resampled','direct'], upright=m.standing();

function surface(scene){
  // Disjoint index blocks retain panel connectivity without welding the edges.
  const parts=scene.panels.filter(p=>p.family==='upper');
  if(parts.map(p=>p.name).join()!=='L front,L back,R front,R back'||
    parts.some(p=>p.positions.length!==135||p.indices.length!==192))throw Error('Panel topology');
  const positions=parts.flatMap(p=>p.positions);
  const indices=parts.flatMap((p,i)=>p.indices.map(j=>j+45*i));
  return {name:'Upper panels',positions,indices,parts};
}

function hits(mesh,band,verify){
  const ids=crossingFaces(mesh,[band]);
  if(verify){
    const expected=mesh.parts.flatMap((p,i)=>crossingFaces(p,[band]).map(j=>j+64*i));
    if(JSON.stringify(expected)!==JSON.stringify(ids))throw Error('Changed crossing faces');
  }
  return ids;
}

function sizes(mesh,scale){
  const result=[];
  for(const p of mesh.parts)for(const [i,j] of edges){
    result.push(m.len(m.sub(waist.vertex(p,i),waist.vertex(p,j)))*scale);
  }
  if(result.length!==560||!result.every(x=>Number.isFinite(x)&&x>0))throw Error('Invalid lengths');
  return result;
}

function pose(p,q,w,verify){
  const g=m.shape(p,q), original=curve.build(p,q,w,height,28);
  const sampled=rim.build(original,g), joined=rim.join(sampled,g,'direct');
  if(sampled.panels!==original.panels||waist.waist(original)!==waist.waist(joined)||
     rim.chest(sampled)!==rim.chest(joined))throw Error('Changed panel or band control');
  const drift=Math.max(waist.check(original),waist.check(sampled),waist.check(joined),rim.check(joined));
  const a=surface(original),b=surface(joined);
  const one=sizes(a,p.stature/640),two=sizes(b,p.stature/640);
  if(verify){
    const expected=lengths(p,q,w,28).edge.upper;
    if(one.some((x,i)=>Math.abs(x-expected[i])>1e-9))throw Error('Changed edge order');
  }
  const belt=hits(a,waist.waist(original),verify).length>0;
  function check(panel,scene,edge,belt){
    const faces=hits(panel,rim.chest(scene),verify);
    return {edge,chest:faces.length>0,beyond:faces.some(j=>j%64<56),belt};
  }
  return {drift,original:check(a,original,one,belt),resampled:check(a,sampled,one,belt),
    direct:check(b,joined,two,hits(b,waist.waist(joined),verify).length>0)};
}

function measure(p,runs){
  const weights=curve.reference(p,28), standing=pose(p,upright,weights,true);
  let drift=standing.drift;
  const moving=runs.map(frames=>{
    const out=Object.fromEntries(methods.map(k=>[k,{chest:0,beyond:0,belt:0,peak:0,peakMm:0,commonPeak:0}]));
    for(const [i,[torsoRight,torsoUp]] of frames.entries()){
      const state=pose(p,{...upright,torsoRight,torsoUp},weights,i===0||i===frames.length-1);
      drift=Math.max(drift,state.drift);
      for(const k of methods){
        const current=state[k], initial=standing[k], tally=out[k];
        for(const field of ['chest','beyond','belt'])tally[field]+=Number(current[field]);
        for(let j=0;j<560;j++){
          const diff=Math.abs(current.edge[j]-initial.edge[j]);
          tally.peak=Math.max(tally.peak,100*diff/initial.edge[j]);
          tally.peakMm=Math.max(tally.peakMm,diff);
          // Diagnostic only. Keep the numerator relative to the current join's own
          // standing edge, then divide by the corresponding standing overlap edge.
          tally.commonPeak=Math.max(tally.commonPeak,100*diff/standing.original.edge[j]);
        }
      }
    }
    return out;
  });
  for(const k of methods)delete standing[k].edge;
  return {standing,moving,drift};
}
if(require.main===module){
  const {tasks,runs}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>measure(p,runs))));
}
module.exports={measure,pose};
