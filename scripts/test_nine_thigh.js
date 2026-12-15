'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {exclude}=require('./nine_thigh');

test('A witness must cover the full lateral and height intervals',()=>{
  assert.equal(exclude(149,-100,350,-101,-99),null);
  assert.equal(exclude(-75,-175,350,-102,-100),null);
  assert.equal(exclude(0,-100,350,-102,-100),null);
  for(const s of [-1,1]){
    const span=exclude(s*40,-156,350,-102,-100);
    assert.ok(span);
    for(const x of [73.5,75,76.5])for(const y of [-102,-100])for(const z of span){
      assert.ok(Math.hypot(s*x-s*40,y+156)<75);
      assert.ok(Math.abs(z-350)<27.45);
    }
  }
});
