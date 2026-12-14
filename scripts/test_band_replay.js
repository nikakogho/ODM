'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const {createHash}=require('node:crypto'),path=require('node:path');
const {verify}=require('./band_replay'),data=require('../project/band-replay');
const combined=require('../project/combined'),examples=require('../project/band-settings');

test('verify source hashes, omitted frames and original motion controls',()=>{
  for(const [file,hash] of Object.entries(data.sources)){
    assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),hash);
  }
  verify(data.sampled,combined.sampled);
  assert.throws(()=>verify({...data.sampled,gear:1},combined.sampled));
  for(const [clip,counts] of Object.entries(data.schedule)){
    assert.equal(counts.planned-counts.omitted,counts.kept);
    assert.equal(data.byClip[clip].n,counts.kept*13);
    verify(data.byClip[clip],combined.byClip[clip]);
  }
  for(const [build,r] of Object.entries(data.byBuild)){
    verify(r,combined.byBuild[build]);
    assert.equal(r.n,662);
    assert.equal(r.upper.panel,'R front');
    assert.equal(r.tracked.panel,'L front');
    assert.ok(r.upper.percent>r.tracked.percent&&r.tracked.percent>examples.byBuild[build].floor.percent);
    for(const column of [r.upper,r.lower,r.tracked]){
      assert.ok(Math.abs(100*(column.ratio-1)/(column.ratio+1)-column.percent)<1e-6);
    }
    if(build!=='smaller-shorter')assert.equal(r.threeToSplit.same,662);
  }
});

test('aggregate all cases by both clip and build without double counting',()=>{
  const all=data.sampled;
  for(const groups of [Object.values(data.byClip),Object.values(data.byBuild)]){
    const sum=f=>groups.reduce((n,item)=>n+f(item),0);
    for(const key of ['n','gear','harness'])assert.equal(all[key],sum(r=>r[key]));
    for(const type of ['nineToSplit','threeToSplit']){
      for(const outcome of ['better','worse','same'])assert.equal(all[type][outcome],sum(r=>r[type][outcome]));
      assert.equal(Object.values(all[type]).reduce((a,b)=>a+b),8606);
    }
    for(const k of ['linked3','linked9','split3','individual']){
      assert.equal(all[k].aboveViewer,sum(r=>r[k].aboveViewer));
      assert.equal(all[k].worst,Math.max(...groups.map(r=>r[k].worst)));
      assert.ok(all[k].worst>examples.moving.results[k].percent.worst);
      assert.equal(all[k].worstCase.panel,'L back');
      assert.equal(all[k].worstCase.group,'right-step');
    }
  }
});
