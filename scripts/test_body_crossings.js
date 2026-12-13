'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {scene}=require('../desk/body-map');
const {audit}=require('../desk/fit-intersections');
const {shell,checkScene,generate}=require('./body_crossings');
const saved=require('../project/body-crossings.json');

test('original comparison reproduces both treatments for every key and challenge',()=>{
  assert.deepEqual(generate(),saved);
  for(const study of [saved.results,saved.coreOnly]){
    assert.deepEqual(Object.keys(study),['fixed','free','half','linked','fit']);
    for(const row of Object.values(study)){
      assert.equal(row.keys.samples,42);
      assert.equal(row.challenge.samples,7);
      for(const trial of row.cases){
        assert.equal(trial.checks.length,7);
        assert.deepEqual(trial.checks[0],trial.checks[5]);
      }
    }
  }
});

test('discard both cap fans and reject an incomplete contour',()=>{
  for(const part of scene().filter(p=>Object.values(saved.pairs).flat().includes(p.name))){
    const result=shell(part);
    assert.equal(part.indices.length-result.indices.length,80*3);
    assert.ok(result.indices.every(i=>i<part.positions.length/3-2));
    assert.throws(()=>shell({...part,indices:part.indices.slice(3)}),/Incomplete/);
  }
});

test('neutral thigh crossings localize to the bevels, excluding cap fans and accents',()=>{
  const parts=scene().filter(p=>Object.values(saved.pairs).flat().includes(p.name));
  const full=checkScene(parts),core=checkScene(parts,true);
  assert.deepEqual(full,checkScene(scene()));
  assert.deepEqual(core,{left:[0,0,0],right:[0,0,0],chest:[0,0,0]});
  for(const side of ['left','right']){
    const [z,b]=saved.pairs[side].map(n=>shell(parts.find(p=>p.name===n)));
    const bevels=z.indices.slice(0,240).concat(z.indices.slice(480));
    const hit=audit([{...z,indices:bevels},{...b,group:'Torso'}]).contacts[0];
    assert.ok(hit.crossing>0);
    assert.equal(hit.crossing,full[side][0]);
  }
});

test('the freely moving comparison preserves its neutral result for each side',()=>{
  for(const r of Object.values(saved.results)){
    for(const d of r.cases)for(const check of d.checks){
      assert.ok(check.left[0]>0 && check.right[0]>0);
    }
  }
  for(const d of saved.coreOnly.free.cases)for(const check of d.checks){
    for(const counts of Object.values(check))assert.deepEqual(counts,[0,0,0]);
  }
});

test('asymmetric steps change which thigh surface crosses',()=>{
  for(const row of saved.coreOnly.linked.cases){
    const [,,right,,left]=row.checks;
    assert.ok(right.right[0]>0 && right.left[0]===0);
    assert.ok(left.left[0]>0 && left.right[0]===0);
  }
});
