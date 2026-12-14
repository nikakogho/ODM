'use strict';
const assert=require('node:assert/strict'),view=require('../desk/guided-view'),study=require('./sole_mesh');
const m=require('../desk/rig-model'),{profiles}=require('../project/rig-profiles');
const {preview}=require('../project/guided-fit'),{poses}=require('../project/rig-poses');
assert.equal(profiles.length,13);
assert.equal(poses.length,16);
for(const profile of profiles){
  const feet=study.feet(profile,32),offsets=study.offsets(profile);
  function check(parts,shifts,origin,scale){
    for(const [i,name] of ['L foot','R foot'].entries()){
      const xyz=parts.find(p=>p.name===name).positions;
      assert.equal(xyz.length,feet[i].length*3);
      feet[i].forEach((v,j)=>{
        const actual=m.mul(m.sub(xyz.slice(3*j,3*j+3),origin),scale);
        assert.ok(m.len(m.sub(actual,m.add(v,shifts[i])))<1e-7,name);
      });
    }
  }
  for(const sample of Object.values(preview)){
    check(view.mesh(profile,m.standing(),sample,false),[sample.offset,sample.offset],[0,0,0],1);
  }
  for(const pose of poses){
    const g=m.shape(profile,pose);
    check(m.figure(g,32).body,offsets[pose.id],g.spine.o,profile.stature/640);
  }
}
console.log('Standing viewer and all held leg positions match on both feet.');
