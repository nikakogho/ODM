'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {summarize,compare}=require('./waist_joint');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const axis=require('../project/waist-axis'),tilt=require('../project/waist-tilt');
const data=require('../project/waist-joint');

test('all fixed direction and zero tilt controls match both earlier runs',()=>{
  assert.deepEqual(data.angles,[0,.5,1]);
  assert.deepEqual(data.weights,[0,.25,.5,.75,1]);
  for(const [i,k] of ['quarter','half'].entries()){
    const row=data.pooled[k];
    assert.equal(row.n,208);
    assert.equal(data.rightStep[k].n,13);
    for(const source of ['pooled','rightStep']){
      const group=data[source][k];
      assert.deepEqual(group.waist.counts.map(x=>x[0]),axis.results[i][source].byWeight.map(x=>x.crossings));
      assert.equal(group.cases.length,group.any.all);
      assert.equal(group.cases.filter(c=>!c.original).length,group.any.newPersistent);
      assert.ok(group.any.all<=group.any.bestSingle);
    }
    for(const [a,suffix] of [[0,'Pelvis'],[4,'Torso']]){
      const original=tilt.byCondition[k+suffix].variants;
      for(const [name,flag] of Object.entries({waist:'waist',gear:'equipment',any:'either',harness:'harness'}))
        assert.deepEqual(row[name].counts[a],['original','half','full'].map(v=>original[v][flag].total));
    }
  }
});
test('one persistent drawing may have different failures in different cells',()=>{
  const cases=Array.from({length:15},(_,i)=>({waist:i===0,harness:i===0,gear:i!==0,any:true,hits:i===0?['Waist']:[]}));
  const row=summarize([{start:{},half:cases}],'half');
  assert.equal(row.any.newPersistent,1);
  assert.equal(row.harness.all,0);
  assert.equal(row.gear.all,0);
  assert.deepEqual(row.cases[0].commonBodyHits,[]);
});
test('right step reproduces all 390 shifted cases',()=>{
  const pose=poses.find(q=>q.id==='right-step');
  const rows=profiles.map(p=>compare(p,pose));
  for(const k of ['quarter','half']){
    const order=d=>({...d,cases:d.cases.slice().sort((a,b)=>a.build.localeCompare(b.build))});
    assert.deepEqual(order(summarize(rows,k)),order(data.rightStep[k]));
  }
});
