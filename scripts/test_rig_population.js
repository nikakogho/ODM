'use strict';
const assert=require('node:assert/strict');
const {test}=require('node:test');
const {spawnSync}=require('node:child_process');
const {score}=require('./rig_population');
const {standing}=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles.json');
const {poses}=require('../project/rig-poses.json');
const {options}=require('../project/rig-replay.json');
const middle=profiles.find(p=>p.id==='middle');

test('middle-profile scoring matches original replay worker including all region fields',()=>{
  const frames=[standing(),...poses];
  const out=spawnSync(process.execPath,[require.resolve('./rig_replay')],{
    input:JSON.stringify({frames,options,layouts:['wrap']}),encoding:'utf8'
  });
  assert.equal(out.status,0,out.stderr);
  assert.deepEqual(frames.map(q=>score(middle,q,options)),JSON.parse(out.stdout).wrap.actual);
});

test('each profile has its own standing reference and distinct motion scores',()=>{
  const step=poses.find(q=>q.id==='right-step');
  const peaks=new Set();
  for(const p of profiles){
    const neutral=score(p,standing(),options), moving=score(p,step,options);
    assert.ok(neutral.elongation<1e-7 && neutral.shortening<1e-7);
    assert.equal(Object.keys(moving.regions).length,6);
    for(const key of ['body','self','other'])
      assert.equal(moving[key],Object.values(moving.regions).filter(s=>s[key]).length);
    for(const key of ['elongation','shortening','drift'])
      assert.equal(moving[key],moving.regions[moving[key+'Panel']][key]);
    peaks.add(moving.elongation);
  }
  assert.equal(peaks.size,13);
});
