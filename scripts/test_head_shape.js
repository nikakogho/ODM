'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const path=require('node:path'),{createHash}=require('node:crypto');
const {setup,rings,inspect}=require('./head_shape'),{rounded}=require('../desk/head-outline');
const {translate}=require('./head_shift'),{crossingFaces}=require('./rig_audit');
const model=require('../project/head-shape'),outline=require('../project/head-outline');
const profile=require('../project/rig-profiles').profiles.find(p=>p.id==='middle');
const task={profile,vertical:profile.shoulderHeight+17,crown:profile.shoulderHeight+270,breadth:152,length:193};
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,a+' vs '+b);

test('height, breadth and length hold for both outlines and both grids',()=>{
  for(const n of [28,56]){
    const {forms,g}=setup(task,n),scale=640/profile.stature;
    const v=forms.linked.head;
    assert.equal(rounded(v,n,2),v);
    for(const power of [2,2.375,2.75]){
      const h=rounded(v,n,power),rows=rings(h,n);
      close(rows.at(-1).height,g.h+scale*task.crown);
      for(const [axis,key] of [[0,'breadth'],[2,'length']]){
        const values=h.positions.filter((_,i)=>i%3===axis);
        close((Math.max(...values)-Math.min(...values))/scale,task[key]);
      }
    }
    assert.throws(()=>rounded(v,n,1));
    const row=inspect(task,n);
    assert.ok(row.limited.neckOrder&&row.limited.neckGap);
    assert.ok(!row.linked.order&&!row.linked.neckGap);
    assert.equal(row.paired.overlap,true);
    assert.equal(row.linked.overlap,false);
    assert.deepEqual(crossingFaces(v,[forms.linked.trunk]),[]);
    assert.deepEqual(forms.linked.head,forms.paired.head);
  }
});
test('standing paired differences and alternate file predictions reconcile',()=>{
  for(const n of [28,56]){
    const ref=model[n].vertical;
    for(const r of Object.values(model[n])){
      for(const [k,d] of Object.entries(r.againstVertical))assert.equal(r[k],ref[k]+d.added-d.cleared);
      assert.equal(r.overlap,r.crosses+r.hidden);
    }
    assert.equal(model[n].paired.hidden,27);
    assert.equal(model[n].linked.order,0);
    assert.equal(model[n].linked.neckGap,0);
    assert.ok(model[n].slope.longTrunk>4000);
    assert.equal(outline[n].ellipse.long,model[n].linked.long);
    assert.equal(outline[n].outline.long,10);
    assert.equal(outline[n].closer+outline[n].further,model.n);
    for(const [label,r] of Object.entries(outline.folds)){
      assert.notEqual(r.train,label);
      assert.equal(r.power,outline.powers[r.trainMeanAbsoluteMm.indexOf(Math.min(...r.trainMeanAbsoluteMm))]);
      assert.ok(r[n].outline.meanAbsolute<r[n].ellipse.meanAbsolute);
    }
  }
});
test('centroid shift is applied after rotation and never mutates the input',()=>{
  const v={positions:[1,2,3,4,2,3]};
  const result=translate(v,[[0,-1,0],[1,0,0],[0,0,1]],[1,2,3],[5,0,-2]);
  assert.deepEqual(result.positions,[6,2,1,6,5,1]);
  assert.deepEqual(v.positions,[1,2,3,4,2,3]);
});
test('source hashes and all selected head motion comparisons reconcile',()=>{
  const shift=require('../project/head-shift');
  const trade=require('../project/head-trade'),zero=require('../project/head-zero');
  for(const n of [28,56]){
    assert.deepEqual(trade[n].standingEither,[4,0,0]);
    assert.equal(trade[n].grid.n,trade.builds*shift.times);
    assert.ok(trade.across.consistentBody<=trade[n].grid.consistentBody);
    for(const key of ['examples','prior','changed']){
      const stats=zero[key][n].pooled;
      assert.equal(stats.other.long,shift[key][n].pooled.middle.long);
      for(const ref of ['own','midway','other']){
        assert.equal(stats[ref].long,stats.other.long+stats[ref].added-stats[ref].cleared);
        assert.ok(stats.aloneAll<=stats[ref].alone&&stats.aloneAny>=stats[ref].alone);
      }
    }
  }
  for(const report of [model,outline,shift,trade,zero,require('../project/head-holdout')])
    for(const [file,digest] of Object.entries(report.sources))
      assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),digest,file);
  for(const [key,size] of [['examples',13],['prior',14],['changed',4]])for(const n of [28,56]){
    const {neutral,pooled,byClip}=shift[key][n];
    assert.equal(neutral.n,size);
    assert.equal(neutral.torso,0);
    for(const mode of ['base','upper','middle','high']){
      const r=pooled[mode];
      assert.equal(r.n,shift.times*size);
      assert.ok(r.alone<=r.long);
      assert.equal(r.long,Object.values(byClip).reduce((s,v)=>s+v[mode].long,0));
      if(mode==='middle'||mode==='high'){
        assert.equal(r.long,pooled.base.long+r.added-r.cleared);
        assert.ok(pooled.both<=r.long);
      }
    }
  }
});
