'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const axis=require('./path_axis'),clips=require('./path_clips'),share=require('./panel_share');
const grid=require('./share_grid'),lengths=require('../desk/panel-lengths');
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,a+' vs '+b);
test('the reference interpolates complete panels between the prior settings',()=>{
  const refs=axis.references();
  for(const idx of [0,1,7,8])for(const extra of [0,8]){
    const t=clips.targets({idx,extra});
    for(const k of ['path','edge']){
      t[0][k].forEach((d,i)=>close(d,refs.originalUniform[idx][k][i]));
      t[4][k].forEach((d,i)=>close(d,refs.half20Axis[extra][k][i]));
    }
  }
});
test('an always-positive length has a lower bound on any fixed target',()=>{
  const data=[1,2,3,1].map(d=>({path:[d],edge:[d],group:'example'}));
  const refs=[1,1.5,2,2.5,3].map(d=>({path:[d],edge:[d]}));
  const result=clips.summary(data,refs);
  close(result.path.floor,50);
  close(result.edge.values[2],50);
  assert.equal(result.edge.base.sign,'longer');
  assert.equal(result.path.next.sign,'shorter');
});
test('opposite targets conserve length and the optimum matches analytic cases',()=>{
  const pair=[{a:10,b:12,side:1},{a:10,b:8,side:-1}];
  close(share.best(pair),0);
  close(share.error(pair,2),0);
  pair[1].b=10;
  close(share.best(pair),10);
  assert.equal(share.available(pair,.099),null);
  pair[0].b=54;
  close(share.best(pair),220);
});
test('column lengths change equally and oppositely while hip and posed geometry stay fixed',()=>{
  const p=profiles[1],w=curve.reference(p,28),base=axis.panels(p,m.standing(),w);
  const read=parts=>Object.fromEntries(parts.map(v=>[v.name,lengths.dimensions(v)]));
  const original=read(base);
  for(const q of [m.standing(),poses[2],poses[13]]){
    const moving=axis.panels(p,q,w),copy=JSON.stringify(moving);
    const result=grid.evaluate(p,base,axis.vector(p,base),moving);
    const path=require('./band_settings').paths;
    const analytic=share.measure(path(base),path(moving));
    for(const k of ['sides','diagonal']){
      close(result[k].path,analytic[k+'Chord']);
      const d=lengths.offsets(base,moving,k),half=read(lengths.reference(base,d,.5));
      for(const [a,b] of lengths.pairs[k])for(let i=0;i<5;i++){
        close(half[a][i].path-original[a][i].path,d[a]*.5);
        close(half[a][i].path+half[b][i].path,original[a][i].path+original[b][i].path);
      }
      assert.deepEqual(half['L hip'],original['L hip']);
      assert.deepEqual(half['R hip'],original['R hip']);
      assert.throws(()=>lengths.reference(base,d,-.1));
      assert.throws(()=>lengths.reference(base,{}));
    }
    assert.equal(JSON.stringify(moving),copy);
    assert.deepEqual(read(base),original);
  }
});
