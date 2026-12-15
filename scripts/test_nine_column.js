'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {layouts,merge,exclude}=require('./nine_column');
const {profiles}=require('../project/rig-profiles');

test('All six stacks leave the back and depth settings unchanged',()=>{
  for(const p of profiles){
    const variants=layouts(p),{base}=variants;
    assert.equal(Object.keys(variants).length,7);
    for(const [name,v] of Object.entries(variants)){
      if(name==='base')continue;
      const front=[4,7,8];
      for(const [i,item] of v.entries()){
        if(!front.includes(i))assert.deepEqual(item,base[i]);
        else {
          assert.equal(item.centre[0],0);
          assert.equal(item.centre[2],base[i].centre[2]);
        }
      }
      const start=Number(name.slice(-2));
      assert.ok(Math.abs(Math.min(...front.map(i=>v[i].centre[1]-v[i].mm[1]/2))-start)<1e-8);
      assert.ok(Math.abs(Math.max(...front.map(i=>v[i].centre[1]+v[i].mm[1]/2))-start-382.2)<1e-8);
    }
  }
});
test('Every reported height contains the witness over the whole shift',()=>{
  assert.equal(exclude(75,200,35,30),null);
  assert.equal(exclude(0,200,30,30),null);
  assert.equal(exclude(0,200,54.9,30),null);
  for(const x of [-74,-50,0,10,60]){
    const [a,b]=exclude(x,200,40,30);
    for(const h of [a,200,b]){
      assert.ok(Math.hypot(x,200-h)<75);
      for(const shift of [0,15,30])assert.ok(0<40-shift&&40-shift<54.9);
    }
  }
  assert.deepEqual(exclude(0,200,10,0),[125.1,274.9]);
  assert.equal(exclude(0,90,36,30)[0],85);
  assert.equal(exclude(0,320,36,30)[1],353.4);
});
test('Interval union preserves genuine gaps',()=>{
  assert.deepEqual(merge([[8,10],[1,3],[5,7],[3,6],[9,9.5]]),[[1,7],[8,10]]);
});
