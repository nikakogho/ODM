'use strict';
const fs=require('node:fs'),h=require('../desk/hand'),m=require('../desk/rig-model');
const b=require('../desk/rig-bands'),f=require('../desk/fixed'),c=require('../desk/carried');
const {score}=require('./rig_bands'),{audit}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles');

function evaluate(p,q,directions,edges=b.reference(p),ref=f.reference(p)){
  const g=m.shape(p,q),scene=b.shoulders(b.simulate(p,q,{},edges),g,-1);
  // Isolate unchanged crossings once, then add back hand and thumb against
  // each target. Neither the bands nor the gear depends on the hand mesh.
  const core={...scene,body:scene.body.filter(x=>!h.distal(x))};
  const fixed=score(core).flags.any;
  const blocks=f.inspect(core,g,ref,f.sample(scene),'pivot',f.scale(p));
  const gear=blocks.some(t=>t.body.length||t.harness.length);
  const torso=core.body.filter(p=>p.name==='Trunk');
  const harness=[...core.panels,...core.zones.filter(b.primary)];
  const shoulders=harness.filter(x=>x.name.endsWith(' yoke'));
  if(torso.length!==1||shoulders.length!==2)throw Error('Missing surface');
  const next=h.apply(scene,g,directions);
  function one(body,side){
    const parts=body.filter(x=>h.distal(x)&&x.name.startsWith(side));
    const trunkHits=audit(parts,torso).body;
    const hits=audit(harness,parts).body;
    return {trunk:!!trunkHits.length,thumb:trunkHits.includes(side+' thumb'),
      shoulder:hits.some(x=>x.endsWith(' yoke')),contact:!!hits.length,
      gear:blocks.some(t=>parts.some(p=>c.crosses(t.box,p)))};
  }
  function combine(l,r){
    return {leftTrunk:l.trunk,leftThumb:l.thumb,leftShoulder:l.shoulder,
      trunk:l.trunk||r.trunk,shoulder:l.shoulder||r.shoulder,
      handHarness:l.contact||r.contact,harness:fixed||l.contact||r.contact,
      gear:gear||l.gear||r.gear};
  }
  const left=one(scene.body,'L'),right=one(scene.body,'R');
  const a=one(next.body,'L'),z=one(next.body,'R');
  return {original:combine(left,right),left:combine(a,right),right:combine(left,z),both:combine(a,z)};
}
function batch(rows){
  return profiles.map(p=>{
    const edges=b.reference(p),ref=f.reference(p);
    return rows.map(({pose,hands})=>evaluate(p,pose,hands,edges,ref));
  });
}
if(require.main===module)process.stdout.write(JSON.stringify(batch(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={evaluate,batch};
