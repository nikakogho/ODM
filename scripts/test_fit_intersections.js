'use strict';

// Run with node --test scripts/test_fit_intersections.js. Only synthetic geometry.
const test = require('node:test');
const assert = require('node:assert/strict');
const {triangleContact, audit} = require('./fit_intersections.js');

const base = [[0,0,0],[4,0,0],[0,4,0]];
const cuts = [[1,1,-1],[1,1,1],[1,3,1]];
const coplanar = [[.1,.1,0],[1,.1,0],[.1,1,0]];
const disjoint = [[3,3,0],[3,1.1,0],[1.1,3,0]];
const reorder = ([a,b,c]) => [[a,b,c],[c,a,b],[b,c,a],[a,c,b],[b,a,c],[c,b,a]];
const move = (tri,dx,dy,dz) => tri.map(([x,y,z]) => [x+dx,y+dy,z+dz]);

function checkBoth(a,b,expected) {
  for (const f of reorder(a)) {
    for (const g of reorder(b)) {
      assert.equal(triangleContact(f,g),expected);
      assert.equal(triangleContact(g,f),expected);
    }
  }
}

test('transverse crossing is independent of order, winding and coordinate axes', () => {
  checkBoth(base,cuts,'crossing');
  const rotate = tri => tri.map(([x,y,z]) => [z+200,x-90,y+30]);
  checkBoth(rotate(base),rotate(cuts),'crossing');
  // Both planes cross the opposite triangle, but the two slices are disjoint.
  checkBoth(base,[[2,2.1,-1],[2,2.1,1],[2,4,1]],null);
});

test('coplanar containment, shared edges, crossing edges and separated triangles with overlapping boxes', () => {
  checkBoth(base,base,'coplanar');
  checkBoth(base,coplanar,'coplanar');
  checkBoth(base,[[0,0,0],[4,0,0],[1,-1,0]],'coplanar');
  checkBoth(base,[[-1,1,0],[4,1,0],[4,2,0]],'coplanar');
  checkBoth(base,disjoint,null);
  const tilt = tri => tri.map(([x,y]) => [x,y,x+y]);
  checkBoth(tilt(base),tilt(disjoint),null);
  checkBoth(tilt(base),tilt(coplanar),'coplanar');
});

test('point and edge contacts count, separated parallel surfaces do not', () => {
  checkBoth(base,[[0,0,0],[0,1,1],[1,0,1]],'touching');
  checkBoth(base,[[0,0,0],[4,0,0],[0,0,3]],'touching');
  checkBoth(base,move(coplanar,0,0,1e-8),'coplanar');
  checkBoth(base,move(coplanar,0,0,1e-5),null);
});

function part(name,group,faces) {
  const positions = faces.flat(2);
  return {name,group,positions,indices:Array.from({length:positions.length/3},(_,i) => i)};
}

test('grouping and original triangle numbers survive spatial sorting and repeated calls', () => {
  const faces = Array.from({length:35},(_,i) => move(base,10*((i*13)%35),0,0));
  const fixtures = [move(cuts,260,0,0),move(coplanar,40,0,0),move(disjoint,120,0,0)];
  const parts = [part('one','Torso',faces),part('two','Torso',[base]),
    part('strap','Top',fixtures),part('trim','Bottom',[cuts]),part('miss','Top',[move(base,0,0,8)])];
  const result = audit(parts);
  assert.deepEqual(audit(parts),result);
  assert.equal(result.testedParts,3);
  assert.equal(result.testedTriangles,5);
  const pairs = result.contacts.map(row => [row.group,row.part,row.torso,row.count]);
  assert.deepEqual(pairs,[['Top','strap','one',2],['Bottom','trim','one',1],['Bottom','trim','two',1]]);
  assert.deepEqual(result.contacts[0].first.crossing,{partTriangle:0,torsoTriangle:2});
  assert.equal(result.contacts[0].coplanar,1);
  assert.equal(result.contactPairs,4);
  const brute = fixtures.flatMap(face => faces.map(target => triangleContact(face,target)));
  assert.equal(result.contacts[0].count,brute.filter(Boolean).length);
});

test('strictly enclosed triangles illustrate the surface-only limitation', () => {
  const a=[0,0,0], b=[4,0,0], c=[0,4,0], d=[0,0,4];
  const shell = part('tetrahedron','Torso',[[a,b,c],[a,b,d],[b,c,d],[a,c,d]]);
  const inside = part('inside','Other',[move(coplanar,.1,.1,.1)]);
  assert.equal(audit([shell,inside]).contactPairs,0);
});

test('invalid coordinates, collapsed faces, missing groups and bad indices fail closed', () => {
  const torso = part('one','Torso',[base]);
  const other = part('two','Other',[cuts]);
  assert.throws(() => triangleContact(base,[[0,0,0],[1,1,1],[2,2,2]]), /Degenerate/);
  assert.throws(() => triangleContact(base,move(cuts,NaN,0,0)), /finite/);
  assert.throws(() => audit([other]), /Torso/);
  assert.throws(() => audit([torso,{...other,indices:[0,1,3]}]), /index/);
});
