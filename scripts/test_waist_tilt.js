'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),c=require('../desk/carried');
const {center,tilt,run,summarize}=require('./waist_tilt');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {len,sub}=m;
const close=(x,y)=>assert.ok(Math.abs(x-y)<1e-8);
test('tilt preserves size, centre, far ends and source data',()=>{
  const p=profiles[0],ref=b.reference(p);
  for(const q of [m.standing(),...poses]){
    const g=m.shape(p,q),scene=b.shoulders(b.simulate(p,q,{},ref),g,-1);
    const input=c.shifted(scene,ref,.25,m.Y);
    const copied=structuredClone(input);
    assert.equal(tilt(input,g,ref,0),input);
    for(const t of [.5,1]){
      const next=tilt(input,g,ref,t);
      close(len(sub(center(next),center(input))),0);
      const waist=s=>s.zones.find(z=>z.name==='Waist').positions;
      const x=waist(input),y=waist(next);
      for(let i=0;i<x.length;i+=3){
        const distance=v=>len(sub(v.slice(i,i+3),v.slice(0,3)));
        close(distance(x),distance(y));
      }
      for(const [i,part] of next.panels.entries()){
        const end=part.family==='upper'?120:0;
        assert.deepEqual(part.positions.slice(end,end+15),input.panels[i].positions.slice(end,end+15));
      }
      if(q.id==='stand')assert.equal(input,next);
    }
    assert.deepEqual(input,copied);
  }
});
test('new issues and cleared issues remain separate',()=>{
  const sample=waist=>({waist,harness:waist,either:waist,equipment:false,growth:0,shortening:0});
  const rows=[true,false].map(v=>({original:sample(v),half:sample(!v),full:sample(true)}));
  assert.deepEqual(summarize(rows).variants.half.harness,{total:1,added:1,cleared:1});
});
test('original data reproduce both the earlier harness and gear comparisons',()=>{
  const r=require('../project/waist-tilt'),h=require('../project/carried-motion'),gear=require('../project/fixed-rise');
  const rows=[h.pooled[0],h.pooled[1],h.alongTorso[1],h.pooled[2],h.alongTorso[2]];
  for(const [i,group] of Object.values(r.byCondition).entries()){
    const s=group.variants.original;
    assert.equal(group.n,208);
    assert.equal(s.waist.total,rows[i].counts.waist);
    assert.equal(s.harness.total,rows[i].counts.any);
    assert.equal(s.equipment.total,gear[i].pivot.any);
    for(const v of Object.values(group.variants)){
      for(const k of ['waist','harness','equipment','either'])
        assert.equal(v[k].total,s[k].total+v[k].added-v[k].cleared);
    }
  }
  assert.equal(r.shifted.n,832);
  assert.deepEqual(r.eligible,[]);
  const small=run(profiles.slice(0,1),poses.slice(0,2));
  assert.equal(small.shifted.n,8);
});
