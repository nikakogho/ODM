'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const b=require('../desk/rig-bands'),m=require('../desk/rig-model'),{audit}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const q=poses.find(p=>p.id==='left-bent');
test('left shoulder flags coincide with the drawn thumb crossing the trunk',()=>{
  for(const resolution of [28,56]){
    let hands=0;
    for(const p of profiles){
      const scene=b.shoulders(b.simulate(p,q,{resolution}),m.shape(p,q),-1);
      const strip=scene.zones.find(p=>p.name==='L yoke');
      const trunk=scene.body.find(p=>p.name==='Trunk');
      const hits=(target,parts)=>parts.filter(mesh=>audit([target],[mesh]).body.length).map(s=>s.name);
      assert.deepEqual(hits(strip,scene.body),['L hand','L thumb']);
      const distal=scene.body.filter(p=>/^L (thumb|hand)$/.test(p.name));
      const overlap=hits(trunk,distal);
      assert.ok(overlap.includes('L thumb'),p.id);
      hands+=Number(overlap.includes('L hand'));
    }
    assert.equal(hands,9);
  }
});
