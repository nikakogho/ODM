'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {behind,run}=require('./nine_sweep');
const shift=require('./nine_shift'),{poses}=require('../project/rig-poses');

test('a rotated plane rejects only surfaces entirely in front',()=>{
  const keep=behind({o:[12,13,14],z:[-1,0,0]},10);
  assert.equal(keep({positions:[12,13,14,21,33,0]}),false);
  assert.equal(keep({positions:[12,13,14,22,33,0]}),true);
  assert.equal(keep({positions:[12,13,14,22-1e-6,33,0]}),true);
  assert.equal(keep({positions:[24,13,14,18,33,0]}),true);
  assert.throws(()=>keep({positions:[NaN,0,0]}));
});

test('sparse replay matches the original calls on every reference action',()=>{
  for(const n of [28,56]){
    const payload={n,id:'heavy',frames:poses};
    const direct=shift.run({...payload,shifts:[{up:0,back:0},{up:0,back:10}]});
    const {hits,count}=run(payload);
    assert.equal(count,poses.length);
    const empty=()=>({body:[],harness:[]});
    const recovered=Array.from({length:count},()=>[[empty(),empty()],[empty(),empty()]]);
    for(const [i,old,newer] of hits)recovered[i]=[old,newer];
    assert.deepEqual(recovered,direct);
    assert.equal(hits.length,1);
    assert.equal(poses[hits[0][0]].id,'left-turn');
  }
});
