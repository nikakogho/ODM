'use strict';
const {createHash}=require('node:crypto'),fs=require('node:fs'),path=require('node:path');
const test=require('node:test'),assert=require('node:assert/strict');
const study=require('./panel_pairs'),archive=require('../project/panel-spacing'),data=require('../project/panel-pairs');
const view=require('../desk/rig-view'),spacing=require('../desk/panel-spacing'),motion=require('./panel_motion');
const profiles=require('../project/rig-profiles').profiles,poses=require('../project/rig-poses').poses;

test('all profile and clip results preserve the paired controls',()=>{
  for(const [file,digest] of Object.entries(data.sources)){
    assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),digest);
  }
  study.verify(data.sampled,archive.sampled);
  for(const kind of ['byBuild','byClip']){
    const groups=Object.values(data[kind]);
    for(const [key,part] of Object.entries(data[kind])){
      study.verify(part,archive[kind][key]);
      for(const name of ['full','half'])assert.equal(archive[kind][key][name].retained,true);
    }
    for(const name of ['base','full','half']){
      const row=data.sampled[name];
      for(const key of ['belowMinusOne','aboveOne'])
        assert.equal(row[key],groups.reduce((n,g)=>n+g[name][key],0));
      for(const mode of ['original','fine']){
        assert.equal(row[mode].any,40);
        assert.equal(row[mode].changed,0);
        assert.equal(row[mode].any,groups.reduce((n,g)=>n+g[name][mode].any,0));
        for(const [pair,c] of Object.entries(row[mode].pairs)){
          assert.match(pair,/hip \/ [LR] (hand|forearm|thumb)$/);
          assert.equal(c.total,groups.reduce((n,g)=>n+(g[name][mode].pairs[pair]?.total||0),0));
        }
      }
    }
  }
});

test('a changed body contact cannot hide inside an unchanged drawing count',()=>{
  const initial={peak:3,original:['A / X'],fine:[]},newHit={peak:3,original:['A / Y'],fine:[]};
  const result=study.summary([{base:initial,half:initial,full:newHit}]);
  assert.equal(result.full.original.any,1);
  assert.equal(result.full.original.added,1);
  assert.equal(result.full.original.cleared,1);
  assert.equal(result.full.original.changed,1);
});

test('the viewer compares the same inner edge in all three rows',()=>{
  const p=profiles.find(p=>p.id==='larger-shorter');
  const neutral=motion.stages(p,require('../desk/rig-model').standing()).final;
  const scene=motion.stages(p,poses.find(q=>q.id==='right-step')).final;
  const html=view.compareSpacing(scene,neutral,spacing);
  assert.equal((html.match(/<rect x=/g)||[]).length,24);
  assert.doesNotMatch(html,/style=/);
  assert.match(html,/\+52.0%/);
  assert.doesNotMatch(html,/NaN|undefined/);
  assert.equal((view.compareSpacing(neutral,neutral,spacing).match(/<b>0.0%/g)||[]).length,3);
});
