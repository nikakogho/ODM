'use strict';
// Keep the exact intersection tests for surfaces whose axis-aligned bounds can meet.
const fs=require('node:fs'),m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const h=require('../desk/hand'),f=require('../desk/fixed'),c=require('../desk/carried');
const {score}=require('./rig_bands'),{audit}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles');
const isFore=p=>p.name.endsWith(' forearm');
function bounds(mesh){
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
  for(let i=0;i<mesh.positions.length;i++){
    const k=i%3,v=mesh.positions[i];
    if(v<lo[k])lo[k]=v;
    if(v>hi[k])hi[k]=v;
  }
  return {lo,hi,mesh};
}
function meets(a,b){
  return a.lo.every((v,i)=>v<=b.hi[i]+1e-7&&b.lo[i]<=a.hi[i]+1e-7);
}
function overlaps(parts,targets){
  for(const a of parts)for(const b of targets){
    if(meets(a,b)&&audit([a.mesh],[b.mesh]).body.length)return true;
  }
  return false;
}
function pair(p,{pose,arms},edges=b.reference(p),ref=f.reference(p)){
  const g=m.shape(p,pose),s=b.shoulders(b.simulate(p,pose,{},edges),g,-1);
  const alternate=m.figure(m.shape(p,h.centered(pose,arms))).body;
  const harness=[...s.panels,...s.zones.filter(b.primary)].map(bounds);
  const shoulders=harness.filter(v=>v.mesh.name.endsWith(' yoke'));
  const body=s.body.filter(v=>!isFore(v)&&!h.distal(v));
  const trunk=body.filter(v=>v.name==='Trunk').map(bounds);
  const head=body.filter(v=>['Head','Neck'].includes(v.name)).map(bounds);
  const blocks=f.follow(ref,f.sample(s),f.scale(p),true);
  function assess(parts){
    const hands=parts.filter(h.distal).map(bounds),fore=parts.filter(isFore).map(bounds);
    const shoulder=overlaps(hands,shoulders),handHarness=shoulder||overlaps(hands,harness);
    const foreHarness=overlaps(fore,harness);
    const armGear=[...hands,...fore].some(v=>blocks.some(box=>c.crosses(box,v.mesh)));
    return {trunk:overlaps(hands,trunk),head:overlaps(hands,head),shoulder,handHarness,
      foreHarness,foreTrunk:overlaps(fore,trunk),armGear,armHarness:handHarness||foreHarness};
  }
  const original=assess(s.body),midpoint=assess(alternate);
  // Unchanged parts cannot cause a transition by themselves. Only inspect them
  // when one arm configuration changes a drawing's overall issue flag.
  let change=0;
  if(original.armHarness!==midpoint.armHarness&&!score({...s,body}).flags.any)
    change=midpoint.armHarness?1:-1;
  return {original,midpoint,change};
}
function batch(rows){
  return profiles.map(p=>{
    const edges=b.reference(p),ref=f.reference(p);
    return rows.map(r=>pair(p,r,edges,ref));
  });
}
if(require.main===module)process.stdout.write(JSON.stringify(batch(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={pair,batch,overlaps,bounds};
