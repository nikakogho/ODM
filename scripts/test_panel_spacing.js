'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const path=require('node:path'),{createHash}=require('node:crypto');
const motion=require('./panel_motion'),study=require('./panel_spacing');
const spacing=require('../desk/panel-spacing'),model=require('../desk/rig-model');
const data=require('../project/panel-spacing'),previous=require('../project/panel-motion');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');

test('a straight column with displaced rows goes back to its standing fractions',()=>{
  const make=heights=>({panels:[{name:'example',family:'upper',positions:heights.flatMap(y=>
    [0,1,2,3,4].flatMap(x=>[x,y,0]))}]});
  const grid=[0,1,2,3,4,5,6,7,8],rest=spacing.reference(make(grid));
  const scene=make([0,.5,2,3,4,5,6,7,8]);
  assert.equal(spacing.shift(scene,rest,0),scene);
  assert.equal(spacing.shift(scene,rest,.5).panels[0].positions[16],.75);
  assert.deepEqual(spacing.shift(scene,rest,1).panels[0].positions,make(grid).panels[0].positions);
  assert.equal(scene.panels[0].positions[16],.5);
  assert.throws(()=>spacing.shift(scene,rest,1.5));
  assert.throws(()=>spacing.reference(make([0,0,...grid.slice(2)])));
});

test('endpoints and all unmoved pieces stay fixed on all 208 example drawings',()=>{
  for(const p of profiles){
    const neutral=motion.stages(p,model.standing()).final;
    const rest=spacing.reference(neutral);
    for(const q of poses){
      const original=motion.stages(p,q).final;
      const before=motion.columns(original);
      for(const amount of [.5,1]){
        const changed=spacing.shift(original,rest,amount);
        assert.equal(changed.zones,original.zones);
        assert.equal(changed.body,original.body);
        const after=motion.columns(changed);
        for(const [k,c] of after.entries()){
          assert.equal(c.chord,before[k].chord);
          assert.ok(c.path<=before[k].path+1e-8);
        }
        for(const [k,part] of changed.panels.entries()){
          const old=original.panels[k];
          if(part.family==='lower')assert.equal(part,old);
          for(const end of [0,120])assert.deepEqual(part.positions.slice(end,end+15),old.positions.slice(end,end+15));
        }
      }
    }
  }
});

test('source integrity and paired replay counts by build and clip',()=>{
  const hash=f=>createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',f))).digest('hex');
  assert.equal(hash('desk/panel-spacing.js'),data.spacingSha256);
  for(const [file,digest] of Object.entries(data.sources))assert.equal(hash(file),digest);
  study.verify(data.sampled,previous.sampled);
  for(const key of ['byBuild','byClip']){
    const groups=Object.values(data[key]);
    for(const [id,row] of Object.entries(data[key]))study.verify(row,previous[key][id]);
    for(const variant of Object.keys(study.variants)){
      const row=data.sampled[variant];
      assert.equal(row.bigger+row.smaller+row.same,8606);
      for(const field of ['bigger','smaller','same','newIssues'])
        assert.equal(row[field],groups.reduce((n,g)=>n+g[variant][field],0));
      for(const type of ['gear','harness']){
        const r=row[type];
        assert.equal(r.total,data.sampled.base[type].total+r.added-r.cleared);
        for(const k of ['total','added','cleared'])assert.equal(r[k],groups.reduce((n,g)=>n+g[variant][type][k],0));
      }
      assert.equal(Math.max(...groups.map(g=>g[variant].peak.worst)),row.peak.worst);
    }
  }
});
