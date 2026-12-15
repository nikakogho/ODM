'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const study=require('./chest_entry'),prior=require('./chest_rim'),model=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles'),curve=require('../desk/belt-curve');
const {vector}=require('./path_axis'),{inspect}=require('./relax_panels'),{targets}=require('./shoulder_map');
const rim=require('../desk/chest-rim'),waist=require('../desk/waist-rims');

test('single-frame controls match the earlier join and separate triangle checks',()=>{
  const q=model.standing();
  for(const p of [profiles[0],profiles.at(-1)]){
    const weights=curve.reference(p,28);
    const tilt=.217;
    const motion={...q,torsoRight:[1,0,0],torsoUp:[0,Math.cos(tilt),Math.sin(tilt)]};
    const observed=study.measure(p,[[[q.torsoRight,q.torsoUp]],[[motion.torsoRight,motion.torsoUp]]]);
    const base=prior.scenes(p,q,28,weights),current=prior.scenes(p,motion,28,weights);
    for(const [k,v] of Object.entries({original:'original',resampled:'remesh',direct:'direct'})){
      const result=observed.moving[1][k];
      assert.equal(observed.moving[0][k].peak,0);
      const lengths=scene=>vector(p,scene.panels.filter(part=>part.family==='upper')
        .concat(scene.panels.filter(part=>part.family==='lower'))).edge.slice(0,560);
      const a=lengths(base[v]),b=lengths(current[v]);
      assert.ok(Math.abs(result.peak-100*Math.max(...a.map((x,i)=>Math.abs(b[i]/x-1))))<1e-9);
      const ref=lengths(base.original);
      assert.ok(Math.abs(result.commonPeak-100*Math.max(...a.map((x,i)=>Math.abs(b[i]-x)/ref[i])))<1e-9);
      assert.ok(Math.abs(result.peakMm-Math.max(...a.map((x,i)=>Math.abs(b[i]-x))))<1e-9);
      const chest=rim.chest(current[v]),belt=waist.waist(current[v]);
      const {hits,ends}=inspect(current[v],[],targets([chest,belt]));
      const flagged=(rows,name)=>Number(rows.some(x=>x.endsWith(' / '+name)));
      assert.equal(result.beyond,flagged(hits,chest.name));
      assert.equal(result.chest,flagged(hits.concat(ends),chest.name));
      assert.equal(result.belt,flagged(hits,belt.name));
    }
  }
});
