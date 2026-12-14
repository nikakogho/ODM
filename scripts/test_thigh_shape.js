'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {ratios,check,stance}=require('./thigh_shape');
const {controls}=require('./leg_conflicts');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),legs=require('../desk/leg-audit');
const view=require('../desk/thigh-view');
const study=require('../project/thigh-shape'),{profiles}=require('../project/rig-profiles');
const heavy=profiles.find(p=>p.id==='heavy');

test('symmetric angle perturbation changes only upper leg directions and keeps circumference',()=>{
  assert.deepEqual(stance(0),m.standing());
  for(const angle of [-2,0,2])for(const ratio of ratios){
    const q=stance(angle),g=m.shape(heavy,q,ratio);
    const unchanged=m.standing();
    for(const side of ['left','right']){
      assert.ok(Math.abs(m.len(q[side].upperLeg)-1)<1e-12);
      assert.ok(Math.abs(Math.acos(-q[side].upperLeg[1])-Math.atan(.09)-angle*Math.PI/180)<1e-12);
      unchanged[side].upperLeg=q[side].upperLeg;
    }
    assert.deepEqual(q,unchanged);
    assert.ok(Math.abs(g.d/g.r-ratio)<1e-12);
    // Independent polygon approximation to the specified section circumference.
    let perimeter=0;
    const point=i=>[g.r*Math.sin(i*Math.PI/2048),0,g.d*Math.cos(i*Math.PI/2048)];
    for(let i=0;i<4096;i++)perimeter+=m.len(m.sub(point(i+1),point(i)));
    assert.ok(Math.abs(perimeter*heavy.stature/640-heavy.thigh)<.001);
  }
});

test('fast band inspection agrees with full lower-band scenes',()=>{
  for(const p of profiles)for(const ratio of ratios){
    for(const q of [stance(-2),stance(0),stance(2),controls.rightStep]){
      const scene=b.shoulders(b.simulate(p,q,{...b.combined,ratio}),m.shape(p,q,ratio),-1);
      const {thighs,bands,left,right}=legs.inspect(scene);
      const row=check(p,q,ratio);
      assert.deepEqual([row.thighs,row.bands,row.left,row.right],[thighs,bands,!!left.length,!!right.length]);
    }
  }
});

test('standing close-up shows the same crossings and counts as the survey controls',()=>{
  for(const [key,angle] of [['closer',-2],['standing',0],['wider',2]])for(const r of ratios){
    const {sides,bands,thighs}=view.section(heavy,key,r);
    for(const k of ['band','thigh'])for(let i=0;i<sides[0][k].length;i++){
      const [x,y]=sides[0][k][i],[xx,yy]=sides[1][k][i];
      assert.ok(Math.abs(x+xx)<1e-8&&Math.abs(y-yy)<1e-8);
    }
    const checked=check(heavy,stance(angle),r);
    assert.deepEqual([bands,thighs],[checked.bands,checked.thighs]);
    const html=view.result(heavy,study,key,r);
    assert.doesNotMatch(html,/NaN|undefined/);
    assert.ok(html.includes(study.all[key][r].bands.toLocaleString('en-GB')+' had crossing bands'));
  }
  assert.match(view.result(heavy,study,'closer',1.2),/Bands cross, thighs stay apart/);
  assert.match(view.result(heavy,study,'standing',1),/Bands and thighs cross/);
});

test('paired changes and group totals reconcile without adding overlapping events',()=>{
  for(const group of [study.all,study.upper]){
    for(const key of ['standing','closer','wider','step','fineStep'])for(const ratio of ratios){
      const cell=group[key][ratio];
      const base=group[key.endsWith('Step')||key==='step'?'step':'standing']['1.2'];
      assert.equal(cell.bands,cell.both+cell.bandsOnly);
      for(const [kind,pair] of Object.entries(cell.vsDefault)){
        assert.equal(cell[kind],base[kind]-pair.cleared+pair.added);
        assert.ok(group[key].allShapes[kind]<=cell[kind]);
      }
    }
    for(const ratio of ratios)for(const [kind,pair] of Object.entries(group.refinement[ratio]))
      assert.equal(group.step[ratio][kind]+pair.added-pair.cleared,group.fineStep[ratio][kind]);
  }
  for(const k of ['standing','step'])for(const col of Object.keys(study.byMass[0][k])){
    assert.equal(study.all[k]['1.2'][col],study.byMass.reduce((n,r)=>n+r[k][col],0));
    assert.equal(study.upper[k]['1.2'][col],study.byMass.at(-1)[k][col]);
  }
  assert.equal(study.all.standing['1.2'].bandsOnly,228);
  assert.equal(study.all.standing.allShapes.bandsOnly,0);
  assert.equal(study.upper.standing['1.2'].bandsOnly,8);
});
