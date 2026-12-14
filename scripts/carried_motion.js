const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),c=require('../desk/carried');
const {score}=require('./rig_bands');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const fs=require('node:fs');
function controls(pose){
  const start=m.standing();
  const legs={};
  for(const s of ['left','right'])legs[s]={...start[s],upperLeg:pose[s].upperLeg,lowerLeg:pose[s].lowerLeg};
  return {standing:start,knee:{...start,right:{...start.right,lowerLeg:pose.right.lowerLeg}},
    legs:{...start,...legs},torso:{...start,torsoUp:pose.torsoUp,torsoRight:pose.torsoRight},
    both:{...start,...legs,torsoUp:pose.torsoUp,torsoRight:pose.torsoRight},complete:pose};
}
function row(p,q,ref,alongTorso=false){
  const g=m.shape(p,q),base=b.shoulders(b.simulate(p,q,{},ref),g,-1);
  const direction=alongTorso?g.spine.y:m.Y;
  return [0,.25,.5].map(rise=>{
    const scene=c.shifted(base,ref,rise,direction),result=score(scene);
    const packs=c.inspect(scene,g,'pelvis',1,10,rise,direction);
    return {rise,any:result.flags.any,waist:result.hits.includes('Waist'),
      panel:result.flags.body,band:result.flags.band,opposite:result.flags.opposite,
      packBody:packs.some(h=>h.body.length),packHarness:packs.some(h=>h.harness.length),
      growth:result.growth,shortening:result.shortening};
  });
}
function summarize(cases){
  return cases[0].map(({rise},i)=>{
    const rows=cases.map(v=>v[i]);
    const flags=['any','waist','panel','band','opposite','packBody','packHarness'];
    const counts=Object.fromEntries(flags.map(k=>[k,rows.filter(r=>r[k]).length]));
    const change=Object.fromEntries(flags.map(k=>[k,{
      added:cases.filter(v=>!v[0][k]&&v[i][k]).length,
      lost:cases.filter(v=>v[0][k]&&!v[i][k]).length
    }]));
    const peak=k=>+Math.max(...rows.map(r=>r[k])).toFixed(4);
    return {n:rows.length,rise,counts,change,growth:peak('growth'),shortening:peak('shortening')};
  });
}
function report(){
  const experiments=controls(poses.find(p=>p.id==='right-step'));
  const runs={pooled:[],alongTorso:[],...Object.fromEntries(Object.keys(experiments).map(k=>[k,[]]))};
  for(const p of profiles){
    const ref=b.reference(p);
    for(const [k,q] of Object.entries(experiments))runs[k].push(row(p,q,ref));
    for(const q of poses){
      runs.pooled.push(row(p,q,ref));
      runs.alongTorso.push(row(p,q,ref,true));
    }
  }
  return Object.fromEntries(Object.entries(runs).map(([k,v])=>[k,summarize(v)]));
}
if(require.main===module)fs.writeFileSync('project/carried-motion.json',JSON.stringify(report(),null,2)+'\n');
module.exports={controls,row,summarize,report};
