'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const between=require('./belt_between'),survey=require('./current_survey'),map=require('./belt_map');
const rims=require('../desk/waist-rims'),source=require('./shoulder_map'),curve=require('../desk/belt-curve');
const m=require('../desk/rig-model'),prior=require('./combined'),{height}=require('../project/belt-joint');

test('cached grid reproduces the full belt and body at every grouped pose',()=>{
  for(const p of source.profiles)for(const n of map.resolutions){
    const ref=between.reference(p,n);
    for(const q of [m.standing(),...source.poses]){
      const {scene}=map.make(p,q,n);
      const current=curve.change(scene,ref.weights,height);
      const fast=between.pair(p,q,n,ref);
      assert.deepEqual(fast.body,current.body);
      assert.deepEqual(fast.level,rims.waist(scene));
      assert.deepEqual(fast.curve,rims.waist(current));
      assert.ok(rims.check(current)<1e-7);
    }
  }
});
test('survey controls and named surface pairs reproduce the earlier comparison',()=>{
  for(const p of source.profiles){
    const original=prior.surveyPair(p),score=survey.compare(p,28);
    for(const key of Object.keys(original)){
      const {pairs,...lower}=score[key].lower;
      assert.deepEqual(lower,original[key].combined);
      for(const row of [score[key].lower,score[key].next]){
        assert.equal(row.harness,!!(row.parts.length||row.other.length));
        assert.deepEqual(new Set(row.pairs.map(s=>s.split(' / ')[0])),new Set(row.parts));
      }
    }
  }
});
test('published controls, separate clocks and both grid sizes reconcile',()=>{
  const extra=require('../project/belt-between'),population=require('../project/current-survey');
  const lower=require('../project/combined').survey,selected=require('../project/belt-curve');
  const residual=require('../project/belt-residual');
  assert.equal(residual.n,extra.between.curveAgreement.bothThigh);
  assert.equal(residual.n,extra.between[28].curve.pairs['L thigh']);
  assert.equal(residual.distinctTimes,4);
  for(const row of Object.values(residual.grids)){
    assert.equal(row.crossing,residual.n);
    assert.equal(row.lower,residual.n);
    assert.equal(row.hip+row.round+row.largerCurve,0);
    assert.equal(row.deep,residual.n);
  }
  for(const report of [extra,population,residual])for(const [file,expected] of Object.entries(report.sources))
    assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),expected,file);
  assert.equal(extra.sampled.n,8606);
  assert.equal(extra.between.n,94224);
  for(const [id,row] of Object.entries(extra.counts)){
    assert.equal(row.total,row.incomplete+row.scheduled+row.between);
    assert.equal(extra.byClip[id].n,13*row.between);
  }
  for(const n of map.resolutions){
    for(const [k,h] of [['level',0],['curve',height]]){
      const before=selected.sampled[n][h].body;
      assert.deepEqual(extra.sampled[n][k],{total:before.total,pairs:before.pairs});
    }
    const full=extra.between[n];
    for(const [key,value] of Object.entries(full)){
      for(const group of [extra.byClip,extra.byBuild]){
        const sum=f=>Object.values(group).reduce((s,r)=>s+f(r[n][key]),0);
        assert.equal(sum(x=>x.total),value.total);
        for(const [part,count] of Object.entries(value.pairs))assert.equal(sum(x=>x.pairs[part]||0),count);
      }
    }
    for(const part of new Set([...Object.keys(full.level.pairs),...Object.keys(full.curve.pairs)])){
      const count=k=>full[k].pairs[part]||0;
      assert.equal(count('level')+count('added')-count('cleared'),count('curve'));
    }
    const table=population[n];
    for(const k of ['standing','rightStep','either']){
      const row=table[k];
      if(n===28)assert.deepEqual(row.lower,lower[k].combined);
      for(const item of ['harness','gear']){
        assert.equal(row.lower[item]+row[item].added-row[item].cleared,row.current[item]);
        assert.equal(row[item].total,row.current[item]);
      }
      assert.equal(row.n,5428);
    }
    for(const layout of ['lower','current'])for(const item of ['harness','gear']){
      const sum=table.byMass.reduce((s,r)=>s+r[layout][item],0);
      assert.equal(sum,table.either[layout][item]);
      assert.ok(table.byMass.every(r=>r.n>=30));
      for(const k of ['standing','rightStep'])assert.ok(sum>=table[k][layout][item]);
    }
  }
});
