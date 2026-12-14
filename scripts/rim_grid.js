'use strict';
// Check whether the waist/body disagreement follows the body mesh or the belt mesh.
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),panels=require('../desk/rig-panels');
const rims=require('../desk/waist-rims'),{crossingFaces}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles'),prior=require('../project/waist-rims');
const motion=require('./panel_motion');
const levelsAll=[28,56,112];
function matrix(p,q,levels,diagonal=false){
  const g=m.shape(p,q);
  const meshes=levels.map(resolution=>{
    const raw=panels.simulate(p,q,'wrap',{iterations:12,resolution,...b.combined});
    const original=rims.waist(b.deform(raw,g,b.combined.taper));
    const trial=rims.build(raw,g,true);
    return {body:raw.body,original,next:rims.waist(trial),resolution,panels:trial.panels};
  });
  const pairs=[];
  for(const {body,resolution:bodyCount} of meshes){
    for(const {original,next,resolution:grid,panels} of meshes){
      if(diagonal&&bodyCount!==grid)continue;
      const hits=belt=>crossingFaces(belt,body).length?
        body.filter(z=>crossingFaces(belt,[z]).length).map(z=>z.name):[];
      pairs.push({bodyCount,grid,original:hits(original),next:hits(next),
        panelCrossings:crossingFaces(next,panels).length>0});
    }
  }
  return pairs;
}
function replay(p,frames){
  return frames.map(([clip,group,q])=>{
    const finer=matrix(p,q,levelsAll,true),pair=finer[0];
    const original=!!pair.original.length,next=!!pair.next.length;
    const checks=original!==next?matrix(p,q,[28,56,112,224]):[];
    return {profile:p.id,clip,group,original,next,checks,finer};
  });
}
function summarize(rows){
  const comparison={};
  for(const [i,count] of levelsAll.entries()){
    const pairs=rows.map(r=>r.finer[i]);
    const flags=key=>pairs.filter(p=>p[key].length).length;
    const changed=(a,b)=>pairs.filter(p=>p[a].length&&!p[b].length).length;
    const names=key=>{
      const counts={};
      for(const p of pairs)for(const name of p[key])counts[name]=(counts[name]||0)+1;
      return counts;
    };
    comparison[count]={original:flags('original'),next:flags('next'),added:changed('next','original'),
      cleared:changed('original','next'),originalHits:names('original'),nextHits:names('next'),
      panelCrossings:pairs.filter(r=>r.panelCrossings).length};
  }
  return {comparison,n:rows.length,original:rows.filter(r=>r.original).length,next:rows.filter(r=>r.next).length,
    added:rows.filter(r=>!r.original&&r.next).length,cleared:rows.filter(r=>r.original&&!r.next).length};
}
function verify(row,saved){
  if(row.n!==saved.n||row.original!==(saved.base.issues.names.Waist||0)||
    row.next!==(saved.direct.issues.names.Waist||0)||row.added!==(saved.direct.issues.addedNames.Waist||0))
    throw Error('Waist flags did not reproduce');
}
function combine(parts){
  const summary=motion.combine(parts,summarize,verify,prior);
  const differences=parts.flat().filter(r=>r.checks.length);
  if(differences.length!==summary.sampled.added+summary.sampled.cleared)throw Error('Missing checks');
  return {...summary,differences};
}
if(require.main===module)motion.main(replay,combine);
module.exports={matrix,replay,summarize,verify,combine,profiles};
