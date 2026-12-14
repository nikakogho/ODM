'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const map=require('./shoulder_map'),shape=require('../desk/shoulder-shape'),view=require('../desk/shoulder-view');
const {bodyAt}=require('./rig_arms'),{crossingFaces}=require('./rig_audit'),m=require('../desk/rig-model');
const study=require('./shoulder_shape'),space=require('./shoulder_space'),fine=require('./shoulder_fine');
const data=require('../project/shoulder-map'),result=require('../project/shoulder-shape');
const refined=require('../project/shoulder-fine'),clearance=require('../project/shoulder-space');
test('standing control, full strip widths, chest endpoints and rear halves stay fixed',()=>{
  for(const p of map.profiles){
    const {scene,g}=map.make(p,map.poses[6]);
    for(const k of study.keys)for(const prev of map.yokes(scene)){
      const next=shape.move(prev,g,k);
      assert.deepEqual(next.positions.slice(0,9),prev.positions.slice(0,9));
      assert.deepEqual(next.positions.slice(45),prev.positions.slice(45));
      for(let row=0;row<11;row++){
        const ends=v=>m.sub(v.slice(9*row,9*row+3),v.slice(9*row+6,9*row+9));
        assert.ok(m.len(m.sub(ends(prev.positions),ends(next.positions)))<1e-8);
      }
    }
  }
});
test('browser arm widths and cached shoulder triangles agree with the independent full scan',()=>{
  const p=map.profiles[0];
  for(const q of [m.standing(),map.poses[6],map.poses[13]]){
    const {scene,g}=map.make(p,q);
    for(const [k,v] of Object.entries(map.factors)){
      const body=bodyAt(scene.body,g,v);
      assert.deepEqual(view.resize(scene.body,g,k),body);
      for(const strip of map.yokes(scene)){
        const traced=new Set(Object.values(map.trace(strip,map.targets(body))).flat());
        assert.deepEqual(traced,new Set(crossingFaces(strip,body)));
      }
    }
  }
});
test('interior edge distance catches a minimum missed by vertex samples',()=>{
  const a=m.surface('a','test','',[[[0,0,0],[2,0,0]],[[0,-1,0],[2,-1,0]]]);
  const b=m.surface('b','test','',[[[1,-2,1],[1,1,1]],[[1,-2,2],[1,1,2]]]);
  assert.equal(space.separation(a,b),1);
  assert.equal(space.separation(b,a),1);
});
test('recompute the original map, alternatives and adjacent panel checks offline',()=>{
  assert.deepEqual(map.viewer(),data.viewer);
  assert.deepEqual(study.viewer(),result.viewer);
  assert.deepEqual(space.viewer(),clearance.viewer);
});
test('case totals, control pairs, archived hashes and finer samples reconcile',()=>{
  const joint=require('../project/shoulder-joint'),jointStudy=require('./shoulder_joint');
  for(const report of [data,result,refined,clearance,joint]){
    assert.equal(report.sampled.n,8606);
    for(const [file,hash] of Object.entries(report.sources))
      assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),hash,file);
  }
  jointStudy.verify(joint.sampled,t=>t.sampled);
  fine.verify(refined.sampled,require('../project/width-check').sampled);
  for(const group of ['byBuild','byClip']){
    for(const [key,row] of Object.entries(result[group]))study.verify(row,data[group][key]);
    for(const k of study.keys){
      assert.equal(clearance.sampled[k].total,0);
      for(const report of [result,refined])for(const id of ['fixed',...study.names]){
        const item=report.sampled[k][id];
        assert.equal(item.total,report.sampled.base[id].total+item.added-item.cleared);
        for(const field of ['added','cleared','total','addedPair','clearedPair'])
          assert.equal(Object.values(report[group]).reduce((n,t)=>n+t[k][id][field],0),item[field]);
      }
    }
  }
  for(const [n,r] of [[28,result],[56,refined]]){
    assert.equal(joint.sampled[n].strip.medium,r.sampled.medium['original-original'].total);
    assert.equal(joint.sampled[n].flag.added+joint.sampled[n].newIssues,0);
    assert.equal(joint.sampled[n].gear.medium+joint.sampled[n].waist.medium,0);
  }
});
