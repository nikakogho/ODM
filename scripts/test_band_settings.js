'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const study=require('./band_settings'),view=require('../desk/rig-view');
const data=require('../project/band-settings');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');

test('regenerate all 221 drawings with one fixed choice per build',()=>{
  assert.deepEqual(JSON.parse(study.serialize(study.report())),data);
  assert.equal(data.standing.n,13);
  assert.equal(data.moving.n,208);
  assert.deepEqual([data.moving.harness,data.moving.gear],[13,0]);
});

test('scale selection minimizes peak percentage, not nearest size or mean error',()=>{
  assert.equal(study.scaleFor([.8,.8,1.4]),1.1);
  assert.equal(study.scaleFor([.95],[.9,1]),1);
  assert.throws(()=>study.scaleFor([]));
  const base=study.standing(profiles[0]).start.edges;
  for(const p of profiles){
    const neutral=study.standing(p).start.edges,row=data.byBuild[p.id];
    const loss=(a,b)=>Math.max(...neutral.map((edge,i)=>
      100*Math.abs(edge.d/(base[i].d*(edge.family==='upper'?a:b))-1)));
    const min=choices=>Math.min(...choices.map(([a,b])=>loss(a,b)));
    const levels=study.options.levels;
    const grid=levels.flatMap(a=>levels.map(b=>[a,b]));
    const [fixed,three,nine,split,continuous,custom]=row.peaks.stand;
    for(const [actual,expected] of [[fixed,loss(1,1)],[three,min(levels.map(x=>[x,x]))],
      [nine,min(study.options.fine.map(x=>[x,x]))],[split,min(grid)]]){
      assert.ok(Math.abs(actual-expected)<1e-7);
    }
    assert.ok(continuous<=split&&continuous<=nine);
    assert.equal(custom,0);
  }
});

test('the same front column spans the two extremes on every profile',()=>{
  for(const row of Object.values(data.byBuild)){
    const {critical,series,worst}=row.columns;
    assert.equal(critical.panel,'L front');
    assert.equal(critical.column,4);
    assert.deepEqual(worst.upper,critical);
    assert.equal(critical.path.shortest,'right-step');
    assert.equal(critical.path.longest,'left-bent');
    assert.deepEqual(series.stand,{segment:1,path:1,chord:1});
    assert.equal(Object.keys(series).length,17);
    for(const [metric,record] of [['segment',row.floor],['path',critical.path],['chord',critical.chord]]){
      const values=Object.values(series).map(v=>v[metric]);
      const low=Math.min(...values),high=Math.max(...values);
      const optimum=(low+high)/2;
      const peak=s=>100*Math.max(...values.map(v=>Math.abs(v/s-1)));
      assert.ok(Math.abs(peak(optimum)-record.percent)<2e-6);
      for(const x of [.99,1.01])assert.ok(peak(x*optimum)>peak(optimum));
    }
    assert.ok(Math.abs(critical.path.percent-critical.chord.percent)<.015);
    assert.ok(worst.lower.path.percent<critical.path.percent);
  }
});

test('preserve the tradeoff and distinguish the selected pose from standing',()=>{
  assert.deepEqual(data.standing.nineToSplit,{better:0,worse:9,same:4});
  assert.deepEqual(data.moving.nineToSplit,{better:90,worse:54,same:64});
  assert.deepEqual(data.moving.threeToSplit,{better:15,worse:1,same:192});
  for(const p of profiles)for(const q of poses){
    const table=view.settingTable(data,p.id,q.id);
    const numbers=[...table.matchAll(/<td>([\d.]+)%<\/td>/g)].map(m=>m[1]);
    const peaks=data.byBuild[p.id].peaks;
    assert.deepEqual(numbers,[0,1,2,3,5].flatMap(i=>[peaks.stand[i].toFixed(1),peaks[q.id][i].toFixed(1)]));
  }
});
