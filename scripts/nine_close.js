'use strict';
// Find the limiting frame and repeat the winning distance without a tree.
const fs=require('node:fs'),assert=require('node:assert/strict');
const g=require('./guided_fit'),m=require('../desk/rig-model');
const {gap,near}=require('./arm_gaps');
const {profiles}=require('../project/rig-profiles');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const axis=(v,M)=>M.map(d=>m.dot(v,d));
const names=['under','rear','rise','low','high','line'];

function closest(n){
  const model=g.shape(profiles.find(p=>p.id===input.shape),n);
  let limit=31,best;
  for(const {id} of g.postures)for(const f of input.frames){
    const links=[];
    for(let j=0;j<2;j++){
      const group=input.segments.slice(5*j,5*j+5);
      links.push(...group,[group[2][1],f.anchors[j]]);
    }
    const local=links.map(pair=>pair.map(q=>axis(q,f.upper)));
    for(const {p,o,axes} of model.groups[id])for(const [i,pair] of local.entries()){
      const [a,b]=pair.map(q=>axis(m.sub(q,o),axes));
      const d=near(p.solid,a,b,limit);
      if(d<limit){
        limit=d;
        best={mesh:n,pose:id,i:f.t,part:p.name,link:names[i%6],side:i<6?'left':'right',
              gapMm:d,triangles:p.closed.length,bruteMm:p.closed.reduce((v,t)=>Math.min(v,gap(a,b,t)),Infinity)};
      }
    }
  }
  assert.ok(best&&Math.abs(best.gapMm-best.bruteMm)<1e-8);
  return best;
}
console.log(JSON.stringify([32,64,128].map(closest)));
