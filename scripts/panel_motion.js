'use strict';
// Separate endpoint travel, excess path length and changes in local edge spacing.
const fs=require('node:fs'),model=require('../desk/rig-model'),panels=require('../desk/rig-panels');
const bands=require('../desk/rig-bands'),gear=require('../desk/fixed'),{score}=require('./rig_bands');
const settings=require('./band_settings'),{distribution}=require('./rig_adjust');
const {profiles}=require('../project/rig-profiles'),prior=require('../project/band-replay');
const faces=['front','back'],eps=1e-7;
function stages(p,q){
  const g=model.shape(p,q);
  const raw=panels.simulate(p,q,'wrap',{iterations:12,...bands.combined});
  const final=bands.deform(raw,g,bands.combined.taper);
  return {g,raw:bands.shoulders(raw,g,-1),final:bands.shoulders(final,g,-1)};
}
function columns(scene){
  const result=settings.paths(scene.panels.filter(part=>part.family==='upper'));
  if(result.length!==20)throw Error('Unexpected upper panel count');
  return result;
}
function inspect(scene,g,p,ref,boxes){
  scene.scores=scene.panels.map((part,i)=>panels.stats(part.positions,ref[i]));
  const {flags,growth,shortening}=score(scene);
  const hits=gear.inspect(scene,g,boxes,gear.sample(scene),'pivot',gear.scale(p));
  return {peak:Math.max(growth,shortening),harness:flags.any,gear:hits.some(h=>h.body.length||h.harness.length)};
}
function controls(p){
  const stand=stages(p,model.standing());
  const ref=bands.reference(p,1.2,bands.combined.drop,bands.combined.matchGap);
  const boxes=gear.reference(p);
  if(inspect(stand.final,stand.g,p,ref,boxes).peak>eps)throw Error('Reference mismatch');
  return {raw:columns(stand.raw),final:columns(stand.final),ref,boxes};
}
function delta(a,b,i){
  const d=a.segments[i],scale=100/d;
  const ends=(b.chord-a.chord)*scale/8;
  const bend=((b.path-b.chord)-(a.path-a.chord))*scale/8;
  const spacing=((b.segments[i]-b.path/8)-(d-a.path/8))*scale;
  const change=(b.segments[i]-d)*scale;
  if(!(d>0&&Math.abs(change-ends-bend-spacing)<eps))throw Error('Invalid decomposition');
  return {change,ends,bend,spacing};
}
function dominant(row){
  return ['ends','bend','spacing'].reduce((a,b)=>Math.abs(row[b])>Math.abs(row[a])?b:a);
}
function extremes(start,raw,final){
  const out={front:{},back:{}};
  for(const [k,current] of final.entries()){
    const {panel,column}=current,group=out[panel.split(' ')[1]];
    if([raw[k],start.raw[k],start.final[k]].some(c=>c.panel!==panel||c.column!==column))
      throw Error('Mismatched paths');
    for(let i=0;i<8;i++){
      const a=delta(start.raw[k],raw[k],i),b=delta(start.final[k],current,i);
      for(const [key,part] of [['raw',a],['final',b]]){
        if(!group[key]||Math.abs(part.change)>Math.abs(group[key][key].change))
          group[key]={panel,column,edge:i,raw:a,final:b};
      }
    }
  }
  return out;
}
function replay(p,frames){
  const start=controls(p);
  return frames.map(([clip,group,q])=>{
    const {g,raw,final}=stages(p,q);
    const check=inspect(final,g,p,start.ref,start.boxes);
    const extremesByFace=extremes(start,columns(raw),columns(final));
    return {profile:p.id,clip,group,...check,...extremesByFace};
  });
}
function summary(rows){
  const out={n:rows.length,peak:distribution(rows.map(r=>r.peak)),
    harness:rows.filter(r=>r.harness).length,gear:rows.filter(r=>r.gear).length};
  for(const face of faces){
    const peaks=rows.map(r=>r[face].final);
    const after=peaks.map(p=>Math.abs(p.final.change)),before=rows.map(r=>Math.abs(r[face].raw.raw.change));
    const bigger=after.filter((v,i)=>v>before[i]+eps).length,smaller=after.filter((v,i)=>v<before[i]-eps).length;
    const counts={ends:0,bend:0,spacing:0};
    for(const pair of peaks)counts[dominant(pair.final)]++;
    function worst(values,key){
      const i=values.indexOf(Math.max(...values)),{profile,clip,group,harness,gear}=rows[i];
      return {profile,clip,group,harness,gear,...rows[i][face][key]};
    }
    out[face]={before:distribution(before),after:distribution(after),dominant:counts,
      correction:{bigger,smaller,same:rows.length-bigger-smaller},
      worstBefore:worst(before,'raw'),worstAfter:worst(after,'final')};
  }
  return out;
}
function verify(current,expected){
  if(['n','harness','gear'].some(k=>current[k]!==expected[k])||
     ['median','p95','worst'].some(k=>!(Math.abs(current.peak[k]-expected.individual[k])<eps)))
    throw Error('Mismatch with recorded runs');
}
function combine(parts,summarize=summary,validate=verify,archive=prior){
  const rows=parts.flat(),byBuild={},byClip={};
  function checked(group,expected){
    const result=summarize(group);
    validate(result,expected);
    return result;
  }
  for(const p of profiles)byBuild[p.id]=checked(rows.filter(r=>r.profile===p.id),archive.byBuild[p.id]);
  for(const key of Object.keys(archive.byClip))byClip[key]=checked(rows.filter(r=>r.clip===key),archive.byClip[key]);
  return {sampled:checked(rows,archive.sampled),byClip,byBuild};
}
function main(run,merge){
  const input=JSON.parse(fs.readFileSync(0,'utf8'));
  if(input.parts)process.stdout.write(settings.serialize(merge(input.parts)));
  else process.stdout.write(JSON.stringify(run(profiles[input.index],input.frames)));
}
if(require.main===module)main(replay,combine);
module.exports={stages,controls,inspect,columns,delta,dominant,extremes,summary,verify,replay,combine,main};
