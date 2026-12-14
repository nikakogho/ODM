'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const m=require('../desk/rig-model'),panels=require('../desk/rig-panels'),bands=require('../desk/rig-bands');
const rims=require('../desk/waist-rims'),width=require('../desk/waist-width');
const center=require('./waist_width'),anchored=require('./waist_anchor'),check=require('./width_check');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const archive=require('../project/waist-rims'),grid=require('../project/rim-grid');

test('triangle inequality measures only the minimum positive growth from the standing path',()=>{
  const column=(path,chord)=>[{panel:'L back',column:1,path,chord}];
  const standing=column(10,7);
  assert.equal(width.bound(standing,column(15,12.5)).floor,25);
  assert.equal(width.bound(standing,column(15,10)).floor,0);
  assert.equal(width.bound(standing,column(8,6)).floor,0);
  assert.throws(()=>width.bound(standing,column(8,9)));
  assert.throws(()=>width.bound(standing,[]));
  const scene={panels:[{positions:[0,0,0,0,3,4],name:'A'}]};
  assert.equal(check.absolute(scene,[[{i:0,j:3,distance:8}]]).diff,3);
});
test('height changes preserve the raw midline, rim lip and all seam correspondences',()=>{
  const q=poses[2];
  for(const p of profiles){
    const g=m.shape(p,q),raw=panels.simulate(p,q,'wrap',{iterations:12,...bands.combined});
    assert.throws(()=>width.resize(raw,g,0));
    for(const w of width.widths){
      const belt=rims.waist(width.resize(raw,g,w)),n=belt.positions.length/12;
      assert.deepEqual([0,1,2,3].map(i=>rims.vertex(belt,i*n)[1]-g.h+10),[-w/2,1-w/2,w/2-1,w/2]);
    }
    const base=rims.build(raw,g,true),fixed=anchored.scenes(p,q,28);
    assert.deepEqual(width.build(raw,g,36).panels,base.panels);
    for(const w of width.widths){
      const s=width.build(raw,g,w);
      assert.equal(width.columns(s).length,30);
      assert.equal(rims.check(s),0);
      assert.equal(rims.check(fixed[w]),0);
      for(const [i,part] of fixed[w].panels.entries()){
        if(part.family==='lower')assert.deepEqual(part.positions,base.panels[i].positions);
      }
    }
    // Holding the lower edge and dropping the upper edge by nine units
    // produces exactly the upper geometry of a centred half-width belt.
    for(const [i,part] of fixed[27].panels.entries())if(part.family==='upper')
      assert.deepEqual(part.positions,width.build(raw,g,18).panels[i].positions);
  }
});
test('recompute standing and all grouped poses for both edge choices',()=>{
  assert.deepEqual(center.viewer(),require('../project/waist-width').viewer);
  assert.deepEqual(anchored.viewer(),require('../project/waist-anchor').viewer);
});
test('higher resolution controls, source hashes and paired changes reconcile',()=>{
  const c=require('../project/waist-width'),f=require('../project/width-check');
  const a=require('../project/waist-anchor'),b=require('../project/anchor-fine');
  for(const report of [c,f,a,b]){
    assert.equal(report.sampled.n,8606);
    for(const [file,hash] of Object.entries(report.sources))
      assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),hash,file);
    for(const k of ['byBuild','byClip'])for(const w of width.widths){
      const rows=Object.values(report[k]),saved=report.sampled[w];
      for(const metric of ['floor','growth','shortening','peak']){
        assert.equal(saved[metric].lower+saved[metric].higher+saved[metric].same,8606);
        assert.equal(Math.max(...rows.map(row=>row[w][metric].worst)),saved[metric].worst);
      }
      for(const field of ['issues','gear','harness','upper','hip','detail'])for(const op of ['total','added','cleared'])
        assert.equal(rows.reduce((acc,row)=>acc+row[w][field][op],0),saved[field][op]);
      assert.ok(saved.floor.worst<=saved.growth.worst+1e-7);
      assert.equal(saved.harness.total,report.sampled[36].harness.total+saved.harness.added-saved.harness.cleared);
    }
  }
  for(const [low,high] of [[c,f],[a,b]]){
    check.verify(high.sampled,low.sampled,grid.sampled);
    center.verify(low.sampled,archive.sampled);
    for(const key of ['byBuild','byClip'])for(const [id,group] of Object.entries(high[key])){
      check.verify(group,low[key][id],grid[key][id]);
      center.verify(low[key][id],archive[key][id]);
      assert.deepEqual(f[key][id][36],b[key][id][36]);
    }
    for(const k of ['standing','moving'])check.verify(high.viewer[k],low.viewer[k]);
  }
});
