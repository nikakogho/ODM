'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const step=require('./step_replay'),full=require('./thigh_choice'),{poses}=require('../project/rig-poses');
const {profiles}=require('../project/rig-profiles'),m=require('../desk/rig-model');
const axis=require('./path_axis'),menu=require('./path_menu'),curve=require('../desk/belt-curve');
const {vertex}=require('../desk/waist-rims'),{paths}=require('./band_settings');
const p=profiles.find(v=>v.id==='middle');
test('paired full-body replay reconstructs the two archived settings independently',()=>{
  const sample=[poses[0],poses.find(q=>q.id==='left-turn'),poses.find(q=>q.id==='right-step')];
  for(const n of [28,56]){
    const results=step.replay(p,sample,n,1);
    for(const [name,d] of [['current',.25],['full',.5]]){
      const original=full.assess(p,n,d,sample);
      [m.standing(),...sample].forEach((q,i)=>assert.deepEqual(results[i][name],original[q.id]));
    }
  }
});
test('one affine change preserves transverse components and scales projected length',()=>{
  const parts=axis.panels(p,m.standing(),curve.reference(p,28));
  for(const panel of parts){
    assert.deepEqual(axis.adjust(panel,1,true).positions,panel.positions);
    const u=m.unit(m.sub(vertex(panel,42),vertex(panel,2)));
    const shifted=axis.adjust(panel,1.2,true);
    for(let j=0;j<45;j++){
      const old=m.sub(vertex(panel,j),vertex(panel,2)),now=m.sub(vertex(shifted,j),vertex(panel,2));
      assert.ok(m.len(m.cross(u,m.sub(now,old)))<1e-10);
      assert.ok(Math.abs(m.dot(u,now)-1.2*m.dot(u,old))<1e-10);
    }
  }
  const a=paths(parts),b=paths(parts.map(part=>axis.adjust(part,.85,false)));
  assert.ok(a.every((v,i)=>Math.abs(v.path*.85-b[i].path)<1e-9));
});
test('extrema preserve worst errors across poses and all reference settings',()=>{
  const build=profiles[3],w=curve.reference(build,28);
  const frames=poses.map(q=>axis.vector(build,axis.panels(build,q,w)));
  const v=menu.run(build,menu.baseline(28)),ref=axis.references();
  for(const key of ['edge','path']){
    const bound=axis.extreme(frames,key);
    for(const t of ref.quarter20Axis){
      const direct=Math.max(...frames.map(f=>Math.max(...f[key].map((d,i)=>100*Math.abs(d/t[key][i]-1)))));
      assert.ok(Math.abs(direct-axis.peak(bound,t[key]))<1e-9);
    }
    assert.ok(Math.abs(axis.peak(bound,ref.originalUniform[4][key])-
      Math.max(...v.motion[key].flat().map(x=>100*Math.abs(x-1))))<1e-9);
  }
});
test('same standing and moving geometry at both ring resolutions on the example builds',()=>{
  for(const profile of profiles){
    const a=menu.run(profile,menu.baseline(28),28),b=menu.run(profile,menu.baseline(56),56);
    for(const key of ['edge','path'])for(const group of ['standing','motion']){
      const values=b[group][key].flat();
      assert.ok(a[group][key].flat().every((x,i)=>Math.abs(x-values[i])<1e-9));
    }
  }
});
