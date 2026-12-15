'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {hit,clip,distance2,bothSides,checkPair}=require('./nine_pair');

test('End planes clip triangles that span the whole cylinder',()=>{
  const triangle=[[0,0,-10],[0,1,65],[2,2,65]];
  const cut=clip(clip(triangle,0,1),54.9,-1);
  assert.equal(cut.length,4);
  for(const p of cut)assert.ok(p[2]>=0&&p[2]<=54.9);
  assert.ok(hit(triangle.flat(),0,0,0));
  assert.equal(hit(triangle.flat(),0,0,66),false);
});
test('Face, edge and tangent contacts survive even when all vertices are outside',()=>{
  assert.equal(distance2([[-200,-100],[200,-100],[0,200]],0,0),0);
  assert.equal(distance2([[1,1],[1,1],[1,1]],2,1),1);
  const a=[[-80,75,16],[80,75,16],[0,120,15]];
  assert.ok(hit(a.flat(),0,0,0));
  assert.equal(hit(a.flat(),0,-.01,0),false);
  assert.ok(hit(a.flat(),0,-.01,0,.02));
  assert.equal(hit(a.flat(),0,0,16.1),false);
});
test('Reversing x is equivalent to reflecting the complete drawing',()=>{
  const mesh=[-85,50,-10,-82,55,24,-90,54,38];
  for(const x of [-26,-11,0,11,26]){
    const reverse=mesh.map((v,i)=>i%3?v:-v);
    assert.equal(hit(mesh,x,35,0),hit(reverse,-x,35,0));
  }
});
test('A mirror intersection keeps depth and height together',()=>{
  const a={x:[-2,-1],y:[90,132],z:[2,4]},b={x:[1,2],y:[105,150],z:[4,6]};
  assert.deepEqual(bothSides([a,b]),[]);
  const result=bothSides([a,{...b,z:a.z}]);
  assert.deepEqual(result.map(v=>v.y),[[105,132],[105,132]]);
});
test('A clearance expansion cannot leave the cached envelope or merge the pair',()=>{
  assert.throws(()=>checkPair([],[[0,85,0],[0,245,0]],1));
  assert.throws(()=>checkPair([],[[0,88,2],[0,239,2]],1));
  assert.deepEqual(checkPair([],[[-9,88,2],[36,235,1]],1),[false,false]);
});
