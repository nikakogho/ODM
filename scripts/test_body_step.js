const {test}=require('node:test');
const assert=require('node:assert/strict');
const motion=require('../desk/body-motion');
const {plan}=require('../project/body-motion.json');
const {profiles}=require('../project/body-sizes.json');
const data=require('../project/body-step.json');
const size=motion.proportions(profiles[0],profiles[0]);
const pose=motion.pose(plan,40);
test('repeat samples and preserve the independent forward control',()=>{
  assert.deepEqual(require('./body_step').generate(),data);
  const original=require('../project/body-panels.json').blend;
  for(const name of ['thighs','bands','opposite'])
    assert.equal(data.variants[0].counts[name],original[name]);
  for(const v of data.variants){
    assert.equal(v.samples,714);
    assert.equal(v.counts.own,0);
    for(const [i,row] of v.rows.entries()){
      assert.equal(row.profile,profiles[i].id);
      assert.equal(row.flags.length,102);
      assert.equal(row.flags[0],row.flags[100]);
      assert.equal(row.flags[0],data.variants[0].rows[i].flags[0]);
      assert.equal(row.flags[40],row.flags[80]);
    }
  }
});
test('only the raised leg moves sideways and its rigid lengths are preserved',()=>{
  const start=motion.step(pose,size,0);
  for(const angle of [10,-10]){
    const parts=motion.step(pose,size,angle);
    for(const [i,p] of parts.entries()){
      if(!/^R (upper leg|lower leg|foot|thigh zone|knee|lower accent)$/.test(p.name)){
        assert.deepEqual(p,start[i]);continue;
      }
      if(p.name==='R knee')assert.ok(angle*(p.positions[0]-start[i].positions[0])>0);
      const length=x=>Math.hypot(...x.slice(-3).map((a,i)=>a-x[i]));
      assert.ok(Math.abs(length(p.positions)-length(start[i].positions))<1e-9);
      for(let j=0;j<p.normals.length;j+=3)
        assert.ok(Math.abs(Math.hypot(...p.normals.slice(j,j+3))-1)<1e-9);
    }
  }
});
