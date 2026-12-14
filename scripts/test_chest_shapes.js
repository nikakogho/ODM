'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const view=require('../desk/chest-view');
const {profiles}=require('../project/rig-profiles');
const p=profiles.find(v=>v.id==='middle');
const edges=require('../project/chest-edges'),study=require('../project/chest-shapes');
const {hits}=require('./chest_between'),{variants,area}=require('./chest_shapes');
const {audit}=require('./rig_audit');

test('both alternatives leave the body and panel ends alone and preserve the front and rear',()=>{
  for(const q of [m.armPose(-5),...require('../project/rig-poses').poses]){
    const scene=b.simulate(p,q,{taper:true}),g=m.shape(p,q);
    const arm=hits(p,q);
    const band=s=>s.zones.find(v=>v.name==='Chest');
    const a=band(scene);
    for(const [name,taper] of Object.entries(variants)){
      const next=b.simulate(p,q,{taper});
      assert.deepEqual(next.body,scene.body);
      assert.deepEqual(next.panels,scene.panels);
      const c=band(next);
      const arms=next.body.filter(v=>v.name.endsWith(' arm'));
      assert.equal(arm[name],audit([c],arms).body.length>0);
      for(let i=0;i<28;i++){
        const pos=(mesh,row)=>mesh.positions.slice(3*(28*row+i),3*(28*row+i+1));
        const width=mesh=>m.dot(g.spine.y,m.sub(pos(mesh,3),pos(mesh,0)));
        if(Math.abs(Math.sin(i*Math.PI/14))<.8){
          for(let j=0;j<4;j++)assert.deepEqual(pos(c,j),pos(a,j));
        }
        if(name==='dip')assert.ok(Math.abs(width(c)-width(a))<1e-7);
        if(name==='trim')assert.ok(width(c)<=width(a)+1e-7);
      }
    }
  }
  assert.equal(area({positions:[0,0,0,0,3,0,4,0,0],indices:[0,1,2]}),6);
});

test('the section diagram uses the selected geometry and the correct comparison',()=>{
  for(const key of Object.keys(variants)){
    const data=view.section(p,key),markup=view.result(p,study,key);
    assert.equal(data.hit,key==='tapered');
    assert.ok(markup.includes(key==='tapered'?'Upper edge crosses':'Band clears'));
    assert.ok(markup.includes(key==='tapered'?'1,705 / 5,428':'169 / 5,428'));
    assert.ok(!/NaN|undefined/.test(markup));
    const width=data.band[3][1]-data.band[0][1];
    assert.ok(Math.abs(width-(key==='trim'?15.75:21))<1e-7);
  }
});

test('recording complements and arm assumptions reconcile with both previous controls',()=>{
  const extra=require('../project/chest-between'),sizes=require('../project/chest-sizes');
  const prior=require('../project/arm-sections');
  assert.equal(extra.all.n,102830);
  assert.equal(extra.all.tapered,3147);
  assert.equal(extra.sampled.n,study.sampled.n);
  for(const key of ['dip','trim']){
    assert.equal(extra.all[key].total,0);
    for(const field of ['total','added','cleared']){
      assert.equal(extra.sampled[key][field],study.sampled[key].upperArm[field]);
      assert.equal(extra.all[key][field],extra.between[key][field]+extra.sampled[key][field]);
      assert.equal(extra.all[key][field],Object.values(extra.byClip).reduce((s,v)=>s+v[key][field],0));
    }
    assert.deepEqual(sizes.cells.original.original[key],study.survey[key].chest);
    for(const [pose,tab] of Object.entries(sizes.cells))for(const [k,v] of Object.entries(tab)){
      assert.equal(v.disagree,0);
      assert.equal(v[key].added,0);
      assert.equal(v[key].total,prior.cells[pose][k].tapered-v[key].cleared);
    }
  }
});

test('paired chest results agree with edge counts and separate clips',()=>{
  for(const [k,ref] of [['survey','survey'],['sampled','poses']]){
    const v=study[k],base=edges[ref];
    assert.equal(v.n,base.n);
    assert.equal(v.tapered.chest.total,base.tapered.hit);
    assert.equal(base.tapered.hit,base.tapered.upper);
    assert.equal(base.before.hit+base.restored-base.removed,base.tapered.hit);
    for(const key of ['dip','trim']){
      for(const [flag,counts] of Object.entries(v[key])){
        if(flag==='areaChangePercent')continue;
        assert.equal(counts.total,v.tapered[flag].total+counts.added-counts.cleared);
        if(k==='sampled')for(const field of Object.keys(counts))
          assert.equal(counts[field],Object.values(study.byClip).reduce((s,r)=>s+r[key][flag][field],0));
      }
    }
  }
});
