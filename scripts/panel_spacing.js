'use strict';
// Paired replay. Reject a candidate that adds a detected harness issue or gear overlap.
const motion=require('./panel_motion'),spacing=require('../desk/panel-spacing');
const m=require('../desk/rig-model'),panels=require('../desk/rig-panels'),gear=require('../desk/fixed');
const {score}=require('./rig_bands'),{distribution}=require('./rig_adjust');
const archive=require('../project/panel-motion');
const variants={base:0,half:.5,full:1},eps=1e-7;
function observe(scene,g,p,ref,boxes){
  scene.scores=scene.panels.map((part,i)=>panels.stats(part.positions,ref[i]));
  const {flags,growth,shortening,hits}=score(scene);
  const overlaps=gear.inspect(scene,g,boxes,gear.sample(scene),'pivot',gear.scale(p));
  const issues=[...new Set([...hits,...Object.keys(flags).filter(k=>k!=='any'&&flags[k])])];
  return {peak:Math.max(growth,shortening),growth,shortening,issues,harness:flags.any,
    gear:overlaps.some(h=>h.body.length||h.harness.length)};
}
function replay(p,frames){
  const {ref,boxes}=motion.controls(p);
  const standing=motion.stages(p,m.standing()).final,rest=spacing.reference(standing);
  for(const amount of Object.values(variants)){
    const neutral=spacing.shift(standing,rest,amount);
    if(neutral.panels.some((panel,i)=>panel.positions.some((v,j)=>v!==standing.panels[i].positions[j])))
      throw Error('Changed standing shape');
  }
  return frames.map(([clip,group,q])=>{
    const {g,final}=motion.stages(p,q);
    const row={profile:p.id,clip,group};
    for(const [key,amount] of Object.entries(variants)){
      const scene=spacing.shift(final,rest,amount);
      for(const [i,part] of scene.panels.entries()){
        const original=final.panels[i];
        if(part.positions.some((x,j)=>(j<15||j>=120||part.family==='lower')&&x!==original.positions[j]))
          throw Error('Changed boundary or lower panel');
      }
      row[key]=observe(scene,g,p,ref,boxes);
    }
    return row;
  });
}
function summary(rows){
  const result={n:rows.length};
  for(const key of Object.keys(variants)){
    const diff=rows.map(r=>r[key].peak-r.base.peak);
    const smaller=diff.filter(v=>v< -eps).length,bigger=diff.filter(v=>v>eps).length;
    const metrics={};
    for(const name of ['peak','growth','shortening'])
      metrics[name]=distribution(rows.map(r=>r[key][name]));
    const worst=rows.find(r=>r[key].peak===metrics.peak.worst);
    const newIssues=rows.filter(r=>r[key].issues.some(x=>!r.base.issues.includes(x)));
    const issueTypes={};
    for(const row of newIssues)for(const name of row[key].issues){
      if(!row.base.issues.includes(name))issueTypes[name]=(issueTypes[name]||0)+1;
    }
    result[key]={...metrics,smaller,bigger,same:rows.length-bigger-smaller,
      newIssues:newIssues.length,issueTypes,worst:{profile:worst.profile,group:worst.group,clip:worst.clip}};
    for(const flag of ['harness','gear']){
      const count=fn=>rows.filter(r=>fn(r.base[flag],r[key][flag])).length;
      result[key][flag]={total:count((_,y)=>y),added:count((x,y)=>!x&&y),cleared:count((x,y)=>x&&!y)};
    }
    const b=result.base,c=result[key];
    c.retained=key!=='base'&&!c.newIssues&&!c.gear.added&&!c.harness.added&&
      c.peak.p95<=b.peak.p95+eps&&c.peak.worst<b.peak.worst-eps;
  }
  return result;
}
function verify(current,expected){
  const b=current.base;
  if(current.n!==expected.n||b.harness.total!==expected.harness||b.gear.total!==expected.gear||
    ['median','p95','worst'].some(k=>!(Math.abs(b.peak[k]-expected.peak[k])<eps)))
    throw Error('Spacing control changed');
}
function combine(parts){
  const hash=require('node:crypto').createHash('sha256')
    .update(require('node:fs').readFileSync(require.resolve('../desk/panel-spacing'))).digest('hex');
  return {spacingSha256:hash,rule:'Lower the worst peak without raising the 95th percentile or adding any tracked issue or gear overlap.',
    ...motion.combine(parts,summary,verify,archive)};
}
if(require.main===module)motion.main(replay,combine);
module.exports={observe,replay,summary,verify,combine,variants};
