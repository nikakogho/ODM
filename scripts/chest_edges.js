'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const {audit,crossingFaces}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles');

function regions(chest,arms){
  const width=chest.positions.length/12;
  if(!Number.isInteger(width)||chest.indices.length!==18*width)throw Error('Expected four rings');
  const faces=crossingFaces(chest,arms);
  const strips=new Set(faces.map(id=>Math.floor(id/(2*width))));
  return {hit:faces.length>0,lower:strips.has(0),interior:strips.has(1),upper:strips.has(2),
    upperOnly:strips.has(2)&&strips.size===1,interiorOnly:strips.has(1)&&strips.size===1};
}

function check(p,q,resolution=28){
  const g=m.shape(p,q),base={...m.figure(g,resolution),panels:[]};
  const chest=scene=>scene.zones.find(v=>v.name==='Chest');
  const arms=base.body.filter(v=>v.name.endsWith(' arm'));
  const trunk=base.body.filter(v=>v.name==='Trunk');
  const original=chest(b.deform(base,g)),tapered=chest(b.deform(base,g,true));
  const raw=chest(base),positions=[];
  for(let i=0;i<raw.positions.length;i+=3)
    positions.push(...b.chestSide(raw.positions.slice(i,i+3),g));
  const before={...raw,positions};
  const initial=regions(original,arms),final=regions(tapered,arms);
  const unshaped=regions(before,arms);
  const trunkHit=audit([before],trunk).body.length>0;
  const restored=final.hit&&!unshaped.hit;
  return {original:initial,tapered:final,before:unshaped,trunkHit,restored,
    restoredTrunk:restored&&trunkHit,removed:!final.hit&&unshaped.hit,
    added:!initial.hit&&final.hit,cleared:initial.hit&&!final.hit};
}
if(require.main===module){
  const req=JSON.parse(fs.readFileSync(0,'utf8'));
  const rows=req.survey?req.survey.map(p=>check(p,m.standing())):
    req.poses.flatMap(q=>profiles.map(p=>check(p,q)));
  process.stdout.write(JSON.stringify(rows));
}
module.exports={regions,check};
