'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const path=require('node:path'),{createHash}=require('node:crypto');
const m=require('../desk/rig-model'),blend=require('../desk/shoulder-blend'),hand=require('../desk/hand');
const source=require('./shoulder_map'),joint=require('./front_joint'),motion=require('./choice_motion');
const {rotate,setup}=require('./head_turn'),{inspect}=require('./choice_survey');
const p=source.profiles.find(v=>v.id==='middle');
const example={...p,shoulderWidth:.93*p.shoulderWidth,torso:.87*p.torso};
const choices=require('../project/choice-motion'),survey=require('../project/choice-survey');
const turns=require('../project/head-turn'),control=require('../project/head-control'),height=require('../project/head-height');

test('standing decisions and illustration use only the original grid',()=>{
  assert.throws(()=>blend.choose([false]));
  assert.throws(()=>blend.move({},null,.6));
  assert.equal(blend.choose(Array(5).fill(true)).three,1);
  const settings=motion.select(example);
  assert.deepEqual(settings,{long:1,short:0,binary:0,three:.5,five:.75});
  assert.deepEqual(settings,blend.choose(inspect(example,28)));
  assert.deepEqual(survey[28].byStep,[25,27,28,32,39]);
  assert.deepEqual(survey[56].byStep,[25,27,28,34,42]);
  for(const n of [28,56]){
    assert.equal(survey[n].nonmonotone,0);
    for(const key of ['binary','three','five'])assert.equal(survey[n][key].switches,14);
    assert.equal(survey[n].three.conflicts,survey[n].binary.conflicts);
    assert.equal(survey[n].five.conflicts,n===28?25:30);
  }
});
test('reusing unchanged segments agrees with both full wrist drawings',()=>{
  const q=source.poses.find(v=>v.id==='left-bent'),arms=require('../project/wrist-replay').arms[q.id];
  for(const n of [28,56]){
    const ref=joint.reference(example,n);
    const fast=motion.score(example,q,arms,n,ref,motion.select(example));
    for(const [mode,pose] of [['original',q],['midpoint',hand.centered(q,arms)]]){
      const full=joint.evaluate(example,pose,n,ref);
      for(const [name,key] of [['short','two'],['long','medium']])
        assert.deepEqual(fast[name][mode].slice().sort(),full[key].contacts.slice().sort());
    }
  }
});
test('a turn preserves its pivot and the neutral control',()=>{
  const I=[[1,0,0],[0,1,0],[0,0,1]],turn=[[0,-1,0],[1,0,0],[0,0,1]];
  const mesh={positions:[1,2,3,4,2,3]};
  assert.deepEqual(rotate(mesh,turn,[1,2,3]).positions,[1,2,3,1,5,3]);
  assert.deepEqual(mesh.positions,[1,2,3,4,2,3]);
  for(const n of [28,56]){
    const {g,head,shapes}=setup(example,n,motion.select(example));
    for(const h of [3,18])for(const s of shapes.values())
      assert.equal(s.hit(rotate(head,I,g.spine.point(0,g.neck+h,0))),s.head);
  }
});
test('clip totals, paired switches, marker losses and mannequin controls reconcile',()=>{
  assert.equal(choices.sampled.n,14*662);
  assert.deepEqual([turns.pooled.complete.times,control.times],[508,451]);
  assert.equal(height.n,survey.n);
  for(const n of [28,56]){
    const original=height[n].original;
    assert.equal(original.long,survey[n].byStep[4]);
    assert.equal(original.trunk,210);
    for(const r of Object.values(height[n]))for(const key of ['long','short','switch','trunk','inverted'])
      assert.equal(r[key],original[key]+r[key+'Added']-r[key+'Cleared']);
    assert.equal(control.switched[n].fixed.trunk,12);
    assert.equal(control.examples[n].fixed.trunk,0);
    for(const mode of ['original','midpoint']){
      const {three,short}=choices.sampled[n];
      assert.equal(short[mode].long.added,(n===28?503:510)-(mode==='midpoint'?1:0));
      assert.equal(three[mode].short.addedPair,0);
      assert.equal(three[mode].limb,Object.values(choices.byClip).reduce((sum,c)=>sum+c[n].three[mode].limb,0));
    }
    for(const key of ['long','short','three'])for(const mode of ['base','upper']){
      const saved=turns.pooled.consistent[n][key],check=control.switched[n][mode][key];
      assert.equal(saved[mode].head,check.total);
      assert.equal(check.total,check.alone+check.both);
      assert.equal(check.total,saved.fixedHead+saved[mode].added-saved[mode].cleared);
      assert.equal(check.total,Object.values(turns.byClip).reduce((sum,c)=>sum+c.consistent[n][key][mode].head,0));
    }
  }
});
test('study scripts and inputs match the saved reports',()=>{
  for(const report of [choices,survey,turns,control,height])for(const [file,digest] of Object.entries(report.sources))
    assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),digest,file);
});
