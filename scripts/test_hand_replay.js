'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),f=require('../desk/fixed');
const {rotation,apply,distal}=require('../desk/hand'),{evaluate}=require('./hand_replay');
const {audit}=require('./rig_audit'),{score}=require('./rig_bands');
const near=(a,v)=>assert.ok(m.len(m.sub(a,v))<1e-8);
test('minimal rotation is proper, preserves its axis, and rejects opposite or zero directions',()=>{
  const a=m.unit([1,-2,3]),z=m.unit([3,1,2]),r=rotation(a,z);
  near(r(a),z);near(r(m.cross(a,z)),m.cross(a,z));
  near(m.cross(r(m.X),r(m.Y)),r(m.Z));
  near(rotation(a,a)(m.Y),m.Y);
  assert.throws(()=>rotation(m.X,m.mul(m.X,-1)),/Ambiguous/);
  assert.throws(()=>rotation(m.X,[0,0,0]),/Undefined/);
});
test('rotation preserves wrist distance, hand and thumb shape and does not touch other parts',()=>{
  const p=profiles[0],q=poses.find(v=>v.id==='left-bent'),g=m.shape(p,q),scene=b.simulate(p,q);
  const saved=structuredClone(scene),next=apply(scene,g,{L:[1,0,0]});
  const wrist=g.sides[0].fore.point(0,-104,0);
  for(const [i,part] of scene.body.entries()){
    const other=next.body[i];
    if(!distal(part)||part.name.startsWith('R')){assert.equal(other,part);continue}
    for(let k=0;k<part.positions.length;k+=3){
      const distance=v=>m.len(m.sub(v.positions.slice(k,k+3),wrist));
      assert.ok(Math.abs(distance(part)-distance(other))<1e-8);
    }
  }
  assert.equal(next.panels,scene.panels);assert.equal(next.zones,scene.zones);
  assert.deepEqual(saved,scene);
});
test('recombined flags match full independent scene audits for all 16 poses',()=>{
  const data=require('../project/hand-replay');
  for(const [i,q] of poses.entries()){
    const p=profiles[i%13],g=m.shape(p,q),scene=b.shoulders(b.simulate(p,q),g,-1);
    const hands=data.directions[q.id],row=evaluate(p,q,hands);
    for(const [k,dirs] of Object.entries({original:{},left:{L:hands.L},right:{R:hands.R},both:hands})){
      const s=apply(scene,g,dirs);
      const gear=f.inspect(s,g,f.reference(p),f.sample(s),'pivot',f.scale(p));
      assert.equal(row[k].gear,gear.some(t=>t.body.length>0||t.harness.length>0));
      assert.equal(row[k].harness,score(s).flags.any);
      const targets=s.body.filter(distal);
      const trunk=s.body.filter(p=>p.name==='Trunk');
      const shoulders=s.zones.filter(p=>p.name.endsWith(' yoke'));
      assert.equal(row[k].trunk,!!audit(trunk,targets).body.length);
      assert.equal(row[k].shoulder,!!audit(shoulders,targets).body.length);
    }
  }
});
