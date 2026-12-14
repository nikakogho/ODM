'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),r=require('../desk/rig-panels');
const {blend}=require('../desk/rig-view');
const {profiles}=require('../project/rig-profiles');
const {poses,byRecording}=require('../project/rig-poses');
const {compare,variants,run}=require('./rig_compare');
const saved=require('../project/rig-comparison');
const p=profiles[0],step=poses.find(q=>q.id==='right-step');
test('mass label cannot set the shape, paired measurements can',()=>{
  const body=x=>r.simulate(x,step,'separate').body;
  assert.deepEqual(body(p),body({...p,massKg:120}));
  assert.notDeepEqual(body(profiles.at(-1)).find(a=>a.name==='Pelvis').positions,
    body(profiles.at(-2)).find(a=>a.name==='Pelvis').positions);
  for(const ratio of [1,1.2,1.3]){
    const [a,b]=m.radii(100,ratio);
    let total=0;
    for(let i=0;i<10000;i++){
      const t=2*Math.PI*i/10000;
      total+=Math.hypot(a*Math.sin(t),b*Math.cos(t))*2*Math.PI/10000;
    }
    assert.ok(Math.abs(total-100)<1e-7);
  }
});
test('open control is unscored, standing coverage identical before the design revisions',()=>{
  const blank=r.simulate(p,step,'separate');
  assert.deepEqual([blank.panels,blank.scores],[[],[]]);
  const [a,b,c]=variants.slice(0,3).map(l=>r.simulate(p,m.standing(),l).panels);
  // A zero correction may turn -0 into +0.
  const coords=values=>values.map(v=>v+0);
  assert.deepEqual(a.map(x=>coords(x.positions)),b.map(x=>coords(x.positions)));
  for(let i=0;i<a.length;i++)for(let j=0;j<9;j++){
    const row=[...c[2*i].positions.slice(9*j,9*j+9),...c[2*i+1].positions.slice(9*j+3,9*j+9)];
    assert.deepEqual(coords(row),coords(a[i].positions.slice(15*j,15*j+15)));
  }
  assert.throws(()=>r.simulate(p,step,'invalid'));
});
test('end rows stay pinned except for explicit moving ends',()=>{
  for(const l of variants){
    const points=r.seeds(m.shape(p,step),['arc','wrap'].includes(l));
    const v=r.simulate(p,step,l);
    for(const panel of v.panels){
      const grid=points.find(a=>a.name===panel.region).points;
      const start=panel.name.endsWith(' 1')?2:0;
      const row=j=>grid[j].slice(start,start+panel.width).flat();
      assert.deepEqual(panel.positions.slice(-3*panel.width),row(8));
      if(l!=='floating')assert.deepEqual(panel.positions.slice(0,3*panel.width),row(0));
    }
    assert.equal(v.scores.some(s=>s.drift>1e-7),l==='floating');
  }
});
test('all viewer blends are finite and preserve endpoints',()=>{
  for(const q of poses){
    assert.deepEqual(blend(q,0),m.standing());
    assert.deepEqual(blend(q,1),q);
    for(let j=0;j<=100;j++){
      const g=m.shape(p,blend(q,j/100));
      for(const f of [g.spine,...g.sides.flatMap(s=>[s.arm,s.fore,s.thigh,s.shin])]){
        assert.ok(Math.abs(m.dot(m.cross(f.x,f.y),f.z)-1)<1e-6);
      }
    }
    for(const panel of r.view(r.simulate(p,blend(q,.5),'wrap'))){
      assert.ok(panel.positions.every(Number.isFinite)&&panel.normals.every(Number.isFinite));
    }
  }
});
test('shared groups, outcomes and sensitivities preserve counterexamples',()=>{
  assert.equal(saved.common.length,8);
  for(const [name,groups] of Object.entries(byRecording)){
    assert.equal(saved.clips[name].n,profiles.length*groups.filter(g=>saved.common.includes(g.id)).length);
  }
  for(const l of variants){
    const v=saved.pooled[l];
    for(const [k,key] of ['body','self','other','degenerate'].entries())
      assert.equal(v[key],v.hits.filter(row=>row[k+2]).length);
    assert.equal(saved.standing[l].elongation.max,0);
    assert.equal(saved.standing[l].shortening.max,0);
  }
  assert.equal(saved.pooled.split.other,208);
  assert.equal(saved.pooled.wrap.body,0);
  assert.equal(saved.clips['01_02'].wrap.body,4);
  assert.ok(saved.sensitivity.round.thighs>saved.sensitivity.default.thighs);
  assert.deepEqual(compare(profiles,[m.standing()],{},true),saved.standing);
});
test('full report reproduces numerically',{skip:!process.env.ODM_REBUILD_RIG},()=>{
  assert.deepEqual(run(),saved);
});
