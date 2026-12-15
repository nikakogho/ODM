'use strict';
const assert=require('node:assert/strict'),test=require('node:test');
const {inside}=require('./nine_detour');

test('finite links must enter the box interior',()=>{
  const centre=[-2,5,1],mm=[4,4,6];
  assert.equal(inside([-3,5,-8],[-3,5,9],centre,mm),true);
  assert.equal(inside([-3,5,-8],[-3,5,-2],centre,mm),false);
  assert.equal(inside([0,5,-8],[0,5,9],centre,mm),false);
  assert.equal(inside([2,8,1],[-1,5,1],centre,mm),true);
  assert.equal(inside([1,5,4],[-1,5,6],centre,mm),false);
});
