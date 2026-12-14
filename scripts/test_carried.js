const {test}=require('node:test');
const assert=require('node:assert/strict');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),c=require('../desk/carried');
const study=require('./carried_space'),motion=require('./carried_motion');
const data=require('../project/carried-space'),rise=require('../project/carried-motion');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const p=profiles[0],q=poses.find(q=>q.id==='right-step');
test('equipment volume stays fixed between orientations and the rear controls coincide at standing',()=>{
  const g=m.shape(p,m.standing()),same=['pelvis','trunk'].map(l=>c.boxes(g,l));
  assert.deepEqual(same[0],same[1]);
  assert.equal(study.divergence(g,1,10),0);
  assert.equal(c.boxes(g,'off').length,0);
  assert.throws(()=>c.boxes(g,'other'));
  for(const layout of ['pelvis','trunk','sides']){
    const boxes=c.boxes(m.shape(p,q),layout);
    assert.equal(boxes.length,2);
    for(const box of boxes){
      assert.deepEqual(box.half,same[0][0].half);
      const v=[3,-4,11];
      assert.ok(m.len(m.sub(c.local(box,c.world(box,v)),v))<1e-8);
      const meshes=c.meshes(box);
      for(const face of meshes){
        const n=m.normals(face).normals.slice(0,3);
        assert.ok(m.dot(n,m.sub(face.positions.slice(0,3),box.center))>0);
      }
    }
  }
});
test('solid clipping catches a contained sheet and triangles spanning the entire volume but excludes tangency',()=>{
  for(const layout of ['pelvis','trunk','sides']){
    const box=c.boxes(m.shape(p,q),layout)[0];
    const hit=points=>c.crosses(box,{indices:[0,1,2],positions:points.flatMap(v=>c.world(box,v))});
    assert.equal(hit([[0,0,0],[1,1,0],[1,0,1]]),true);
    assert.equal(hit([[-100,-100,0],[100,-100,0],[0,100,0]]),true);
    assert.equal(hit([[-100,-100,17],[100,-100,17],[0,100,17]]),false);
    assert.equal(hit([[70,0,0],[0,120,0],[120,70,0]]),false);
  }
});
test('imposed shift keeps the chest, leg ends and control untouched',()=>{
  const ref=b.reference(p),scene=b.simulate(p,q,{},ref);
  assert.equal(c.shifted(scene,ref,0),scene);
  const result=c.shifted(scene,ref,.25);
  for(const [i,panel] of result.panels.entries()){
    const before=scene.panels[i].positions;
    for(let j=0;j<before.length;j++){
      const row=Math.floor(j/15);
      const delta=j%3===1?9*(panel.family==='upper'?1-row/8:row/8):0;
      assert.ok(Math.abs(panel.positions[j]-before[j]-delta)<1e-8);
    }
  }
  assert.equal(result.body,scene.body);
  for(const [i,z] of result.zones.entries())if(!z.name.startsWith('Waist'))assert.equal(z,scene.zones[i]);
});
test('all sampled counts reconcile across recordings and builds',()=>{
  for(const l of ['pelvis','trunk','sides'])for(const split of [data.byProfile,data.byRecording]){
    for(const key of ['any','body','harness']){
      assert.equal(Object.values(split).reduce((n,x)=>n+x[l][key],0),data.sampled[l][key]);
    }
  }
  assert.equal(data.sampled.n,8606);
  assert.ok(data.sampled.divergence.p95>0);
  assert.equal(data.sampled.trunk.any,0);
  assert.equal(data.sampled.pelvis.any,17);
});
test('the rise has constant length in both frames and leaves the back control independent',()=>{
  const g=m.shape(p,q),ref=b.reference(p),scene=b.simulate(p,q,{},ref);
  const center=(s,layout,rise,dir)=>c.inspect(s,g,layout,1,10,rise,dir)[0].box.center;
  for(const dir of [m.Y,g.spine.y]){
    const shifted=c.shifted(scene,ref,.25,dir);
    for(const layout of ['pelvis','trunk','sides']){
      const moved=m.sub(center(shifted,layout,.25,dir),center(scene,layout,0,dir));
      assert.ok(m.len(m.sub(moved,m.mul(dir,layout==='trunk'?0:9)))<1e-8);
    }
  }
  assert.deepEqual(rise.pooled[0],rise.alongTorso[0]);
  assert.equal(rise.alongTorso[1].counts.any,19);
  assert.equal(rise.pooled[1].counts.any,135);
});
test('grouped simulations reproduce all scenarios',()=>{
  assert.deepEqual(study.pooled([m.standing()]),data.standing);
  assert.deepEqual(study.pooled(poses),data.pooled);
  assert.deepEqual(motion.report(),rise);
  assert.deepEqual(rise.knee,rise.standing);
  assert.equal(rise.pooled[0].counts.any,require('../project/rig-bands').pooled.inward.counts.any);
  for(const group of Object.values(rise))for(const r of group)for(const [k,v] of Object.entries(r.change)){
    assert.equal(group[0].counts[k]+v.added-v.lost,r.counts[k]);
  }
});
