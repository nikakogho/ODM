'use strict';
const assert=require('node:assert/strict'),test=require('node:test');
const {stamp,width,height,fill}=require('./side_depth');
const samples=require('./side_samples');
test('ignore cell boundaries and rear points, mirror and round depth forward',()=>{
  const g=new Int16Array(width*height).fill(32767);
  stamp(g,.25,-149.9,-10);
  stamp(g,.1,-149.9,-149.99);
  assert.equal(g[1],32767);
  assert.equal(g[0],32767);
  stamp(g,-.1,-149.9,-123.456);
  stamp(g,.1,-149.9,-102.123);
  assert.equal(g[0],-12345);
});
test('interior samples stay in the triangle',()=>{
  const g=new Int16Array(width*height).fill(32767);
  const tri=[[.1,-149.9,-100.001],[6.1,-149.9,-100.001],[.1,-143.9,-100.001]];
  fill(g,...tri);
  assert.equal(g[8*width+8],-10000);
  assert.equal(g[16*width+16],32767);
  const bits=Buffer.alloc(7*570*770/8+1);
  samples.fill(bits,...tri);
  const has=(x,y,z)=>{const k=(x*570+y)*770+z;return !!(bits[k>>>3]&(1<<(k%8)));};
  assert.ok(has(1,1,319));
  assert.ok(!has(2,5,319));
});
