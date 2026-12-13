const {test}=require('node:test');
const assert=require('node:assert/strict');
const m=require('../desk/body-motion');
const {profiles}=require('../project/body-sizes.json');
const data=require('../project/body-motion.json');
const {plan,ratios,challenge}=data;
const size=m.proportions(profiles[0],profiles[0]);
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,[a,b].join(' vs '));
test('all archived marker scores and priority checks reproduce',()=>{
  assert.deepEqual(require('./body_motion').generate(),data);
  assert.equal(data.summary.sequence.scores.linked.beatsBoth,7);
  assert.equal(data.summary.challenge.scores.fit2.beatsBoth,5);
  assert.deepEqual(data.summary.sequence.sensitivity.map(x=>x.rank[0][0]),['fit0.5','fit','fit2']);
});
test('the synthetic path is closed and uses every specified pose',()=>{
  plan.poses_deg.forEach((p,i)=>assert.deepEqual(m.pose(plan,i*20),p));
  for(const frame of [-1,101,NaN])assert.throws(()=>m.pose(plan,frame));
  for(const p of profiles){
    const s=m.proportions(p,profiles[0]);
    close(s.height,644);
    for(const key of Object.keys(m.layouts)){
      for(const r of m.evaluate(m.pose(plan,0),s,key,ratios)){
        close(r.body,0);close(r.edge,0);
      }
    }
  }
});
test('half the translation is automatic under equal group weights',()=>{
  const a=[[2,7],[16,10],[10,5]],still=m.turn(0),shift={...still,u:40};
  for(const group of [a,a.concat(a)]){
    const t=m.register([[group,shift,1],[a,still,1]]);
    close(t.u,20);close(t.v,0);close(t.c,1);close(t.s,0);
  }
});
test('planar registration recovers a known movement and joint hierarchy preserves pivots',()=>{
  const a=[[4,12],[1,3],[9,5]],t=m.turn(-1.1,17,34),b=m.turn(.67,-6,25);
  close(m.error(a,m.register([[a,t,1]]),t),0);
  close(m.error([[-6,25]],m.chain(t,b),t),0);
  for(const pt of a)m.move(m.chain(t,b),pt).forEach((x,i)=>close(x,m.move(t,m.move(b,pt))[i]));
});
test('opposite steps exchange sides and preserve independent controls',()=>{
  for(const id of Object.keys(m.layouts)){
    const one=m.evaluate(m.pose(plan,40),size,id,ratios);
    const two=m.evaluate(m.pose(plan,80),size,id,ratios);
    for(const k of ['body','edge']){
      close(one[2][k],two[1][k]);close(one[1][k],0);close(two[2][k],0);
    }
    if(id==='fixed')close(one[2].edge,0);
    if(id==='free')close(one[2].body,0);
  }
});
test('sagittal motions preserve rigid segment lengths, move both hands and feet and keep finite normals',()=>{
  const build=p=>m.scene(p,size,m.evaluate(p,size,'free',ratios),'straight');
  const start=build(m.pose(plan,0)),moved=build(challenge);
  for(const [j,part] of moved.entries()){
    assert.ok(part.positions.every(Number.isFinite));
    assert.ok(part.normals.every(Number.isFinite));
    if(part.name==='Body')continue;
    const distance=x=>Math.hypot(...x.slice(0,3).map((v,i)=>v-x[x.length-3+i]));
    close(distance(part.positions),distance(start[j].positions));
    if(/hand|foot/.test(part.name))assert.notDeepEqual(part.positions,start[j].positions);
  }
});
test('corrected independent bands clear own regions but retain opposing overlaps and large deformation',()=>{
  const saved=require('../project/body-panels.json');
  assert.deepEqual(require('./body_panels').generate(),saved);
  assert.equal(saved.straight.free.any,0);
  assert.equal(saved.straight.linked.any,34);
  assert.equal(saved.blend.samples,714);
  assert.equal(saved.blend.targetCrossings,0);
  assert.equal(saved.blend.opposite,245);
  assert.ok(saved.blend.rows.some(r=>r.extremes['pelvis zone'].min<.25));
});
