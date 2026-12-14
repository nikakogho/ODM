'use strict';
const assert=require('node:assert/strict');
const {triangle,hits,drawing}=require('./torso_routes');
const m=require('../desk/rig-model');
const profiles=require('../project/rig-profiles').profiles;
const poses=require('../project/rig-poses').poses;
const report=require('../project/torso-routes');
const face=triangle([0,0,0],[4,0,0],[0,4,0]);
for(const [a,b,expect] of [
  [[1,1,1],[1,1,-1],true],[[1,1,1],[1,1,.1],false],
  [[4,4,1],[4,4,-1],false],[[5,1,0],[-2,1,0],true],
  [[1,4,0],[4,1,0],false],[[4,0,0],[5,0,0],true],
  [[1,1,0],[1,1,0],true],[[1,1,0],[1,1,2],true]]){
  assert.equal(hits(a,b,face),expect);
  assert.equal(hits(b,a,face),expect);
}
const p=profiles.find(p=>p.id==='middle');
for(const [id,paths] of Object.entries(report.preview)){
  const q=id==='stand'?m.standing():poses.find(q=>q.id===id);
  const scene=drawing(p,q,64);
  assert.deepEqual(paths.map(path=>path.a),scene.roots.backShoulder);
  // Independent non-coplanar ray/triangle barycentric test on the published examples.
  for(const {a,b,marks} of paths){
    const d=m.sub(b,a),events=[];
    for(const part of scene.parts)for(const {p:[x,y,z]} of part.faces){
      const e=m.sub(y,x),f=m.sub(z,x),r=m.cross(d,f),s=m.sub(a,x),t=m.cross(s,e);
      const det=m.dot(e,r);
      if(Math.abs(det)<1e-10)continue;
      const u=m.dot(s,r)/det,v=m.dot(d,t)/det,at=m.dot(f,t)/det;
      if(u>=0&&v>=0&&u+v<=1&&at>=0&&at<=1)events.push({part:part.name,at});
    }
    assert.deepEqual(events.map(e=>e.part),marks.map(e=>e.part));
    assert.ok(events.every((e,i)=>Math.abs(e.at-marks[i].at)<1e-10));
  }
}
console.log('Triangle checks and both synthetic previews passed');
