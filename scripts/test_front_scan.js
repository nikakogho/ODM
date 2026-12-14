'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const scan=require('./front_scan'),proof=require('../project/front-proof');
const {profiles}=require('../project/rig-profiles'),front=require('./belt_front');
const poses=[require('../desk/rig-model').standing(),...require('../project/rig-poses').poses];
test('all saved triangles match the named body, resolution and pose',()=>{
  const meshes=new Map();
  for(const t of proof.triangles){
    const p=profiles.find(v=>v.id===t.profile);
    const q=t.index<17?poses[t.index]:proof.poses[t.index].pose;
    const key=[p.id,t.n,t.index].join('/');
    if(!meshes.has(key))meshes.set(key,scan.mesh(p,t.n,q,front.reference(p,t.n)));
    const {indices,pts}=meshes.get(key).find(v=>v.name===t.name);
    const points=Array.from(indices.slice(3*t.t,3*t.t+3)).flatMap(i=>pts[i]);
    assert.equal(points.length,9);
    assert.ok(points.every((x,i)=>Math.abs(x-t.vertices[i])<1e-7));
  }
});
test('the saved crossings reproduce all interval exclusions',()=>{
  const rows=proof.groups.map(v=>({...v,orientations:v.orientations.map(o=>({
    mm:o.mm,cells:o.runs.flatMap(([x,y,a,b])=>Array.from({length:b-a+1},(_,i)=>[x,y,i+a]))
  }))}));
  const groups=scan.make(rows);
  for(const t of proof.triangles){
    const v=t.vertices;
    assert.equal(scan.mark(groups,v.slice(0,3),v.slice(3,6),v.slice(6)),t.count);
  }
  assert.deepEqual(groups.map(g=>g.all.length),rows.map(r=>r.total));
  assert.deepEqual(groups.map(g=>g.all.filter(v=>!v.dead).length),proof.counts);
});
test('a crossing must reach the common volume, either member counts',()=>{
  const groups=scan.make([{pair:true,orientations:[{mm:[9,10,11],cells:[[2,0,0]]}]}]);
  for(const x of [2,2.5,3,-2.6,11,-11])
    assert.equal(scan.mark(groups,[x,3,3],[x,3,4],[x,4,4]),0);
  assert.equal(scan.mark(groups,[-4,3,3],[-4,3,4],[-4,4,4]),1);
  assert.equal(scan.mark(groups,[4,3,3],[4,3,4],[4,4,4]),0);
});
