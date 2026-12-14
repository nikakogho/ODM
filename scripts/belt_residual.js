'use strict';
// Diagnose only the already-flagged clip and builds. Do not tune the selection sample.
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const rims=require('../desk/waist-rims'),between=require('./belt_between'),map=require('./belt_map');
const {crossingFaces}=require('./rig_audit'),source=require('./shoulder_map');
const {height}=require('../project/belt-joint');
function thigh(body){return body.find(z=>z.name==='L thigh')}
function detail(p,q,n){
  const {scene}=map.make(p,q,n),weights=curve.reference(p,n);
  const belt=h=>rims.waist(curve.change(scene,weights,h));
  const selected=belt(height),faces=crossingFaces(selected,[thigh(scene.body)]);
  const affected=map.locate(scene,{left:faces}).left;
  const atRatio=ratio=>crossingFaces(selected,[thigh(m.figure(m.shape(p,q,ratio),n,.25,true).body)]).length>0;
  return {crossing:!!faces.length,hip:!!affected.fixed.length,
    lower:affected.rows.includes(0),round:atRatio(1),deep:atRatio(1.3),
    largerCurve:crossingFaces(belt(6),[thigh(scene.body)]).length>0};
}
function diagnose(p,frames){
  const ref=between.reference(p,28),rows=[];
  for(const [time,q] of frames){
    const scene=between.pair(p,q,28,ref);
    if(!crossingFaces(scene.curve,[thigh(scene.body)]).length)continue;
    const row={time};
    for(const n of [28,56,84])row[n]=detail(p,q,n);
    if(!row[28].crossing)throw Error('Reduced and full replay disagree');
    rows.push(row);
  }
  return rows;
}
if(require.main===module){
  const {id,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(diagnose(source.profiles.find(p=>p.id===id),frames)));
}
module.exports={diagnose,detail};
