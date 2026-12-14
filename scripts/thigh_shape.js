'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),legs=require('../desk/leg-audit');
const {controls}=require('./leg_conflicts');

const ratios=[1,1.2,1.3];
const {stance}=legs;

// For symmetric standing tubes, crossing the centre plane implies meeting the mirror image.
// This check uses only the extrema of the mesh, independently of the triangle audit.
function mirrored(mesh){
  const xs=mesh.positions.filter((v,i)=>i%3===0);
  return Math.min(...xs)<0&&Math.max(...xs)>0;
}
function check(p,q,ratio,resolution=28){
  const g=m.shape(p,q,ratio);
  const scene=m.figure(g,resolution,b.combined.drop,b.combined.matchGap);
  const {bands,thighs,left,right}=legs.inspect(scene);
  if(q.id==='stand'){
    if(mirrored(scene.body.find(v=>v.name==='R thigh'))!==thighs||
       mirrored(scene.zones.find(v=>v.name==='R thigh band'))!==bands)
      throw Error('Standing triangle audit and mirror plane disagree');
  }
  return {bands,thighs,left:!!left.length,right:!!right.length,
    pelvis:left.includes('Pelvis')||right.includes('Pelvis'),
    oppositeLeg:left.includes('R thigh')||right.includes('L thigh')};
}
function compare(p){
  const run=(pose,count=28)=>Object.fromEntries(ratios.map(r=>[r,check(p,pose,r,count)]));
  return {standing:run(controls.standing),closer:run(stance(-2)),wider:run(stance(2)),
    step:run(controls.rightStep),fineStep:run(controls.rightStep,56)};
}
if(require.main===module){
  const rows=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(rows.map(compare)));
}
module.exports={check,compare,ratios,stance};
