'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),crypto=require('node:crypto'),path=require('node:path');
const m=require('../desk/rig-model'),raw=require('../desk/rig-panels'),step=require('../desk/thigh-step');
const full=require('./thigh_choice'),turn=require('./turn_check'),screen=require('./turn_panel');
const trial=require('./turn_steps'),curve=require('../desk/belt-curve'),rims=require('../desk/waist-rims');
const p=require('../project/rig-profiles').profiles.find(v=>v.id==='middle');
const poses=require('../project/rig-poses').poses;
const positions=parts=>parts.map(v=>v.positions);

test('interpolation matches both existing meshes and relaxed panels at the two ends',()=>{
  for(const q of [m.standing(),poses.find(v=>v.id==='left-turn'),poses.find(v=>v.id==='right-step')]){
    for(const n of [28,56]){
      const w=curve.reference(p,n);
      for(const [t,drop] of [[0,.25],[1,.5]]){
        const expected=raw.simulate(p,q,'wrap',{iterations:12,resolution:n,drop,matchGap:true});
        const got=step.rawScene(p,q,n,t);
        for(const k of ['panels','zones','body'])assert.deepEqual(positions(got[k]),positions(expected[k]));
        const target=full.scene(p,q,n,w,drop).current;
        assert.deepEqual(positions(screen.parts(trial.scene(p,q,n,t,w))),positions(screen.parts(target)));
      }
      for(const t of step.steps)assert.ok(rims.check(trial.scene(p,q,n,t,w))<1e-7);
    }
  }
});
test('first clear standing setting is frozen, with fallback to unchanged',()=>{
  assert.equal(step.pick([true,false,true,false,false],[0,1,2,3,4]),1);
  assert.equal(step.pick([true,false,true,false,false],[0,2,4]),4);
  assert.equal(step.pick([true,true,true,true,true],[0,2,4]),0);
  assert.deepEqual(step.blend([0,0,2,4],[2,8,0,2],.25),[.5,2,1.5,3.5]);
  assert.throws(()=>step.blend([1],[2],.35));
});
test('cached wrist screen matches full replay for the moving parts',()=>{
  const frames=poses.map((pose,i)=>{const other=poses[(i+2)%poses.length];
    return {pose,arms:{L:other.left.lowerArm,R:other.right.lowerArm}};});
  const sample=screen.run(p,frames),all=turn.run(p,frames);
  for(const n of [28,56])for(const mode of ['original','midpoint'])for(const [i,v] of sample.entries()){
    for(const [j,key] of ['before','after'].entries()){
      const got=v[n][key][mode].filter(k=>k!=='Both bands').sort();
      const ref=all[n][mode][i][j].pairs.filter(k=>/ (hip|thigh band) \/ /.test(k)).sort();
      assert.deepEqual(got,ref);
    }
  }
});
test('turn studies pin dependencies and distinguish new pairs from newly flagged builds',()=>{
  const reports=['turn-check','turn-panel','turn-steps','turn-direction'].map(name=>require('../project/'+name+'.json'));
  for(const {sources} of reports)for(const [file,hash] of Object.entries(sources)){
    const buf=fs.readFileSync(path.join(__dirname,'..',file));
    assert.equal(crypto.createHash('sha256').update(buf).digest('hex'),hash,file);
  }
  const [check,panel,steps,direction]=reports;
  assert.deepEqual(steps.five.used,{'1':202,'2':26});
  assert.equal(steps.five.anyGrid,14);
  assert.equal(steps.end.anyGrid,93);
  for(const key of ['five','end']){
    assert.equal(direction[key+'Agreement'].alwaysCross,check.builds);
    assert.equal(direction[key+'Agreement'].alwaysNewHip,0);
    assert.equal(Object.keys(direction[key]).length,8);
    for(const n of [28,56]){
      assert.equal(steps[key][n].standingBlocked,0);
      assert.deepEqual(direction[key]['waist-fixed'][n].gained,steps[key][n].gained);
    }
  }
  assert.equal(check.times,1);
  assert.equal(panel.allTurns.n,check.builds*check.scheduled);
  assert.equal(panel.allTurns.persistent.thighsApart,0);
  for(const n of [28,56])for(const mode of ['original','midpoint']){
    const r=check.switched[n][mode];
    assert.equal(r.harness.added,0);
    assert.equal(r.newHip,n===28?54:86);
    assert.equal(r.newHip,r.newPairAlreadyFlagged);
    assert.equal(panel.remaining[n][mode].newPairs,0);
    assert.equal(steps.end[n].anyNew,r.newHip);
  }
});
