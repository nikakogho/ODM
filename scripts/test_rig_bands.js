const {test}=require('node:test'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const {assess}=require('./rig_bands');
const data=require('../project/rig-bands');
test('changing the arch preserves body, panel and end coordinates',()=>{
  for(const q of [m.standing(),poses[2],poses[10]]){
    const g=m.shape(profiles[0],q),scene=b.simulate(profiles[0],q);
    for(const sign of [-1,1]){
      const moved=b.shoulders(scene,g,sign);
      assert.equal(moved.body,scene.body);
      assert.equal(moved.panels,scene.panels);
      for(let i=0;i<scene.zones.length;i++){
        const a=scene.zones[i].positions,c=moved.zones[i].positions;
        if(!/^[LR] (inset|yoke)$/.test(scene.zones[i].name))assert.equal(a,c);
        else{
          assert.deepEqual(a.slice(0,9),c.slice(0,9));
          assert.deepEqual(a.slice(-9),c.slice(-9));
          const gap=j=>m.len(m.sub(a.slice(j,j+3),c.slice(j,j+3)));
          assert.ok(Math.abs(gap(45)-.1*g.S)<1e-7);
        }
      }
    }
  }
});
test('all band designs reproduce standing and typical pose totals',()=>{
  const all=profiles.map(p=>assess(p,[m.standing(),...poses]));
  for(const [rows,report] of [[all.map(v=>v[0]),data.standing],[all.flatMap(v=>v.slice(1)),data.pooled]]){
    for(const name of ['old','next','inward','outward']){
      const scores=rows.map(v=>v[name]);
      for(const [k,n] of Object.entries(report[name].counts))assert.equal(scores.filter(s=>s.flags[k]).length,n);
      for(const [k,n] of Object.entries(report[name].peaks))assert.equal(+Math.max(...scores.map(s=>s[k])).toFixed(5),n);
      const hits={};
      for(const v of scores.flatMap(s=>s.hits))hits[v]=(hits[v]||0)+1;
      assert.deepEqual(hits,report[name].parts);
    }
  }
});
test('sampled counts reconcile across builds and recordings',()=>{
  for(const source of [data.byProfile,data.byRecording]){
    for(const name of ['old','next','inward','outward']){
      for(const [key,count] of Object.entries(data.sampled[name].counts)){
        assert.equal(Object.values(source).reduce((n,s)=>n+s[name].counts[key],0),count);
      }
    }
  }
  for(const block of [data.standing,data.pooled,data.sampled,...Object.values(data.byProfile)]){
    assert.equal(block.old.counts.any+block.any.added-block.any.removed,block.next.counts.any);
    for(const key of ['inward','outward']){
      const {added,removed}=block[key].vsShaped;
      assert.equal(block.next.counts.any+added-removed,block[key].counts.any);
    }
  }
});
