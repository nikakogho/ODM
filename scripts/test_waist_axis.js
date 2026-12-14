const test=require('node:test'),assert=require('node:assert/strict');
const {axis,summary,report}=require('./waist_axis');
const waist=require('../project/fixed-waist')[28],motion=require('../project/carried-motion');
const saved=require('../project/waist-axis');

test('the direction changes but the length stays one',()=>{
  const torso=[.6,.8,0];
  for(const w of [0,.25,.5,.75,1]){
    const v=axis(torso,w);
    assert.ok(Math.abs(Math.hypot(...v)-1)<1e-12);
    assert.ok(Math.abs(v[0]*(1-.2*w)-v[1]*.6*w)<1e-12);
  }
});
test('pairs retain reversals even with equal endpoint counts',()=>{
  const rows=['11111','10001','00100','10000','00001'];
  const result=summary(rows.map(r=>Array.from(r,x=>x==='1'?'Trunk':'none')));
  assert.equal(result.allFive,1);
  assert.equal(result.bothEndpoints,2);
  assert.equal(result.clearedOnlyByInterior,1);
  assert.equal(result.crossedOnlyByInterior,1);
  assert.deepEqual(result.byWeight[4].vsPelvis,{added:1,removed:1});
  assert.deepEqual(result.byWeight[2].vsTorso,{added:1,removed:2});
});
test('both endpoints match earlier waist counts and surface attribution',()=>{
  assert.equal(saved.resolution,28);
  assert.deepEqual(saved.results.map(r=>r.rise),[.25,.5]);
  for(const [i,{pooled,rightStep}] of saved.results.entries()){
    assert.equal(pooled.n,208);
    assert.equal(rightStep.n,13);
    const a=pooled.byWeight[0],b=pooled.byWeight[4];
    assert.deepEqual(a.surfaces,i?waist.pelvis:waist.quarterPelvis);
    assert.deepEqual(b.surfaces,i?waist.torso:waist.quarterTorso);
    assert.equal(a.crossings,motion.pooled[i+1].counts.waist);
    assert.equal(b.crossings,motion.alongTorso[i+1].counts.waist);
    assert.equal(rightStep.byWeight[0].crossings,motion.complete[i+1].counts.waist);
    for(const group of [pooled,rightStep]){
      assert.deepEqual(group.byWeight.map(r=>r.weight),[0,.25,.5,.75,1]);
      assert.ok(group.allFive<=group.bothEndpoints && group.allFive<=group.bestSingle);
      for(const row of group.byWeight){
        assert.equal(row.crossings,group.n-(row.surfaces.none||0));
        for(const [j,d] of [[0,row.vsPelvis],[4,row.vsTorso]]){
          assert.equal(row.crossings,group.byWeight[j].crossings+d.added-d.removed);
        }
      }
    }
  }
});
test('all 2,080 virtual waist checks reproduce',()=>assert.deepEqual(report(),saved));
