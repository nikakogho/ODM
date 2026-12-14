'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),h=require('../desk/hand');
const {poses}=require('../project/rig-poses'),{profiles}=require('../project/rig-profiles');
const {compare}=require('../desk/hand-view'),{score}=require('./rig_bands');
const {evaluate}=require('./wrist_replay');
const data=require('../project/wrist-replay'),hands=require('../project/hand-replay');

test('all three illustrations agree with the left-bent replay on every build',()=>{
  const q=poses.find(q=>q.id==='left-bent');
  for(const p of profiles){
    for(const i of [0,1,2]){
      const {trunkHit,strapHit,parts}=compare(p,q,hands.directions[q.id],data.arms[q.id],i);
      assert.equal(trunkHit,i!==2);
      assert.equal(strapHit,i!==2);
      assert.ok(parts.every(mesh=>mesh.positions.every(Number.isFinite)&&mesh.normals.every(Number.isFinite)));
    }
  }
});
test('regenerating full poses independently agrees with the partial replacement',()=>{
  for(const [i,q] of poses.entries()){
    const p=profiles[i%13],arms=data.arms[q.id],dir=hands.directions[q.id];
    const alt=h.centered(q,arms),g=m.shape(p,alt);
    const scene=b.shoulders(b.simulate(p,alt),g,-1);
    const row=evaluate(p,{pose:q,arms,hands:dir});
    const left=m.shape(p,q).sides[0].fore;
    assert.deepEqual(g.sides[0].fore.o,left.o);
    assert.equal(row.midpoint.harness,score(scene).flags.any);
    assert.equal(row.combined.harness,score(h.apply(scene,g,dir)).flags.any);
  }
});
test('unchanged samples and paired transitions in both clips',()=>{
  for(const k of ['bent','sampled','clean','viewer']){
    const row=data[k];
    assert.equal(row.n,hands[k].n);
    for(const [metric,v] of Object.entries(row)){
      if(metric==='n')continue;
      for(const mode of ['midpoint','combined']){
        const x=v[mode];
        assert.equal(x.total,v.original+x.added-x.cleared);
        if(k==='sampled'){
          for(const count of ['total','added','cleared']){
            assert.equal(x[count],Object.values(data.byClip).reduce((n,clip)=>n+clip[metric][mode][count],0));
          }
        }
      }
    }
  }
});
