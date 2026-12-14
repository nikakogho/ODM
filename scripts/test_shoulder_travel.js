'use strict';
const assert=require('node:assert/strict');
const model=require('../desk/rig-model');
const reach=require('./reach_paths');
const study=require('./shoulder_travel');
const p=require('../project/rig-profiles').profiles.find(p=>p.id==='middle');
const t=reach.template(p,32),shapes=study.rings(t,32);
assert.equal(study.within([0,p.chestHeight,0],shapes),'Trunk');
assert.equal(study.within([p.chestWidth*.6,p.chestHeight,0],shapes),null);
assert.equal(study.within([0,p.torso+100,0],shapes),'Head');
const change={L:{fixed:[-1,0,0],pivot:[-.8,.6,0]},R:{fixed:[1,0,0],pivot:[.8,.6,0]}};
for(const q of [model.standing(),...require('../project/rig-poses').poses]){
  const g=model.shape(p,q),fixed=study.origins(t,g,null),moved=study.origins(t,g,change);
  for(const {side,arm,s} of g.sides){
    assert.ok(model.len(model.sub(fixed[side],model.mul(model.sub(arm.o,g.spine.o),t.scale)))<1e-7);
    const centre=model.mul(g.spine.y,p.shoulderHeight);
    const delta=model.sub(moved[side],centre);
    assert.ok(Math.abs(model.dot(delta,g.spine.x)-s*.8*p.shoulderWidth/2)<1e-7);
    assert.ok(Math.abs(model.dot(delta,g.spine.y)-.6*p.shoulderWidth/2)<1e-7);
  }
}
console.log('Shoulder arcs and body section tests passed');
