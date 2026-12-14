'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),fixed=require('../desk/fixed'),gear=require('../desk/carried');
const side=require('../desk/side-boxes'),view=require('../desk/posture-view'),study=require('../project/posture-side');
const {profiles}=require('../project/rig-profiles');
const {dimensions}=require('./pack_motion'),{check}=require('./posture_side');
test('both side orientations preserve inner faces, lower edges and depth centre',()=>{
  for(const p of profiles){
    const q=m.standing(),base=gear.boxes(m.shape(p,q),'sides',fixed.scale(p));
    for(const k of ['turned','smallest']){
      const boxes=side.make(p,q,dimensions[k]);
      boxes.forEach((v,i)=>{
        const old=base[i];
        assert.equal(v.center[2],old.center[2]);
        assert.ok(Math.abs(v.center[1]-v.half[1]-old.center[1]+old.half[1])<1e-9);
        assert.ok(Math.abs(Math.abs(v.center[0])-v.half[2]-Math.abs(old.center[0])+old.half[2])<1e-9);
        v.half.forEach((w,j)=>assert.ok(Math.abs(w*p.stature/320-dimensions[k][j])<1e-9));
      });
    }
  }
  assert.throws(()=>side.make(profiles[0],m.standing(),[0,1,2]));
});
test('the middle preview retains a standing overlap and the forward counterexample',()=>{
  const p=profiles.find(p=>p.id==='middle');
  const d=check(p);
  assert.deepEqual(d,study.drawings.find(v=>v.id===p.id));
  assert.ok(d.rows[0].turned.body.includes('R arm'));
  assert.deepEqual(d.rows.find(v=>v.pose==='both-forward').turned,{body:[],harness:[]});
  const html=view.panel({'posture-side':{counts:study.counts,cases:study.cases.length,
    balanced:study.cases.filter(c=>c.balanced).length}});
  assert.match(html,/182 of 182/);
  assert.match(html,/204 of 221/);
});
