'use strict';
const fs=require('node:fs'),h=require('../desk/hand'),m=require('../desk/rig-model');
const b=require('../desk/rig-bands'),f=require('../desk/fixed'),c=require('../desk/carried');
const {score}=require('./rig_bands'),{audit}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles');
const limb=p=>h.distal(p)||p.name.endsWith(' forearm');
const {centered}=h;
function evaluate(p,{pose,hands,arms},edges=b.reference(p),ref=f.reference(p)){
  const g=m.shape(p,pose),base=b.shoulders(b.simulate(p,pose,{},edges),g,-1);
  const alt=m.shape(p,centered(pose,arms));
  const core={...base,body:base.body.filter(x=>!limb(x))};
  const fixed=score(core).flags.any;
  const blocks=f.inspect(core,g,ref,f.sample(base),'pivot',f.scale(p));
  const gear=blocks.some(t=>t.body.length||t.harness.length);
  const torso=core.body.filter(p=>p.name==='Trunk');
  const harness=[...core.panels,...core.zones.filter(b.primary)];
  const head=core.body.filter(p=>['Head','Neck'].includes(p.name));
  const altLimbs={body:m.figure(alt).body.filter(limb)};
  function inspect(body){
    const distal=body.filter(h.distal),fore=body.filter(p=>p.name.endsWith(' forearm'));
    const handTrunk=audit(distal,torso).body,handHarness=audit(harness,distal).body;
    const foreHarness=audit(harness,fore).body;
    return {trunk:!!handTrunk.length,thumb:handTrunk.includes('L thumb'),
      shoulder:handHarness.some(x=>x.endsWith(' yoke')),handHarness:!!handHarness.length,
      head:!!audit(distal,head).body.length,foreTrunk:!!audit(fore,torso).body.length,
      foreHarness:!!foreHarness.length,harness:fixed||!!handHarness.length||!!foreHarness.length,
      gear:gear||blocks.some(t=>body.some(p=>c.crosses(t.box,p)))};
  }
  return {original:inspect(base.body.filter(limb)),midpoint:inspect(altLimbs.body),
    combined:inspect(h.apply(altLimbs,alt,hands).body)};
}
function batch(rows){
  return profiles.map(p=>{
    const edges=b.reference(p),ref=f.reference(p);
    return rows.map(r=>evaluate(p,r,edges,ref));
  });
}
if(require.main===module)process.stdout.write(JSON.stringify(batch(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={evaluate,batch,centered};
