'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const model=require('./torso_markers'),data=require('../project/torso-markers'),archive=require('../project/panel-spacing');
const view=require('../desk/torso-view'),holdout=require('../project/torso-holdout');

test('each recording control shows independent marker errors and paired flags',()=>{
  const input={'torso-markers':data,'torso-holdout':holdout};
  const controls=['both','01_02','01_04'].map(torso=>({dataset:{torso},setAttribute(k,v){this[k]=v}}));
  const output={};
  view.mount({querySelectorAll:()=>controls,querySelector:()=>output},input);
  for(const button of controls){
    button.onclick();
    for(const b of controls)assert.equal(b['aria-pressed'],b===button);
    const key=button.dataset.torso;
    const values=key==='both'?holdout.pooled:holdout.clips[key].targets;
    const results=key==='both'?data.sampled:data.byClip[key];
    const html=output.innerHTML;
    assert.equal((html.match(/<rect/g)||[]).length,6);
    for(const row of Object.values(values))for(const m of ['shoulders','chest']){
      assert.ok(html.includes(row[m].median.toFixed(1)+' mm'));
      assert.ok(row[m].median<=80);
    }
    assert.ok(html.includes(results.chest.harness.added+' gained'));
    assert.ok(html.includes(results.chest.harness.cleared+' cleared'));
  }
});

test('compute endpoint ranges for matched columns only',()=>{
  const a=Array(10).fill(1),b=Array(10).fill(1.1);
  a[3]=.4;b[3]=.5;
  const result=model.endpoints([{front:a},{front:b}],'front');
  assert.deepEqual(result.widest,{side:'L',column:3,low:.4,high:.5,ratio:1.25});
  assert.equal(result.max,1.1);
  assert.equal(result.min,.4);
});
test('the original markers reproduce spacing controls and paired overlaps reconcile',()=>{
  model.verify(data.sampled,archive.sampled);
  for(const group of ['byBuild','byClip','byPose']){
    const parts=Object.values(data[group]);
    assert.equal(parts.reduce((n,r)=>n+r.n,0),8606);
    if(group!=='byPose')for(const [id,row] of Object.entries(data[group]))model.verify(row,archive[group][id]);
    for(const method of model.methods){
      const target=data.sampled[method];
      for(const flag of ['gear','harness']){
        for(const k of ['total','added','cleared'])assert.equal(parts.reduce((n,r)=>n+r[method][flag][k],0),target[flag][k]);
        for(const r of parts){
          const count=r[method][flag];
          assert.equal(count.total,r.shoulders[flag].total+count.added-count.cleared);
        }
      }
      for(const key of ['peak','respaced'])assert.equal(target[key].worst,Math.max(...parts.map(r=>r[method][key].worst)));
      for(const face of ['front','back']){
        const high=Math.max(...parts.map(r=>r[method][face].widest.ratio));
        assert.ok(target[face].widest.ratio>=high);
        if(group==='byBuild')assert.equal(high,target[face].widest.ratio);
      }
    }
  }
});
test('unchanged directions agree for all marker variants',()=>{
  const p=require('../project/rig-profiles').profiles[0],poses=require('../project/rig-poses').poses;
  const cases=poses.map(q=>['viewer',q.id,Object.fromEntries(model.methods.map(k=>[k,q]))]);
  for(const r of model.replay(p,cases)){
    assert.deepEqual(r.chest,r.shoulders);
    assert.deepEqual(r.adjusted,r.shoulders);
  }
});
