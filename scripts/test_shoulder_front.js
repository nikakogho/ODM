'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const path=require('node:path'),{createHash}=require('node:crypto');
const screen=require('./shoulder_front'),front=require('../desk/shoulder-front'),survey=require('./front_survey');
const source=require('./shoulder_map'),m=require('../desk/rig-model'),shape=require('../desk/shoulder-shape');
const {controls}=require('./current_survey'),{crossingFaces}=require('./rig_audit');

test('isolating the strips preserves body vertices and both shoulder controls',()=>{
  for(const p of source.profiles)for(const n of screen.grids){
    for(const q of [m.standing(),...source.poses]){
      const {scene,g}=source.make(p,q,n),fast=screen.bodyAndStrips(p,q,n);
      assert.deepEqual(fast.scene.body,scene.body);
      assert.deepEqual(source.yokes(fast.scene),source.yokes(scene));
      for(const part of source.yokes(scene)){
        assert.equal(front.move(part,g,'base'),part);
        assert.deepEqual(front.move(part,g,'medium'),shape.move(part,g,'medium'));
        for(const key of Object.keys(front.weights)){
          const moved=front.move(part,g,key),v=moved.positions;
          assert.deepEqual(v.slice(0,9),part.positions.slice(0,9));
          assert.deepEqual(v.slice(key==='one'?18:27),part.positions.slice(key==='one'?18:27));
          for(const j of [9,18]){
            const width=x=>m.sub(x.slice(j,j+3),x.slice(j+6,j+9));
            assert.ok(m.len(m.sub(width(v),width(part.positions)))<1e-8);
          }
        }
      }
    }
  }
  assert.throws(()=>front.move({},null,'unknown'));
});
test('synthetic illustration isolates the head crossing on all three grids',()=>{
  const p=source.profiles.find(v=>v.id==='middle');
  const example={...p,shoulderWidth:.92*p.shoulderWidth,torso:.87*p.torso};
  for(const n of [28,56,84]){
    const row=screen.inspect(example,m.standing(),n);
    for(const size of ['narrow','original','wide']){
      assert.deepEqual(row.medium['original-'+size],['L yoke / Head','R yoke / Head']);
      assert.deepEqual(row.two['original-'+size],[]);
    }
  }
});
test('isolated survey agrees with full-model contact pairs',()=>{
  for(const p of source.profiles){
    const row=survey.check(p);
    for(const n of screen.grids)for(const [pose,q] of Object.entries(controls)){
      const {scene,g}=source.make(p,q,n);
      for(const key of front.keys){
        const pairs=source.yokes(front.apply(scene,g,key)).flatMap(strip=>
          scene.body.filter(obj=>crossingFaces(strip,[obj]).length).map(obj=>strip.name+' / '+obj.name));
        assert.deepEqual(pairs,row[n][pose][key]);
      }
    }
  }
});
test('the standing selector changes only a removable head or neck conflict',()=>{
  const choose=require('./front_choice'),p=source.profiles.find(v=>v.id==='middle');
  for(const medium of [true,false])for(const two of [true,false])
    assert.equal(choose.choice({medium,two}),medium&&!two?'two':'medium');
  for(const profile of source.profiles)assert.equal(choose.run(profile).pick,'medium');
  const example=choose.run({...p,shoulderWidth:.92*p.shoulderWidth,torso:.87*p.torso});
  assert.equal(example.pick,'two');
  for(const n of screen.grids){
    assert.equal(Object.keys(example[n]).length,17);
    assert.equal(example[n].stand.before,true);
    assert.ok(example[n].stand.removed.includes('L yoke / Head'));
  }
});
test('grouped replay, archived controls and published input digests',()=>{
  const data=require('../project/shoulder-front'),cases=require('../project/front-survey');
  assert.deepEqual(screen.viewer(),data.viewer);
  const joint=require('../project/front-joint'),coverage=require('../project/front-coverage');
  const choice=require('../project/front-choice');
  for(const report of [data,cases,joint,coverage,choice])for(const [file,digest] of Object.entries(report.sources))
    assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),digest,file);
  screen.verify(data.sampled,r=>r.sampled);
  assert.equal(data.sampled.n,8606);
  for(const n of screen.grids){
    const counts=cases[n];
    assert.equal(choice[n].selected,choice[n].two+choice[n].changedChoice);
    assert.equal(choice[n].moving.n,16*choice.n);
    assert.equal(choice[n].moving.added+choice[n].moving.newGear,0);
    assert.ok(choice[n].moving.addedPairs['R yoke / R arm']>0);
    assert.equal(choice[n].either.selected,choice[n].either.medium-choice[n].either.cleared);
    for(const key of front.keys){
      const result=joint.sampled[n][key],either=coverage[n].either[key];
      assert.equal(result.harness.total,joint.sampled[n].medium.harness.total+result.harness.added-result.harness.cleared);
      assert.deepEqual(result.contacts.pairs,data.sampled[n][key]['original-original'].pairs);
      assert.equal(either.harness.total,coverage[n].byMass.reduce((acc,r)=>acc+r[key].total,0));
      assert.equal(either.contacts.total,counts.either[key].total);
      for(const category of ['fold','other','gear','adjacent']){
        assert.equal(result[category].total,0);
        assert.equal(either[category].total,0);
      }
    }
    for(const k of front.keys){
      for(const pose of ['standing','rightStep','either']){
        const r=counts[pose],s=r[k];
        assert.equal(r.n,5428);
        assert.equal(s.total,r.base.total+s.added-s.cleared);
        assert.ok(s.newHeadOrNeck<=s.addedPair);
      }
      for(const [mode,row] of Object.entries(data.sampled[n][k])){
        assert.equal(row.total,data.sampled[n].base[mode].total+row.added-row.cleared);
        for(const scope of [data.byClip,data.byBuild])for(const field of ['total','added','cleared','addedPair'])
          assert.equal(Object.values(scope).reduce((sum,v)=>sum+v[n][k][mode][field],0),row[field]);
      }
    }
  }
});
