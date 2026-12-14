const test=require('node:test'),assert=require('node:assert/strict');
const motion=require('../project/carried-motion');
const waist=require('../project/fixed-waist');
const {report}=require('./fixed_waist');
test('whole waist flags match earlier harness replay at the original resolution',()=>{
  const controls=[motion.pooled[0],motion.pooled[1],motion.alongTorso[1],motion.pooled[2],motion.alongTorso[2]];
  for(const [i,id] of ['none','quarterPelvis','quarterTorso','pelvis','torso'].entries()){
    const control=controls[i];
    assert.equal(waist[28][id].none,control.n-control.counts.waist);
    for(const n of [28,56])assert.equal(Object.values(waist[n][id]).reduce((a,v)=>a+v),control.n);
  }
});
test('both resolutions replicate the waist surface breakdown',()=>assert.deepEqual(report(),waist));
