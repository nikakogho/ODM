'use strict';
// Paired comparison to the already respaced control, with a common edge indexing scheme.
const m=require('../desk/rig-model'),spacing=require('../desk/panel-spacing');
const rims=require('./waist_rims'),motion=require('./panel_motion'),{distribution}=require('./rig_adjust');
const prior=require('../project/panel-spacing'),study=require('../project/waist-rims');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const choices=['full','taper','direct','spaced'];
function extreme(scene,ref){
  let winner;
  for(const [k,p] of scene.panels.entries()){
    const v=p.positions;
    for(const {i,j,distance} of ref[k]){
      const current=m.len(m.sub(v.slice(i,i+3),v.slice(j,j+3)));
      const change=100*(current/distance-1);
      if(!Number.isFinite(change))throw Error('Invalid edge');
      if(!winner||Math.abs(change)>winner.peak)
        winner={peak:Math.abs(change),change,panel:p.name,i:i/3,j:j/3,distance,current};
    }
  }
  return winner;
}
function replay(p,frames){
  const neutral=rims.scenes(p,m.standing());
  const base=spacing.reference(neutral.base),rest=spacing.reference(neutral.taper);
  neutral.full=neutral.base;
  const refs=Object.fromEntries(choices.map(k=>[k,rims.reference(p,neutral[k]).ref]));
  return frames.map(([clip,group,q])=>{
    const sample=rims.scenes(p,q,rest),row={profile:p.id,group,clip};
    sample.full=spacing.shift(sample.base,base,1);
    for(const k of choices)row[k]=extreme(sample[k],refs[k]);
    return row;
  });
}
function summarize(rows){
  const result={n:rows.length};
  for(const k of choices){
    const diff=rows.map(r=>r[k].peak-r.full.peak);
    const higher=diff.filter(v=>v>1e-7).length,lower=diff.filter(v=>v< -1e-7).length;
    const peak=distribution(rows.map(r=>r[k].peak));
    const worst=rows.find(r=>r[k].peak===peak.worst);
    const {profile,group,clip}=worst;
    const byPanel={};
    for(const r of rows){
      const name=r[k].panel;
      byPanel[name]=(byPanel[name]||0)+1;
    }
    result[k]={higher,lower,same:rows.length-higher-lower,peak,byPanel,
      worst:{profile,group,clip,edge:worst[k],control:worst.full}};
  }
  return result;
}
function verify(current,control,other){
  if(current.n!==control.n||current.n!==other.n)throw Error('Mismatched count');
  for(const k of choices)for(const f of ['median','p95','worst']){
    const target=(k==='full'?control:other)[k].peak[f];
    if(!(Math.abs(current[k].peak[f]-target)<1e-7))throw Error('Changed peak '+k+' '+f);
  }
}
function combine(parts){
  const results=motion.combine(parts,summarize,()=>{},study);
  verify(results.sampled,prior.sampled,study.sampled);
  for(const scope of ['byBuild','byClip'])for(const [id,batch] of Object.entries(results[scope]))
    verify(batch,prior[scope][id],study[scope][id]);
  return results;
}
function viewer(){
  const result=summarize(profiles.flatMap(p=>replay(p,poses.map(q=>['viewer',q.id,q]))));
  if(result.n!==208)throw Error('Incomplete viewer set');
  return result;
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={replay,summarize,verify,combine,viewer,choices,extreme};
