'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const study=require('./panel_motion'),settings=require('./band_settings');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const data=require('../project/panel-motion'),archive=require('../project/band-replay');
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');

test('endpoint, curve and spacing components add with sign',()=>{
  const profile=segments=>({segments,path:segments.reduce((a,b)=>a+b,0),chord:8});
  const a=profile(Array(8).fill(1)),long=profile(Array(8).fill(2));
  assert.deepEqual(study.delta(a,{...long,chord:16},0),{change:100,ends:100,bend:0,spacing:0});
  assert.deepEqual(study.delta(a,long,2),{change:100,ends:0,bend:100,spacing:0});
  const shifted=profile([.5,1.5,1,1,1,1,1,1]);
  assert.deepEqual(study.delta(a,shifted,0),{change:-50,ends:0,bend:0,spacing:-50});
  assert.equal(study.dominant(study.delta(a,shifted,1)),'spacing');
  assert.throws(()=>study.delta(a,shifted,8));
});

test('reconstructed final surfaces agree with the viewer on all poses',()=>{
  const rows=poses.map(q=>['viewer',q.id,q]);
  for(const p of profiles){
    const saved=require('../project/band-settings').byBuild[p.id];
    const result=study.replay(p,rows);
    for(const r of result){
      assert.ok(Math.abs(r.peak-saved.peaks[r.group].at(-1))<1e-7);
      for(const face of ['front','back']){
        assert.ok(Math.abs(r[face].final.final.change)<=r.peak+1e-7);
        assert.ok(Math.abs(r[face].raw.raw.change)>=Math.abs(r[face].final.raw.change)-1e-7);
      }
    }
    const stand=study.stages(p,require('../desk/rig-model').standing());
    assert.deepEqual(study.columns(stand.final),settings.standing(p).start.paths.filter(c=>c.family==='upper'));
  }
});

test('preserve archived controls, peaks, attribution counts and source fingerprints',()=>{
  for(const [file,hash] of Object.entries(data.sources)){
    assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),hash);
  }
  study.verify(data.sampled,archive.sampled);
  assert.throws(()=>study.verify({...data.sampled,gear:1},archive.sampled));
  for(const group of ['byBuild','byClip']){
    const parts=Object.values(data[group]);
    for(const [id,row] of Object.entries(data[group]))study.verify(row,archive[group][id]);
    for(const face of ['front','back']){
      const target=data.sampled[face];
      for(const kind of ['dominant','correction']){
        assert.equal(Object.values(target[kind]).reduce((a,b)=>a+b),8606);
        for(const key of Object.keys(target[kind]))
          assert.equal(parts.reduce((n,p)=>n+p[face][kind][key],0),target[kind][key]);
      }
      for(const [phase,record,stage] of [['before','worstBefore','raw'],['after','worstAfter','final']]){
        assert.equal(Math.max(...parts.map(p=>p[face][phase].worst)),target[phase].worst);
        const v=target[record][stage];
        assert.equal(Math.abs(v.change),target[phase].worst);
        assert.ok(Math.abs(v.change-v.ends-v.bend-v.spacing)<1e-7);
      }
    }
  }
});
