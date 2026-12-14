'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const map=require('./belt_map'),screen=require('./belt_curve'),joint=require('./belt_joint');
const curve=require('../desk/belt-curve'),source=require('./shoulder_map'),rims=require('../desk/waist-rims');
const m=require('../desk/rig-model'),base=require('../project/belt-map'),comparison=require('../project/belt-curve');

test('the browser geometry preserves every panel, upper rim and lip profile',()=>{
  assert.equal(curve.weight(0),0);
  assert.equal(curve.weight(Math.PI/4),1);
  assert.equal(curve.weight(Math.PI/2),0);
  for(const p of source.profiles)for(const n of map.resolutions){
    const w=curve.reference(p,n);
    for(const [i,angle] of base.viewer.columns[n].entries())assert.ok(Math.abs(w[i]-curve.weight(-angle))<1e-8);
    for(const q of [m.standing(),source.poses.find(q=>q.id==='left-step')]){
      const original=map.make(p,q,n).scene,before=rims.waist(original);
      assert.deepEqual(rims.waist(curve.build(p,q,w,0,n)),before);
      const next=curve.build(p,q,w,joint.height,n),after=rims.waist(next);
      assert.deepEqual(next.panels,original.panels);
      assert.deepEqual(next.zones,curve.change(original,w,joint.height).zones);
      assert.deepEqual(after.positions.slice(6*w.length),before.positions.slice(6*w.length));
      assert.notDeepEqual(after.positions,before.positions);
      assert.ok(rims.check(next)<1e-7);
      for(let i=0;i<w.length;i++){
        const lip=b=>m.sub(rims.vertex(b,i),rims.vertex(b,i+w.length));
        assert.ok(m.len(m.sub(lip(before),lip(after)))<1e-8);
        if(w[i]===0)assert.deepEqual(rims.vertex(after,i),rims.vertex(before,i));
      }
    }
  }
});
test('regenerate grouped controls and both full-body variants',()=>{
  assert.deepEqual(map.viewer(),base.viewer);
  assert.deepEqual(screen.viewer(),comparison.viewer);
  assert.deepEqual(joint.viewer(),require('../project/belt-joint').viewer);
});
test('paired aggregates include both clips, both resolutions and every build',()=>{
  const full=require('../project/belt-joint');
  assert.equal(full.height,joint.height);
  for(const report of [base,comparison,full]){
    assert.equal(report.sampled.n,8606);
    for(const [file,hash] of Object.entries(report.sources))
      assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),hash,file);
  }
  for(const n of map.resolutions){
    const thigh=base.sampled[n].parts['L thigh'];
    assert.equal(thigh.count,thigh.rows[0]);
    assert.equal(thigh.atHip,0);
    assert.equal(curve.heights.find(h=>!comparison.sampled[n][h].body.pairs['L thigh']),full.height);
    for(const scope of ['byBuild','byClip']){
      const sum=f=>Object.values(full[scope]).reduce((a,row)=>a+f(row),0);
      assert.equal(sum(r=>r.n),full.sampled.n);
      for(const key of ['base','changed','added','cleared'])
        assert.equal(sum(r=>r[n].flag[key]),full.sampled[n].flag[key]);
      for(const [id,row] of Object.entries(full[scope])){
        const before=base[scope][id][n],after=comparison[scope][id][n][full.height],result=row[n];
        assert.equal(result.flag.changed,result.flag.base-result.flag.cleared);
        assert.equal(result.newIssues+result.flag.added+result.gear.changed+result.waist.changed,0);
        for(const k of ['gear','fold','panels','bands'])assert.equal(after[k].total,0);
        assert.equal(after.body.added,0);
        assert.equal(after.body.cleared,before.parts['L thigh']?.count||0);
        assert.equal(after.body.total,result.remaining.Waist||0);
        assert.equal(after.body.pairs['L thigh'],undefined);
        for(const k of ['L forearm','R forearm'])assert.equal(after.body.pairs[k],before.parts[k]?.count);
      }
    }
  }
});
