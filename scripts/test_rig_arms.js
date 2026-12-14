'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {resize,bodyAt,tally,report}=require('./rig_arms');
const model=require('../desk/rig-model');
const {poses}=require('../project/rig-poses.json');
const {profiles}=require('../project/rig-profiles.json');
const receipt=require('../project/rig-arms.json');

test('arbitrary rotated and translated axis retains longitudinal coordinates',()=>{
  const f=model.frame([17,-42,35],[1,2,-3]);
  const mesh={positions:[...f.point(8,9,10),...f.point(0,11,0)]};
  const scaled=resize(mesh,f,1.15);
  const expected=[...f.point(9.2,9,11.5),...f.point(0,11,0)];
  for(let i=0;i<6;i++)assert.ok(Math.abs(expected[i]-scaled.positions[i])<1e-10);
  assert.equal(resize(mesh,f,1),mesh);
  assert.throws(()=>resize(mesh,f,0),/radius factor/);
});

test('the four arm surfaces change radially and their ring centres stay fixed',()=>{
  const g=model.shape(profiles[3],poses.find(q=>q.id==='left-bent'));
  const count=28,body=model.figure(g,count).body;
  const original=structuredClone(body);
  for(const scale of [0.85,1.15]){
    const revised=bodyAt(body,g,scale);
    let modified=0;
    for(const [j,part] of body.entries()){
      if(!/^[LR] (fore)?arm$/.test(part.name)){
        assert.equal(revised[j],part);
        continue;
      }
      modified++;
      assert.equal(revised[j].indices,part.indices);
      for(let i=0;i<part.positions.length;i+=3*count){
        const ring=Array.from({length:count},(_,k)=>i+3*k);
        const centre=[0,1,2].map(k=>ring.reduce((s,n)=>s+part.positions[n+k],0)/count);
        for(const n of ring)for(let k=0;k<3;k++){
          const expected=centre[k]+scale*(part.positions[n+k]-centre[k]);
          assert.ok(Math.abs(expected-revised[j].positions[n+k])<1e-9);
        }
      }
    }
    assert.equal(modified,4);
  }
  assert.deepEqual(body,original);
});

test('persistence is measured on the same case, including non-monotone changes',()=>{
  const inputs=['111','100','010','110','011','001'].map(s=>({
    narrow:+s[0],original:+s[1],wide:+s[2]}));
  assert.deepEqual(tally(inputs,x=>x),{narrow:3,original:4,wide:3,persist:1,
    sensitive:3,narrowRemoved:2,narrowAdded:1,wideRemoved:2,wideAdded:1});
});

test('all cases reproduce, paired totals reconcile with region, side and pose counts',()=>{
  assert.deepEqual(report(),receipt);
  for(const phase of [receipt.standing,receipt.pooled]){
    for(const rule of ['narrow','original','wide']){
      assert.equal(phase.anyYoke[rule],phase.left[rule]+phase.right[rule]-phase.both[rule]);
      assert.equal(phase.anyYoke[rule],Object.values(phase.byPose).reduce((s,v)=>s+v[rule],0));
      assert.ok(phase.anyYoke[rule]<=phase.anyBand[rule]);
    }
    for(const s of [phase.anyYoke,...Object.values(phase.byPair),...Object.values(phase.byRegion)]){
      assert.equal(s.original,s.persist+s.sensitive);
      for(const rule of ['narrow','wide'])
        assert.equal(s[rule],s.original-s[rule+'Removed']+s[rule+'Added']);
    }
  }
  assert.equal(receipt.pooled.n,208);
  assert.equal(receipt.standing.n,13);
  assert.equal(receipt.pooled.anyYoke.persist,26);
  assert.equal(receipt.pooled.byPose['left-bent'].persist,13);
  assert.equal(receipt.pooled.byPose['both-forward'].persist,13);
});
