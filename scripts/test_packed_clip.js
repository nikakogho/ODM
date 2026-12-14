'use strict';
const assert=require('node:assert/strict'),{test}=require('node:test');
const {cut}=require('./packed_clip');
test('a sloping triangle is limited at its clipped edge, with no vertex inside',()=>{
  const box={rect:[3,4,2,3],limit:-60};
  cut(box,[0,0,-100],[10,0,-110],[0,10,-120]);
  assert.equal(box.limit,-110);
  cut(box,[-9,0,-200],[0,0,-200],[0,9,-200]);
  assert.equal(box.limit,-110);
});
test('a triangle meeting the reflected boundary is included conservatively',()=>{
  const box={rect:[-4,-3,2,3],limit:-60};
  cut(box,[-3,1,-98],[-3,4,-101],[0,3,-98]);
  assert.equal(box.limit,-100);
});
