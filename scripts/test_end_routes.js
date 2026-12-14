'use strict';
const assert=require('node:assert/strict');
const screen=require('./end_routes'),s=require('./pull_occupancy'),m=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles'),{hits}=require('./torso_routes');
const nodes=screen.nodes();
assert.equal(nodes.length,252);
assert.equal(new Set(nodes.map(row=>JSON.stringify(row))).size,252);
assert.deepEqual(nodes[24], [[-155,450,-500],[155,450,-500]]);
assert.deepEqual(nodes[30], [[-155,600,-500],[155,600,-500]]);
const t=s.template(profiles[0],32);
const g=m.shape(profiles[0],m.standing());
const arms=s.parts(t,g,{hands:null},null);
const pull=require('../project/high-paths.json').cases[450][120].right;
const ends=[t.rear,[[-pull[0],pull[1],pull[2]],pull]];
let crossings=0;
for(const a of ends)for(const b of nodes){
  const direct=arms.some(({p,local})=>a.some((v,j)=>{
    const u=local(v),w=local(b[j]);
    return p.closed.some(f=>hits(u,w,f));
  }));
  assert.equal(screen.check(arms,a,b),direct);
  assert.equal(screen.check(arms,a,b,1e-7),direct);
  if(direct)crossings++;
}
assert.ok(crossings>0&&crossings<504);
console.log('504 bilateral checks vs direct closed surfaces, including',crossings,'crossings');
