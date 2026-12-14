'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),curve=require('../desk/belt-curve'),rim=require('../desk/chest-rim');
const rules=require('../desk/panel-opposition'),solver=require('../desk/panel-relax');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {scenes,run}=require('./chest_rim'),{surface}=require('./rim_density');
const same=x=>Array(5).fill(x);
const q=poses.find(p=>p.id==='right-step');

test('all ten changes limit each transfer independently',()=>{
  assert.deepEqual(rules.choices(same(8),same(4)),{partial:1,opposite:0,capped:0,unanimous:0});
  assert.deepEqual(rules.choices(same(11),same(-1)),{partial:3,opposite:3,capped:1,unanimous:1});
  assert.equal(rules.choices(same(-10),[3,3,.2,3,3]).unanimous,-.2);
  assert.equal(Math.abs(rules.choices(same(-10),[3,3,-.2,3,3]).unanimous),0);
  assert.throws(()=>rules.choices(same(NaN),same(1)));
  assert.throws(()=>rules.choices([1],same(-1)));
});

test('projection preserves both panel ends, hips and input geometry',()=>{
  const p=profiles[0],w=curve.reference(p);
  const a=scenes(p,m.standing(),28,w).original,z=scenes(p,q,28,w).original;
  const original=structuredClone(z.panels),ref=solver.targets(a,z,'unanimous');
  const result=solver.solve(z,m.shape(p,q),ref,12);
  for(const [i,v] of result.panels.entries()){
    assert.deepEqual(v.positions.slice(0,15),original[i].positions.slice(0,15));
    assert.deepEqual(v.positions.slice(-15),original[i].positions.slice(-15));
    if(v.family==='lower')assert.equal(v,z.panels[i]);
  }
  assert.deepEqual(z.panels,original);
  assert.throws(()=>solver.solve(z,m.shape(p,q),ref,-1));
});

test('matching boundaries preserve hips and unchanged angular samples',()=>{
  for(const p of [profiles[1],profiles.at(-1)])for(const n of [28,56,112]){
    const {original,remesh,shift,direct}=scenes(p,q,n,curve.reference(p,n));
    assert.equal(original.panels,remesh.panels);
    const grid=rim.columns(original.panels,n);
    assert.equal(grid.filter(v=>v.name).length,20);
    for(const [i,v] of grid.entries())if(!v.name){
      const j=Math.round(v.angle*n/(2*Math.PI));
      for(let r=0;r<4;r++)for(let k=0;k<3;k++)
        assert.ok(Math.abs(rim.chest(original).positions[(r*n+j)*3+k]-
          rim.chest(remesh).positions[(r*grid.length+i)*3+k])<1e-7);
    }
    for(const version of [shift,direct]){
      assert.equal(rim.check(version),0);
      assert.equal(version.body,original.body);
      for(const [i,panel] of version.panels.entries())if(panel.family==='lower')
        assert.equal(panel,original.panels[i]);
    }
    const panel=direct.panels[0],g=m.shape(p,q);
    const a=surface(panel,g,8,false),b=surface(panel,g,8,true);
    assert.deepEqual(a.positions,panel.positions);
    assert.deepEqual(a.indices,panel.indices);
    assert.deepEqual(a.positions,b.positions);
    assert.notDeepEqual(a.indices,b.indices);
    assert.equal(surface(panel,g,32,false).indices.length,32*4*6);
  }
});

test('each standing reference scores zero and changes to sampling leave panel lengths alone',()=>{
  const [stand,step]=run(profiles[1],[m.standing(),q],28);
  for(const row of Object.values(stand))for(const key of ['path','edge','pathAll','edgeAll'])
    assert.equal(row[key],0);
  assert.equal(step.original.edge,step.remesh.edge);
  assert.equal(step.original.path,step.remesh.path);
});
