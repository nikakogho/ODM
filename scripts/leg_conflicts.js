'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),h=require('../desk/hand');
const {inspect}=require('../desk/leg-audit'),{score}=require('./rig_bands');
const {poses}=require('../project/rig-poses'),{arms}=require('../project/wrist-replay');
const {profiles}=require('../project/rig-profiles');
const controls={standing:m.standing(),rightStep:poses.find(v=>v.id==='right-step'),
  forwardLean:poses.find(v=>v.id==='forward-lean')};

function summarize(rows){
  const count=fn=>rows.filter(fn).length;
  const body=side=>{
    const out={};
    for(const r of rows)for(const name of r[side])out[name]=(out[name]||0)+1;
    return {total:count(r=>r[side].length),bySurface:out};
  };
  const any=r=>r.bands||r.left.length||r.right.length;
  return {n:rows.length,left:body('left'),right:body('right'),thighs:count(r=>r.thighs),
    pelvis:count(r=>r.left.includes('Pelvis')||r.right.includes('Pelvis')),
    pelvisWithoutThighCrossing:count(r=>!r.thighs&&(r.left.includes('Pelvis')||r.right.includes('Pelvis'))),
    bands:count(r=>r.bands),both:count(r=>r.bands&&r.thighs),anyBandIssue:count(any),
    clearThighsWithBandIssue:count(r=>!r.thighs&&any(r)),thighsWithoutBandIssue:count(r=>r.thighs&&!any(r))};
}
function replay(frames,ratio){
  const rows=frames.flatMap(([group,q])=>profiles.map(p=>({
    group,...inspect(m.figure(m.shape(p,q,ratio)))
  })));
  const groups=[...new Set(rows.map(r=>r.group))];
  return {all:summarize(rows),byGroup:Object.fromEntries(groups.map(k=>
    [k,summarize(rows.filter(r=>r.group===k))]))};
}
function survey(records){
  const groups={};
  for(const [name,q] of Object.entries(controls)){
    const rows=records.map(p=>inspect(m.figure(m.shape(p,q))));
    groups[name]=summarize(rows);
  }
  return groups;
}
function examples(resolution){
  const cases=[];
  for(const p of profiles){
    const ref=b.reference(p);
    for(const [name,q] of Object.entries(controls)){
      if(name==='standing')continue;
      const row={build:p.id,pose:q.id};
      for(const [mode,pose] of [['original',q],['midpoint',h.centered(q,arms[q.id])]]){
        const scene=b.shoulders(b.simulate(p,pose,{resolution},ref),m.shape(p,pose),-1);
        const check=score(scene),result=inspect(scene);
        if(result.bands!==check.flags.opposite||['left','right'].some((k,i)=>
          !!result[k].length!==check.hits.includes((i?'R':'L')+' thigh band')))
          throw Error('Full inspection differs from attributed crossings');
        row[mode]={...result,anyHarness:check.flags.any};
      }
      cases.push(row);
    }
  }
  return cases;
}
if(require.main===module){
  const request=JSON.parse(fs.readFileSync(0,'utf8'));
  const out=request.frames?replay(request.frames,request.ratio):
    request.examples?Object.fromEntries([28,56,84].map(n=>[n,examples(n)])):survey(request.rows);
  process.stdout.write(JSON.stringify(out));
}
module.exports={controls,examples,survey,summarize,replay};
