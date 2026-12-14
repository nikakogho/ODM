'use strict';
const m=require('../desk/rig-model'),r=require('../desk/rig-panels'),gear=require('../desk/fixed');
const ring=require('./waist_ring'),rims=require('../desk/waist-rims'),spacing=require('../desk/panel-spacing');
const {crossingFaces,audit}=require('./rig_audit'),{observe}=require('./panel_spacing'),{distribution}=require('./rig_adjust');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const archive=require('../project/waist-ring'),motion=require('./panel_motion');
const keys=['base','shared','taper','direct','spaced'];
const flags=['harness','gear','issues','upper','hip','beyond'];
function scenes(p,q,rest){
  const {g,base,shared,raw}=ring.stages(p,q),taper=rims.build(raw,g),direct=rims.build(raw,g,true);
  const spaced=rest?spacing.shift(taper,rest,1):taper;
  rims.check(spaced);
  return {g,base,shared,taper,direct,spaced};
}
function reference(p,scene){
  const ref=scene.panels.map(part=>r.lengths(Array.from({length:9},(_,k)=>
    Array.from({length:5},(_,i)=>rims.vertex(part,k*5+i)))));
  return {ref,boxes:gear.reference(p,scene)};
}
function inspect(p,g,scene,{ref,boxes}){
  const scores=observe(scene,g,p,ref,boxes);
  const upper=[],hip=[],beyond=[];
  for(const part of scene.panels){
    const faces=crossingFaces(part,[rims.waist(scene)]),top=part.family==='upper';
    if(faces.length)(top?upper:hip).push(part.name);
    if(faces.some(i=>top?i>=8:i<56))beyond.push(part.name);
  }
  // The archived issues field merges all folds of a family. Preserve their names too.
  const detail=[];
  if(scores.issues.includes('fold')||scores.issues.includes('overlap')){
    const panels=audit(scene.panels,[]);
    for(const name of panels.self)detail.push('fold '+name);
    for(const name of panels.other)detail.push('other '+name);
  }
  if(scores.issues.includes('bandFold')){
    for(const name of audit(scene.zones.filter(require('../desk/rig-bands').primary),[]).self)
      detail.push('bandFold '+name);
  }
  return {...scores,upper,hip,beyond,detail};
}
function replay(p,frames){
  const standing=scenes(p,m.standing()),rest=spacing.reference(standing.taper);
  const refs=Object.fromEntries(keys.map(k=>[k,reference(p,standing[k])]));
  return frames.map(([clip,group,q])=>{
    const scene=scenes(p,q,rest),row={profile:p.id,clip,group};
    for(const k of keys)row[k]=inspect(p,scene.g,scene[k],refs[k]);
    return row;
  });
}
function summarize(rows){
  const out={n:rows.length};
  for(const k of keys){
    const entry=out[k]={};
    for(const name of ['peak','growth','shortening'])
      entry[name]=distribution(rows.map(row=>row[k][name]));
    const {profile,clip,group}=rows.find(r=>r[k].peak===entry.peak.worst);
    entry.worst={profile,clip,group};
    for(const name of [...flags,'detail']){
      const list=(r,key)=>Array.isArray(r[key][name])?r[key][name]:r[key][name]?[name]:[];
      const count=(a,b)=>rows.filter(r=>list(r,a).some(z=>!list(r,b).includes(z))).length;
      const names={},addedNames={};
      for(const row of rows)for(const value of list(row,k))if(!list(row,'base').includes(value))
        addedNames[value]=(addedNames[value]||0)+1;
      for(const row of rows)for(const value of list(row,k))names[value]=(names[value]||0)+1;
      entry[name]={total:rows.filter(r=>list(r,k).length).length,names,addedNames,
        added:count(k,'base'),cleared:count('base',k),vsShared:count(k,'shared')};
    }
  }
  return out;
}
function verify(curr,expected){
  if(curr.n!==expected.n)throw Error('Control sample count changed');
  for(const k of ['base','shared']){
    for(const name of flags)for(const field of ['total','added','cleared'])
      if(curr[k][name][field]!==expected[k][name][field])throw Error(k+' mismatch '+name+' '+field);
    for(const metric of ['median','p95','worst'])
      if(!(Math.abs(curr[k].peak[metric]-expected[k].peak[metric])<1e-7))throw Error('Edge change mismatch');
  }
}
function viewer(){
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q])));
  const standing=summarize(rows.filter(r=>r.group==='stand')),moving=summarize(rows.filter(r=>r.group!=='stand'));
  verify(standing,archive.viewer.standing);verify(moving,archive.viewer.moving);
  const byPose=Object.fromEntries(poses.map(q=>{
    const group=summarize(rows.filter(r=>r.group===q.id));
    return [q.id,Object.fromEntries(keys.map(k=>[k,{peak:group[k].peak.worst,harness:group[k].harness.total,
      gear:group[k].gear.total,upper:group[k].upper.total,hip:group[k].hip.total}]))];
  }));
  return {standing,moving,byPose};
}
function combine(parts){return motion.combine(parts,summarize,verify,archive)}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={scenes,reference,inspect,replay,summarize,verify,viewer,combine,keys,flags};
