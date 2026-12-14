'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const study=require('./fixed_targets'),source=require('./path_menu');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const model=require('../desk/rig-model'),curve=require('../desk/belt-curve');

test('independent edge targets allow different proportions but still charge for movement',()=>{
  const ref=[1,1],rows=[[1,4],[2,4]];
  assert.equal(study.minimum(rows,ref,2).error,60);
  assert.equal(study.minimum(rows,ref,1).error,100/3);
  assert.equal(study.minimum(rows,[10,5],1).short,0);
  assert.equal(study.minimum(rows,[10,5],1).long,1);
  assert.ok(Math.abs(study.minimum(rows,[10,5],1).error-100/3)<1e-8);
});

test('all column segments are edges',()=>{
  assert.equal(study.edges.length,140);
  for(let i=0;i<40;i++)assert.ok(study.edges.some(([a,b])=>a===i&&b===i+5));
});

test('individual lower bounds also follow directly from unnormalized drawing lengths',()=>{
  for(const p of profiles){
    const answer=study.run(p,source.baseline(28)),weights=curve.reference(p,28);
    const raw=[model.standing(),...poses].map(q=>source.lengths(p,q,weights,28));
    for(const kind of ['edge','path'])for(const family of ['upper','lower']){
      const result=answer[kind][family];
      const scores=raw[0][kind][family].map((_,i)=>{
        const xs=raw.map(r=>r[kind][family][i]);
        const scale=(Math.min(...xs)+Math.max(...xs))/2;
        return Math.max(...xs.map(x=>100*Math.abs(x/scale-1)));
      });
      assert.ok(Math.abs(Math.max(...scores)-result.local)<1e-8);
      assert.ok(result.panel<=result.family+1e-8);
      assert.ok(result.local<=result.panel+1e-8);
      assert.ok(result.noTurns<=result.local+1e-8);
    }
  }
});
