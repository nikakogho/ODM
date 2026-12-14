'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const m=require('../desk/rig-model'),rims=require('../desk/waist-rims');
const study=require('./waist_rims'),edges=require('./rim_edges');
const grid=require('./rim_grid'),grids=require('../project/rim-grid');
const data=require('../project/waist-rims'),comparison=require('../project/rim-edges');
const original=require('../project/waist-ring'),prior=require('../project/panel-spacing');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
test('all thirty panel points share contiguous boundary edges, other ends stay fixed',()=>{
  for(const p of profiles)for(const q of [m.standing(),poses[2],poses[6]]){
    const scenes=study.scenes(p,q);
    for(const key of ['direct','taper']){
      const scene=scenes[key],belt=rims.waist(scene),n=belt.positions.length/12;
      assert.equal(rims.check(scene),0);
      const ids=scene.matches.flat();
      assert.equal(new Set(ids).size,30);
      for(const [k,part] of scene.panels.entries()){
        const match=scene.matches[k],near=rims.atBelt(part),far=40-near;
        for(const [i,id] of match.entries()){
          assert.equal(Math.floor(id/n),near===0?3:0);
          if(i){
            const prev=match[i-1];
            assert.equal(Math.abs(id-prev),1);
            const adjacent=belt.indices.filter((v,a,t)=>a%3===0&&[id,prev].every(x=>t.slice(a,a+3).includes(x)));
            assert.equal(adjacent.length,1);
          }
          assert.deepEqual(rims.vertex(part,far+i),rims.vertex(scenes.base.panels[k],far+i));
        }
      }
    }
  }
});
test('a drifted panel fails the alignment check',()=>{
  const scene=study.scenes(profiles[0],m.standing()).direct;
  scene.panels[0].positions[0]+=.01;
  assert.throws(()=>rims.check(scene),/Unmatched/);
});
test('recompute every grouped pose, including the two controls',()=>{
  assert.deepEqual(study.viewer(),data.viewer);
  assert.deepEqual(edges.viewer(),comparison.viewer);
  for(const k of ['taper','direct','spaced']){
    for(const stage of ['standing','moving']){
      const result=data.viewer[stage][k];
      assert.equal(result.upper.total+result.hip.total,0);
      assert.equal(result.gear.added+result.issues.added+result.detail.added,0);
    }
  }
});
test('refinement keeps the two discordant cases and checks the full sample separately',()=>{
  grid.verify(grids.sampled,data.sampled);
  assert.equal(grids.differences.length,2);
  for(const row of grids.differences){
    assert.equal(row.profile,'hip-broad');
    assert.equal(row.checks.length,16);
    assert.notEqual(row.original,row.next);
    for(const c of row.checks.filter(c=>c.grid===c.bodyCount&&c.grid>=56))
      assert.deepEqual(c.original,c.next);
  }
  for(const scope of ['byBuild','byClip'])for(const level of [28,56,112]){
    const rows=Object.values(grids[scope]).map(r=>r.comparison[level]);
    const total=grids.sampled.comparison[level];
    for(const k of ['original','next','added','cleared','panelCrossings'])
      assert.equal(rows.reduce((n,r)=>n+r[k],0),total[k]);
    assert.equal(total.original+total.added-total.cleared,total.next);
  }
});
test('replay totals, paired controls and hashes agree across both groupings',()=>{
  for(const report of [data,comparison,grids])for(const [file,hash] of Object.entries(report.sources))
    assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),hash);
  study.verify(data.sampled,original.sampled);
  edges.verify(comparison.sampled,prior.sampled,data.sampled);
  assert.equal(data.sampled.n,8606);
  for(const scope of ['byClip','byBuild']){
    const rows=Object.values(data[scope]),samples=Object.values(comparison[scope]);
    for(const [id,row] of Object.entries(data[scope])){
      study.verify(row,original[scope][id]);
      edges.verify(comparison[scope][id],prior[scope][id],row);
    }
    for(const k of study.keys)for(const flag of [...study.flags,'detail']){
      const target=data.sampled[k][flag];
      for(const field of ['total','added','cleared','vsShared'])
        assert.equal(rows.reduce((n,r)=>n+r[k][flag][field],0),target[field]);
      for(const name of Object.keys(target.names))
        assert.equal(rows.reduce((n,r)=>n+(r[k][flag].names[name]||0),0),target.names[name]);
    }
    for(const k of edges.choices){
      const r=comparison.sampled[k];
      assert.equal(r.higher+r.lower+r.same,8606);
      for(const name of ['higher','lower','same'])
        assert.equal(samples.reduce((n,p)=>n+p[k][name],0),r[name]);
      assert.equal(Math.abs(r.worst.edge.change),r.peak.worst);
    }
  }
});
