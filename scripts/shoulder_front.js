'use strict';
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),front=require('../desk/shoulder-front');
const source=require('./shoulder_map'),study=require('./shoulder_shape'),motion=require('./panel_motion');
const {audit}=require('./rig_audit'),{isDeepStrictEqual:equal}=require('node:util');
const prior={28:require('../project/shoulder-shape'),56:require('../project/shoulder-fine')};
const grids=[28,56];
function bodyAndStrips(p,q,n){
  const g=m.shape(p,q);
  const scene=b.shoulders(m.figure(g,n,.25,true),g,-1);
  return {scene,g};
}
function inspect(p,q,n,arms,survey=false){
  const {scene,g}=bodyAndStrips(p,q,n);
  const bodies=survey?{original:scene.body}:source.models(scene,g,p,q,arms,n);
  const cache=new Map(),targets=Object.entries(bodies).map(([id,v])=>[id,source.targets(v,cache)]);
  const row={};
  for(const k of front.keys){
    const strips=source.yokes(scene).map(z=>front.move(z,g,k)),seen=strips.map(()=>new Map());
    const result=row[k]={};
    const flags=audit(strips,[]);
    if(flags.degenerate.length)throw Error('Collapsed strip');
    result.folds=[...flags.self,...flags.other];
    for(const [id,objects] of targets)result[id]=strips.flatMap((z,i)=>
      Object.keys(source.trace(z,objects,seen[i])).map(name=>z.name+' / '+name));
  }
  return row;
}
function replay(p,frames){
  return frames.map(([clip,group,q,arms])=>{
    const row={profile:p.id,clip,group};
    for(const n of grids)row[n]=inspect(p,q,n,arms);
    return row;
  });
}
function summarize(rows){
  const out={n:rows.length};
  for(const n of grids){
    const cases=rows.map(r=>r[n]),scores=out[n]={};
    for(const k of front.keys){
      scores[k]={};
      for(const id of Object.keys(cases[0].base))scores[k][id]=study.compare(cases,k,id);
    }
  }
  return out;
}
function verify(row,get){
  for(const n of grids){
    const old=get(prior[n]);
    if(row.n!==old.n)throw Error('Changed motion sample');
    for(const k of ['base','medium'])for(const [id,value] of Object.entries(old[k]))
      if(id!=='fixed'&&!equal(row[n][k][id],value))throw Error('Changed motion result '+n+' '+k+' '+id);
  }
}
function combine(parts){
  const result=motion.combine(parts,summarize,()=>{},prior[28]);
  verify(result.sampled,t=>t.sampled);
  for(const scope of ['byBuild','byClip'])for(const [id,row] of Object.entries(result[scope]))
    verify(row,t=>t[scope][id]);
  return result;
}
function viewer(){
  const arms=require('../project/wrist-replay').arms;
  const rows=source.profiles.flatMap(p=>replay(p,[m.standing(),...source.poses].map(q=>['viewer',q.id,q,arms[q.id]])));
  const standing=summarize(rows.filter(r=>r.group==='stand')),moving=summarize(rows.filter(r=>r.group!=='stand'));
  verify(standing,t=>t.viewer.standing);verify(moving,t=>t.viewer.moving);
  return {standing,moving};
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={bodyAndStrips,inspect,replay,summarize,verify,combine,viewer,grids};
