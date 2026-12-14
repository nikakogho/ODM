'use strict';
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),panels=require('../desk/rig-panels');
const rims=require('../desk/waist-rims'),fixed=require('../desk/fixed'),hand=require('../desk/hand');
const {bodyAt}=require('./rig_arms'),{crossingFaces}=require('./rig_audit'),motion=require('./panel_motion');
const prior=require('../project/waist-width'),combined=require('../project/combined');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const factors={narrow:.85,original:1,wide:1.15},sides=['L','R'];
function make(p,q,resolution=28){
  const g=m.shape(p,q);
  const raw=panels.simulate(p,q,'wrap',{iterations:12,resolution,...b.combined});
  return {scene:rims.build(raw,g,true),g};
}
function yokes(scene){
  return sides.map(s=>scene.zones.find(z=>z.name===s+' yoke'));
}
function models(scene,g,p,q,arms,resolution=28){
  const result={};
  for(const mode of arms?['original','midpoint']:['original']){
    const basis=mode==='original'?g:m.shape(p,hand.centered(q,arms));
    const body=mode==='original'?scene.body:m.figure(basis,resolution,.25,true).body;
    for(const [key,factor] of Object.entries(factors))
      result[mode+'-'+key]=bodyAt(body,basis,factor);
  }
  return result;
}
function bounds(mesh){
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
  for(const [i,x] of mesh.positions.entries()){
    const k=i%3;
    lo[k]=Math.min(lo[k],x);hi[k]=Math.max(hi[k],x);
  }
  return {lo,hi};
}
function targets(meshes,cache=new Map()){
  return meshes.map(mesh=>{
    if(!cache.has(mesh))cache.set(mesh,{mesh,...bounds(mesh)});
    return cache.get(mesh);
  });
}
function trace(strip,objects,cache=new Map()){
  if(strip.indices.length!==120)throw Error('Unexpected shoulder tessellation');
  const a=bounds(strip),hits={};
  for(const obj of objects){
    if(a.hi.some((v,i)=>v<obj.lo[i]-1e-7||obj.hi[i]<a.lo[i]-1e-7))continue;
    if(!cache.has(obj.mesh))cache.set(obj.mesh,crossingFaces(strip,[obj.mesh]));
    const faces=cache.get(obj.mesh);
    if(faces.length)hits[obj.mesh.name]=faces;
  }
  return hits;
}
function replay(p,frames,resolution=28){
  return frames.map(([clip,group,q,arms])=>{
    const {g,scene}=make(p,q,resolution),strips=yokes(scene),caches=[new Map(),new Map()];
    const row={profile:p.id,clip,group},boxes=new Map();
    for(const [id,body] of Object.entries(models(scene,g,p,q,arms,resolution))){
      const parts=targets(body,boxes);
      row[id]=strips.map((strip,k)=>trace(strip,parts,caches[k]));
    }
    return row;
  });
}
function count(samples){
  const counts={};
  for(const names of samples)for(const value of new Set(names))counts[value]=(counts[value]||0)+1;
  return counts;
}
function summary(rows){
  const result={n:rows.length};
  for(const key of Object.keys(rows[0]).filter(key=>key.includes('-'))){
    const sidesAt=rows.map(row=>row[key]);
    const any=group=>group.some(d=>Object.keys(d).length);
    const stats=result[key]={any:sidesAt.filter(any).length};
    stats.both=sidesAt.filter(group=>group.every(d=>Object.keys(d).length)).length;
    const mode=key.split('-')[0];
    stats.allWidths=rows.filter(r=>Object.keys(factors).every(id=>any(r[mode+'-'+id]))).length;
    for(const [k,side] of sides.entries()){
      const parts=sidesAt.map(r=>r[k]),faces=parts.map(h=>Object.values(h).flat());
      stats[side]={total:faces.filter(f=>f.length).length,targets:count(parts.map(Object.keys)),
        spans:count(faces.map(list=>list.map(i=>Math.floor(i/4)))),faces:count(faces)};
    }
  }
  return result;
}
function verify(current,expected){
  const row=current['original-original'];
  if(current.n!==expected.n||sides.some(s=>row[s].total!==(expected[36].issues.names[s+' yoke']||0)))
    throw Error('Shoulder control mismatch');
}
function viewer(){
  const arms=require('../project/wrist-replay').arms;
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q,arms[q.id]])));
  const standing=summary(rows.filter(r=>r.group==='stand')),moving=summary(rows.filter(r=>r.group!=='stand'));
  verify(standing,prior.viewer.standing);verify(moving,prior.viewer.moving);
  return {standing,moving};
}
function combine(parts){
  const result=motion.combine(parts,summary,verify,prior);
  for(const mode of ['original','midpoint'])for(const s of sides)
    if(result.sampled[mode+'-original'][s].total!==combined.sampled[mode].issues[s+' yoke'].total)
      throw Error('Changed wrist control');
  const rows=parts.flat();
  result.byPose=Object.fromEntries(poses.map(q=>{
    const group=rows.filter(r=>r.group===q.id);
    return [q.id,{n:group.length,counts:Object.fromEntries(Object.keys(result.sampled).filter(k=>k!=='n')
      .map(k=>[k,group.filter(r=>r[k].some(h=>Object.keys(h).length)).length]))}];
  }));
  return result;
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={make,yokes,models,bounds,targets,trace,replay,summary,verify,viewer,combine,factors,sides,profiles,poses,count,fixed};
