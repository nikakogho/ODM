'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),f=require('../desk/fixed'),c=require('../desk/carried');
const {profiles}=require('../project/rig-profiles');
const result=require('../project/fixed-motion');
const {report}=require('./fixed_rise');
const cloud=[[0,0,0],[1,0,0],[0,2,0],[0,0,4],[-2,1,1]];
const close=(x,y)=>assert.ok(m.len(m.sub(x,y))<1e-8);
test('recover a proper rigid rotation and translation including planar points',()=>{
  const frame=m.frame([1,-7,5],[4,-2,-1],[1,5,1]);
  const move=v=>frame.point(...v);
  for(const source of [cloud,cloud.slice(0,3)]){
    const fit=f.fit(source,source.map(move));
    for(const v of cloud)close(fit.move(v),move(v));
  }
  const t=f.fit(cloud,cloud.map(([x,y,z])=>[-x,y,z]));
  close(m.cross(t.rotate(m.X),t.rotate(m.Y)),t.rotate(m.Z));
  assert.throws(()=>f.fit(cloud,[]),/Unmatched/);
  const line=[m.X,m.X,[0,0,0]];
  assert.throws(()=>f.fit(line,line),/Ambiguous/);
  assert.throws(()=>f.sample({panels:[]}),/intact/);
});
test('constant dimensions, standing identity and no leakage from interior points',()=>{
  for(const p of profiles){
    const ref=f.reference(p),size=f.scale(p),points=structuredClone(ref.points);
    assert.equal(points.ends.length,4);
    assert.equal(points.interior.length,70);
    const standing=c.boxes(ref.g,'pelvis',size);
    close(m.mul(standing[0].half,p.stature),m.mul([26,41,17],1728));
    for(const pivot of [true,false]){
      for(const [i,box] of f.follow(ref,points,size,pivot).entries()){
        close(box.center,standing[i].center);
        box.axes.forEach((v,j)=>close(v,standing[i].axes[j]));
      }
    }
    points.interior[6][1]+=5;
    const boxes=f.follow(ref,points,size);
    close(boxes[0].center,standing[0].center);
    const shift=f.measure(ref,points,boxes.map(box=>({box})),size);
    assert.ok(Math.abs(shift.rms-500/(82*size*Math.sqrt(70)))<1e-8);
  }
});
test('all previous sampled totals, both clips and expected differences',()=>{
  const old=require('../project/carried-space');
  const r=result.sampled;
  assert.deepEqual(r.changes.pelvis,{added:5,removed:3});
  for(const [key,prior] of Object.entries({sampled:old.sampled,...old.byRecording})){
    const row=key==='sampled'?r:result.byRecording[key];
    for(const layout of ['pelvis','trunk','sides']){
      for(const flag of ['any','body','harness'])assert.equal(row.scaled[layout][flag],prior[layout][flag]);
    }
    const {trunk,pivot,fit}=row.fixed;
    assert.ok(pivot.rms.p95<trunk.rms.p95&&fit.rms.p95<pivot.rms.p95);
    assert.equal(pivot.addedVsTorso,0);
    assert.equal(trunk.any,0);
    assert.ok(fit.addedVsTorso>0);
  }
  assert.equal(r.n,8606);
  assert.equal(r.fixed.fit.any,2762);
});
test('rise experiment reproduces the original no-rise reference and preserves adverse controls',()=>{
  const runs=report();
  assert.deepEqual(runs,require('../project/fixed-rise'));
  for(const id of ['trunk','pivot']){
    const row=result.pooled.fixed[id];
    assert.equal(runs[0][id].p95,row.rms.p95);
    assert.equal(runs[0][id].any,row.any);
    assert.ok(runs[3][id].any>0);
    assert.equal(runs[4][id].any,0);
  }
  assert.equal(runs[4].worse,171);
});
