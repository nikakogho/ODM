'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {crossingFaces,audit}=require('./rig_audit');
const {check,regions}=require('./chest_edges');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const p=require('../project/rig-profiles').profiles[0];
const {standing}=require('./arm_sections');

test('an intersection along a shared edge retains both adjacent faces',()=>{
  const mesh={name:'square',positions:[0,0,0,2,0,0,0,2,0,2,2,0],indices:[0,1,2,2,1,3]};
  const cut={name:'cut',positions:[0,2,-1,2,0,-1,1,1,1],indices:[0,1,2]};
  assert.deepEqual(crossingFaces(mesh,[cut]),[0,1]);
  assert.deepEqual(crossingFaces({...mesh,indices:[0,1,2]},[cut]),[]);
  assert.deepEqual(crossingFaces(mesh,[]),[]);
});

test('separate the two rims from the centre without cutting the mesh',()=>{
  const target=m.surface('belt','Region','',[0,1,10,11].map(y=>
    [[1,y,1],[1,y,-1],[-1,y,-1],[-1,y,1]]),true);
  for(const [y,key] of [[.5,'lower'],[4,'interior'],[10.5,'upper']]){
    const cut={name:'cut',positions:[0,y,-1,2,y,-1,1,y,1],indices:[0,1,2]};
    const row=regions(target,[cut]);
    assert.ok(row.hit&&row[key]);
    assert.equal(+row.lower+row.interior+row.upper,1);
  }
});

test('crossing locations preserve the complete chest check at multiple resolutions',()=>{
  for(const n of [28,56,84])for(const angle of [-5,0,5]){
    const q=standing(angle),row=check(p,q,n);
    for(const taper of [false,true]){
      const scene=b.simulate(p,q,{taper,resolution:n});
      const full=audit(scene.zones.filter(z=>z.name==='Chest'),scene.body);
      assert.equal(row[taper?'tapered':'original'].hit,full.body.length>0);
    }
  }
});
