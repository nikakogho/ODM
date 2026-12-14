'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {build,stamp}=require('./lateral_vertices'),report=require('../project/lateral-report');
const view=require('../desk/divided-view'),crypto=require('node:crypto');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const m=require('../desk/rig-model');
test('folding x preserves either side and omits boundary vertices',()=>{
  const grid=Buffer.alloc(24),shape=[2,3,4];
  const mark=(x,y,z)=>stamp(grid,shape,1,x,y-150,z+100);
  mark(1.25,2.5,3.5);
  mark(-1.25,2.5,3.5);
  mark(-.25,.5,.5);
  mark(.999999,.5,.5);
  mark(.5,1,.5);
  mark(.5,.5,1.000001);
  mark(.5,.5,4.5);
  mark(-3.5,.5,.5);
  assert.deepEqual([...grid],[1,...Array(22).fill(0),1]);
});
test('both selection grids reproduce their source fingerprints',()=>{
  for(const key of Object.keys(report.profiles)){
    for(const n of [28,56]){
      const grid=build(profiles.find(p=>p.id===key),n,[m.standing(),...poses],1);
      assert.equal(crypto.createHash('sha256').update(grid).digest('hex'),report.profiles[key].maps[n+'-selection']);
    }
  }
});
test('dashboard compares upper equipment centre with 60 kg requirement',()=>{
  const s=report.profiles.short,g=s.checks.expanded;
  const html=view.lateral({'lateral-report':{frames:7910,front:g.frontKgMax,mass:g.kg,
    rearOffset:-g.z[1],limits:s.limits,excluded:s.excluded}});
  for(const v of ['7,910','4.8 kg','35.3 kg','13.0 cm','8.7 cm','inconclusive'])assert.ok(html.includes(v));
});
