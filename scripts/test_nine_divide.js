'use strict';
const assert=require('node:assert/strict'),test=require('node:test');
const {bound}=require('./nine_divide');

test('upper distance includes opposite corners for moving rectangles',()=>{
  const a={x:[-7,1],y:[2,5]},b={x:[1,6],y:[-11,-5]};
  assert.equal(bound([a],[b],20,24).upper,5);
  assert.equal(bound([a],[a],20,24).upper,0);
  assert.equal(bound([a],[],20,24).boxes,0);
});
test('allow exact tangency',()=>{
  const a={x:[0,0],y:[85,85]},b={x:[0,0],y:[236.2,236.2]};
  assert.ok(Math.abs(bound([a],[b],76.2,152.4).upper-75)<1e-9);
});
