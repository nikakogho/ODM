'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {compare,layouts,surveyPair}=require('./combined');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {arms}=require('../project/wrist-replay'),report=require('../project/combined');
const bands=require('../desk/rig-bands');

test('replay every viewer pose with the shared lower bands setting',()=>{
  assert.deepEqual(bands.combined,{drop:.25,matchGap:true,taper:'dip'});
  assert.equal(layouts.combined,bands.combined);
  const frames=poses.map(pose=>({pose,arms:arms[pose.id]}));
  const cases=profiles.flatMap(p=>compare(p,frames));
  assert.equal(cases.length,208);
  for(const mode of ['original','midpoint'])for(const variant in layouts){
    for(const key of ['harness','gear']){
      const count=cases.filter(c=>c[mode][variant][key]).length;
      assert.equal(count,report.viewer[mode][variant][key].total);
    }
  }
  const step=surveyPair(profiles.find(p=>p.id==='heavy')).rightStep;
  assert.ok(step.original.harness&&!step.combined.harness);
});

test('paired results reconcile across clips, builds and mass groups',()=>{
  const {sampled,survey}=report;
  assert.equal(sampled.n,8606);
  for(const mode of ['original','midpoint']){
    const r=sampled[mode];
    for(const v in layouts)for(const key of ['harness','gear']){
      const c=r[v][key];
      assert.equal(r.original[key].total-c.cleared+c.added,c.total);
      for(const groups of [report.byClip,report.byBuild]){
        if(groups===report.byBuild&&!['original','combined'].includes(v))continue;
        for(const field in c)assert.equal(c[field],Object.values(groups).reduce((n,g)=>n+g[mode][v][key][field],0));
      }
    }
    assert.equal(r.combined.gear.total,0);
  }
  assert.equal(sampled.midpoint.vsSingle.chest.added,1);
  assert.equal(report.rechecks.length,sampled.wristChange.harness.added);
  assert.equal(report.rechecks.length,5);
  for(const r of report.rechecks)for(const c of Object.values(r.checks))assert.ok(c.midpoint_combined.harness);
  assert.equal(report.rechecks.filter(r=>r.checks[84].original_combined.harness).length,1);
  assert.equal(survey.byMass.reduce((n,r)=>n+r.n,0),5428);
  for(const k of ['total','added','cleared']){
    assert.equal(survey.byMass.reduce((n,r)=>n+r.harness[k],0),survey.either.harness[k]);
  }
  assert.deepEqual(survey.either.harness,{total:943,added:0,cleared:2395});
});
