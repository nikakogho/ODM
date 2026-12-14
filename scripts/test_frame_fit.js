'use strict';
// At the saved closest instant, skip the bounding trees and check every arm triangle.
const assert=require('node:assert/strict'),g=require('./guided_fit'),{gap}=require('./arm_gaps');
const {sub,dot}=require('../desk/rig-model'),{profiles}=require('../project/rig-profiles');
const {closest:c,results}=require('../project/frame-fit');
const saved=results['64'][c.kg][c.mode].joint[c.pose].arm;
const model=g.shape(profiles.find(p=>p.id===saved.profile),64);
const lines=g.lines(model,c,c.frame,c.bend,c.offset);
let best=Infinity,part,link;
for(const {p,o,axes} of model.groups[c.pose]){
  function local(q){
    const d=sub(c.frame.upper.map(v=>dot(v,sub(q,c.offset))),o);
    return axes.map(v=>dot(v,d));
  }
  lines.forEach((pair,i)=>{
    if(i%6===5)return;
    const [a,b]=pair.map(local);
    for(const face of p.closed){
      const mm=gap(a,b,face);
      if(mm<best){best=mm;part=p.name;link=i%6;}
    }
  });
}
assert.equal(c.frame.t,saved.t);
assert.equal(link,0);
assert.equal(saved.link,'top');
assert.equal(part,saved.part);
assert.ok(Math.abs(best-saved.mm)<.000005);
console.log('Closest arm at',saved.t,'s:',part,best,'mm');
