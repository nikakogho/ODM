'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {standing,shape} = require('../desk/rig-model');
const {simulate} = require('../desk/rig-panels');
const {profiles} = require('../project/rig-profiles.json');
const {poses} = require('../project/rig-poses.json');
const {measure,distribution,paired,difference,references,digests,settings,report,serialize} = require('./rig_adjust');
const saved = require('../project/rig-adjust.json');
const middle = profiles.find(p=>p.id === 'middle');
const short = profiles.find(p=>p.id === 'short');
const step = poses.find(p=>p.id === 'right-step');

test('normalized thigh-only rule leaves the upper and pelvic dimensions unchanged',()=>{
  const copy = {...middle};
  const refs = references(short,middle);
  const shapes = Object.fromEntries(Object.entries(refs).map(([key,p])=>[key,shape(p,standing())]));
  for (const key of ['W','D','A','B','H','P','Q','S','U','neck'])
    assert.equal(shapes.shared[key],shapes.thigh[key]);
  for (const key of ['r','d']) {
    assert.ok(Math.abs(shapes.individual[key]-shapes.thigh[key]) < 1e-9);
    assert.notEqual(shapes.shared[key],shapes.thigh[key]);
  }
  assert.deepEqual(middle,copy);
});

test('only reference lengths change, all body and pinned rows are identical',()=>{
  const personal = simulate(short,step);
  assert.deepEqual(personal,simulate(short,step,'whole',{reference:short}));
  const shared = simulate(short,step,'whole',{reference:middle});
  assert.deepEqual(shared.body,personal.body);
  assert.deepEqual(shared.zones,personal.zones);
  assert.notDeepEqual(shared.scores,personal.scores);
  personal.panels.forEach(({width,positions},i)=>{
    const changed = shared.panels[i].positions;
    for (const cut of [p=>p.slice(0,width*3),p=>p.slice(-width*3)])
      assert.deepEqual(cut(changed),cut(positions));
  });
});

test('standing self-reference, off-reference and maximum posed case reproduce',()=>{
  assert.ok(measure(short,standing(),short,48).error < settings.epsilon);
  assert.ok(measure(short,standing(),middle,48).error > settings.epsilon);
  const {profile,pose} = saved.moving.individual.worstCase;
  const p = profiles.find(x=>x.id===profile);
  const actual = measure(p,poses.find(x=>x.id===pose),p,48);
  assert.ok(Math.abs(actual.error-saved.moving.individual.error.worst)<settings.epsilon);
});

test('paired changes count gains and losses separately and enforce row order',()=>{
  const row = (a,b) => ({a:{error:a,units:2*a,body:a>1},b:{error:b,units:2*b,body:b>1}});
  const pairs = [row(1,2),row(3,1),row(2,2),row(2,2+1e-10)];
  const result = paired(pairs,'a','b');
  assert.deepEqual(result.units,{lower:1,higher:1,same:2});
  assert.deepEqual(result.changes.body,{removed:1,added:1});
  assert.deepEqual(distribution([4,2,3,1]),{median:2.5,p95:4,worst:4});
  assert.equal(distribution(Array.from({length:20},(_,i)=>i+1)).p95,19);
  assert.throws(()=>difference([{pose:'a'}],[{pose:'b'}]),/case order/);
});

test('receipts match inputs, all pairs and crossing transitions reconcile',()=>{
  assert.deepEqual(saved.hashes,digests());
  assert.deepEqual(saved.settings,settings);
  assert.equal(saved.neutral.n,profiles.length);
  assert.equal(saved.moving.n,profiles.length*poses.length);
  for(const phase of [saved.neutral,saved.moving]){
    for(const run of [phase,phase.repeat]){
      assert.deepEqual(run.thigh.upper,run.shared.upper);
      for(const metric of [run.sharedToIndividual,run.sharedToIndividual.units])
        assert.equal(metric.lower+metric.higher+metric.same,run.n);
      for(const k of ['body','self','other','degenerate']){
        const {added,removed} = run.sharedToIndividual.changes[k];
        assert.equal(run.shared[k]-removed+added,run.individual[k]);
      }
    }
  }
});

test('full run reproduces every saved aggregate at reporting precision',()=>{
  assert.deepEqual(JSON.parse(serialize(report())),saved);
});
