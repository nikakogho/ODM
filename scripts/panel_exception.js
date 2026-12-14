'use strict';
// Virtual surface flags only. Never return survey dimensions or coordinates.
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),r=require('../desk/rig-panels');
const rims=require('../desk/waist-rims'),curve=require('../desk/belt-curve'),shape=require('../desk/shoulder-shape');
const {audit,crossingFaces}=require('./rig_audit');
const {height}=require('../project/belt-joint'),{poses}=require('../project/rig-poses');
const step=poses.find(q=>q.id==='right-step');

function drawings(p,n){
  const g=m.shape(p,step),raw=r.simulate(p,step,'wrap',{iterations:12,resolution:n,...b.combined});
  const previous=b.shoulders(b.deform(raw,g,b.combined.taper),g,-1);
  const level=shape.apply(rims.build(raw,g,true),g,'medium');
  const curved=curve.change(level,curve.reference(p,n),height);
  if(curved.panels!==level.panels)throw Error('Curve changed a panel');
  return {previous,level,curved};
}

// A proper crossing surviving isolation of a triangle pair is a positive
// witness. The intact-mesh audit remains authoritative for edge contacts.
function sharedTriangle(part,belt){
  const touching=crossingFaces(part,[belt]);
  const face=i=>part.indices.slice(3*i,3*i+3);
  for(const i of touching)for(let j=0;j<part.indices.length/3;j++){
    const a=face(i),d=face(j);
    if(a.filter(k=>d.includes(k)).length>=2)continue;
    if(audit([{...part,indices:a.concat(d)}],[]).self.length)return true;
  }
  return false;
}
function inspect(scene){
  const belt=rims.waist(scene);
  const {self,body,degenerate}=audit(scene.panels,[belt]);
  if(degenerate.length)throw Error('Unexpected degenerate panel or waist');
  const samePanel=self.filter(k=>body.includes(k));
  const shared=samePanel.filter(k=>sharedTriangle(scene.panels.find(p=>p.name===k),belt));
  return {fold:self,belt:body,samePanel,shared};
}
function compare(p,n){
  const {previous,level,curved}=drawings(p,n);
  return {previous:inspect(previous),level:inspect(level),curved:inspect(curved)};
}
if(require.main===module){
  const {profiles,n}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(profiles.map(p=>compare(p,n))));
}
module.exports={drawings,sharedTriangle,inspect,compare};
