'use strict';
const assert=require('node:assert/strict');
const s=require('./pull_occupancy'),{profiles}=require('../project/rig-profiles');
const {add,mul,mix}=require('../desk/rig-model');
let seed=315,total=0,inside=0;
const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
for(const n of [32,64])for(const profile of profiles.filter(x=>['middle','heavy','short'].includes(x.id))){
  const t=s.template(profile,n);
  assert.equal(t.parts.length,8);
  for(const p of t.parts){
    for(let j=0;j<32;j++){
      const q=p.lo.map((x,k)=>x+(p.hi[k]-x)*(1.2*rng()-.1));
      const d=s.signed(p,q),angle=Math.abs(s.winding(p,q));
      if(angle>.5)inside++;
      assert.equal(d<0,angle>.5);
      assert.ok(Math.abs(angle-Math.round(angle))<1e-7);
      total++;
    }
    const centre=mul(p.points.slice(0,n).reduce(add,[0,0,0]),1/n);
    assert.ok(Math.abs(s.signed(p,centre))<1e-7);
    assert.ok(s.signed(p,add(centre,[0,-.1,0]))>0);
    assert.ok(s.signed(p,add(centre,[0,.1,0]))<0);
    const vertex=p.points[n];
    assert.ok(Math.abs(s.signed(p,vertex))<1e-7);
    const diag=mix(vertex,p.points[1],.4);
    assert.ok(Math.abs(s.signed(p,diag))<1e-7);
  }
}
assert.ok(inside>200&&inside<total-200);
console.log(total,'winding comparisons passed including',inside,'interior points');
