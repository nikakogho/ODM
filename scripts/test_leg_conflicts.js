'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const {inspect,describe}=require('../desk/leg-audit'),{audit}=require('./rig_audit');
const {examples,survey,summarize,controls,replay}=require('./leg_conflicts');
const saved=require('../project/leg-conflicts'),{profiles}=require('../project/rig-profiles');

test('keep the same five conflicts with either arm model and all three sampling densities',()=>{
  const base=examples(28);
  assert.equal(base.length,26);
  for(const n of [28,56,84])assert.deepEqual(saved.examples[n],base);
  for(const r of base){
    assert.deepEqual(r.original,r.midpoint);
    assert.equal(r.original.thighs,false);
    assert.deepEqual(r.original.left,[]);
  }
  const bad=base.filter(r=>r.original.anyHarness);
  assert.equal(bad.length,5);
  assert.deepEqual(bad.filter(r=>r.original.bands).map(r=>r.build),['larger-thigh','heavy']);
  assert.deepEqual(bad.filter(r=>r.original.right.includes('Pelvis')).map(r=>r.build),
    ['larger-shorter','larger-longer','heavy']);
  assert.match(describe(bad[0].original),/Right thigh band crosses the pelvis/);
  assert.match(describe(bad.find(r=>r.original.bands).original),/two thigh bands cross each other/);
});

test('survey shortcut agrees with exhaustive pairs on complete scenes',()=>{
  const results=survey(profiles);
  for(const [name,q] of Object.entries(controls)){
    const rows=profiles.map(p=>{
      const scene=b.shoulders(b.simulate(p,q),m.shape(p,q),-1);
      const mesh=id=>[...scene.body,...scene.zones].find(v=>v.name===id);
      const crossed=(x,y)=>audit([mesh(x)],[mesh(y)]).body.length>0;
      const hits=id=>scene.body.map(v=>v.name).filter(s=>crossed(id,s));
      const row={thighs:crossed('L thigh','R thigh'),bands:crossed('L thigh band','R thigh band'),
        left:hits('L thigh band'),right:hits('R thigh band')};
      assert.deepEqual(inspect(scene),row);
      assert.deepEqual(inspect(m.figure(m.shape(p,q))),row);
      return row;
    });
    assert.deepEqual(summarize(rows),results[name]);
  }
});

test('survey totals count drawings once even with multiple surfaces',()=>{
  for(const s of Object.values(saved.survey)){
    assert.equal(s.n,5428);
    assert.equal(s.anyBandIssue,s.clearThighsWithBandIssue+s.thighs-s.thighsWithoutBandIssue);
    assert.ok(s.both<=Math.min(s.thighs,s.bands));
  }
  const step=saved.survey.rightStep;
  assert.equal(step.right.total,998);
  assert.deepEqual(step.right.bySurface,{'L thigh':6,Pelvis:996});
  assert.equal(step.pelvisWithoutThighCrossing,883);
});

test('group replay preserves the earlier sampled audit and the two viewer examples',()=>{
  const {all,byGroup}=require('../project/leg-replay')['1.2'];
  const {sampled}=require('../project/rig-bands');
  assert.equal(all.n,sampled.n);
  assert.equal(all.bands,sampled.inward.counts.opposite);
  assert.equal(all.left.total,sampled.inward.parts['L thigh band']);
  assert.equal(all.right.total,sampled.inward.parts['R thigh band']);
  assert.equal(all.thighs,0);
  for(const k of ['n','bands','pelvis','anyBandIssue'])
    assert.equal(all[k],Object.values(byGroup).reduce((sum,r)=>sum+r[k],0));
  const testGroups=replay([['step',controls.rightStep],['lean',controls.forwardLean]],1.2);
  assert.equal(testGroups.byGroup.step.pelvis,3);
  assert.equal(testGroups.byGroup.lean.bands,2);
  assert.equal(testGroups.all.anyBandIssue,5);
});
