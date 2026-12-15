'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const motion=require('./nine_motion'),{poses}=require('../project/rig-poses');
const {profiles}=require('../project/rig-profiles'),saved=require('../project/nine-boxes');
const model=require('../desk/rig-model');

test('the recording path reproduces all adjusted representative-pose results',()=>{
  const frames=[model.standing(),...poses];
  for(const n of [28,56]){
    const hits=[];
    for(const p of profiles){
      const rows=motion.run(p,n,frames,false);
      rows.forEach((pair,i)=>pair.forEach(({body,harness},j)=>{
        if(body.length||harness.length)hits.push([p.id,frames[i].id,j,body,harness]);
      }));
    }
    assert.deepEqual(hits,[0,1].map(j=>['heavy','left-turn',j,[],[[1,'Waist']]]));
    for(const [j,k] of ['flat','stack'].entries()){
      assert.equal(hits.filter(v=>v[2]===j).length,saved.layouts[k].adjusted[n].any);
    }
  }
});

test('history path preserves order of repeated frames and both motions',()=>{
  const p=profiles.find(r=>r.id==='heavy'),q=poses.find(v=>v.id==='left-turn');
  const rows=motion.controls(p,28,[q,q]);
  assert.equal(rows.length,2);
  assert.deepEqual(rows[0],rows[1]);
  assert.deepEqual(Object.keys(rows[0]),['pivot','trunk']);
});
