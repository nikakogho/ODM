'use strict';
// Check how often clearing a shoulder intersection also clears the whole drawing.
const source=require('./shoulder_map'),shape=require('../desk/shoulder-shape'),motion=require('./panel_motion');
const m=require('../desk/rig-model'),rim=require('./waist_rims'),audit=require('../project/shoulder-shape');
const reports={28:require('../project/waist-width'),56:require('../project/width-check')};
function replay(p,frames){
  const refs={};
  for(const n of [28,56])refs[n]=rim.reference(p,source.make(p,m.standing(),n).scene);
  return frames.map(([clip,group,q])=>{
    const row={profile:p.id,clip,group};
    for(const n of [28,56]){
      const {scene,g}=source.make(p,q,n);
      row[n]={};
      for(const k of ['base','medium']){
        const next=shape.apply(scene,g,k);
        const r=rim.inspect(p,g,next,refs[n]);
        const strip=r.issues.some(v=>v.endsWith(' yoke'));
        row[n][k]={strip,flag:r.harness,gear:r.gear,waist:!!(r.upper.length||r.hip.length),issues:r.issues};
      }
    }
    return row;
  });
}
function summary(rows){
  const out={n:rows.length};
  for(const n of [28,56]){
    const e=out[n]={};
    for(const flag of ['strip','flag','gear','waist']){
      const count=f=>rows.filter(row=>f(row[n].base[flag],row[n].medium[flag])).length;
      e[flag]={base:count(x=>x),medium:count((x,y)=>y),added:count((x,y)=>!x&&y),cleared:count((x,y)=>x&&!y)};
    }
    e.remaining=source.count(rows.map(r=>r[n].medium.issues));
    e.newIssues=rows.filter(r=>r[n].medium.issues.some(v=>!r[n].base.issues.includes(v))).length;
  }
  return out;
}
function verify(result,get){
  for(const n of [28,56]){
    const prior=get(reports[n]),base=prior[36],r=result[n];
    if(result.n!==prior.n||r.flag.base!==base.harness.total||r.gear.base!==base.gear.total||
      r.waist.base!==0)throw Error('Changed full-body comparison');
  }
  const reference=get(audit);
  for(const k of ['base','medium'])if(result[28].strip[k]!==reference[k]['original-original'].total)
    throw Error('Changed strip comparison');
}
function combine(parts){
  const out=motion.combine(parts,summary,()=>{},audit);
  verify(out.sampled,t=>t.sampled);
  for(const scope of ['byClip','byBuild'])for(const [key,row] of Object.entries(out[scope]))
    verify(row,t=>t[scope][key]);
  return out;
}
function viewer(){
  const rows=source.profiles.flatMap(p=>replay(p,[m.standing(),...source.poses].map(q=>['viewer',q.id,q])));
  const standing=summary(rows.filter(r=>r.group==='stand')),moving=summary(rows.filter(r=>r.group!=='stand'));
  verify(standing,t=>t.viewer.standing);verify(moving,t=>t.viewer.moving);
  return {standing,moving};
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={replay,summary,verify,viewer,combine};
