'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const {compare}=require('./leg_drop');
const {profiles}=require('../project/rig-profiles');
const {controls}=require('./leg_conflicts');
const report=require('../project/leg-drop');
const heavy=profiles.find(p=>p.id==='heavy');

test('lowering moves each band, stripe and hip endpoint together along the posed thigh',()=>{
  const p=heavy,q=controls.rightStep;
  const base=b.simulate(p,q);
  assert.deepEqual(base,b.simulate(p,q,{drop:0}));
  assert.throws(()=>b.simulate(p,q,{drop:.75}),/Unknown thigh band/);
  for(const drop of [.25,.5]){
    const next=b.simulate(p,q,{drop});
    assert.deepEqual(next.body,base.body);
    for(const {side,thigh} of m.shape(p,q).sides){
      for(const name of ['thigh band','thigh accent','hip']){
        const pos=s=>[...s.panels,...s.zones].find(v=>v.name===side+' '+name).positions;
        const x=pos(base),y=pos(next);
        const end=name==='hip'?15:x.length;
        for(let i=0;i<end;i++)assert.ok(Math.abs(y[i]-x[i]+26*drop*thigh.y[i%3])<1e-9);
        if(name==='hip')assert.deepEqual(x.slice(-15),y.slice(-15));
      }
    }
    assert.deepEqual(next.panels.filter(v=>v.family==='upper'),base.panels.filter(v=>v.family==='upper'));
    const standing=b.simulate(p,m.standing(),{drop});
    for(const row of standing.scores)assert.ok(row.elongation<1e-7&&row.shortening<1e-7);
    const wrong=b.simulate(p,m.standing(),{drop},b.reference(p));
    assert.ok(wrong.scores.some(s=>s.name.endsWith(' hip')&&s.elongation>0));
  }
});

test('two viewer examples clear with either lower position',()=>{
  const [step,lean]=compare(heavy,[controls.rightStep,controls.forwardLean]);
  assert.ok(step.current.pelvis&&lean.current.opposite);
  for(const row of [step,lean])for(const v of [row.quarter,row.half]){
    assert.ok(!v.harness&&!v.gear);
  }
});

test('the gap grows on the tapered thigh even though band size stays constant',()=>{
  // Intersect the side and front mesh columns with the band centre plane.
  function gap(profile,drop){
    const g=m.shape(profile,m.standing()),basis=g.sides[0].thigh;
    const scene=m.figure(g,28,drop),height=m.bandCenter(drop);
    const at=(mesh,col,axis)=>{
      const pos=mesh.positions,rows=[];
      for(let i=3*col;i<pos.length;i+=3*28){
        const point=m.sub(pos.slice(i,i+3),basis.o);
        rows.push([m.dot(point,basis.y),m.dot(point,axis)]);
      }
      const j=rows.findIndex(([y])=>y>=height);
      const [y0,r0]=rows[j-1],[y1,r1]=rows[j];
      return r0+(r1-r0)*(height-y0)/(y1-y0);
    };
    const band=scene.zones.find(v=>v.name==='L thigh band'),leg=scene.body.find(v=>v.name==='L thigh');
    return [[7,basis.x],[0,basis.z]].map(([col,axis])=>at(band,col,axis)-at(leg,col,axis));
  }
  const span=drop=>{
    const changes=profiles.flatMap(p=>{
      const initial=gap(p,0);
      return gap(p,drop).map((v,k)=>100*(v/initial[k]-1));
    });
    return [Math.min(...changes),Math.max(...changes)].map(v=>Number(v.toFixed(1)));
  };
  assert.deepEqual(span(.25),[11.1,17]);
  assert.deepEqual(span(.5),[23.1,35.7]);
});

test('paired outcomes reconcile by clip and build',()=>{
  const all=report.sampled;
  assert.equal(all.n,8606);
  assert.equal(all.current.harness.total,1389);
  assert.equal(all.current.pelvis.total,312);
  assert.equal(all.current.opposite.total,298);
  for(const name of ['current','quarter','half']){
    for(const [key,v] of Object.entries(all[name])){
      if(!Object.hasOwn(v,'total'))continue;
      assert.equal(v.total,all.current[key].total+v.added-v.cleared);
      for(const group of [report.byBuild,report.byClip]){
        for(const field of ['added','cleared','total'])
          assert.equal(v[field],Object.values(group).reduce((n,r)=>n+r[name][key][field],0));
      }
    }
  }
});

test('new hip crossings are sensitive to forearm direction across ring densities',()=>{
  const cases=report.newHipChecks;
  assert.equal(cases.length,9);
  for(const r of cases){
    assert.equal(r.group,'arms-low');
    for(const mode of ['original','midpoint']){
      const v=r.checks[mode];
      assert.deepEqual(v[28],v[56]);
      assert.deepEqual(v[28],v[84]);
      assert.equal(v[28].current.hits.length,0);
      assert.equal(v[28].half.hits.length,mode==='original'?1:0);
      if(mode==='midpoint')assert.equal(v[28].quarter.hits.length,0);
    }
  }
  const list=cases.map(r=>r.checks.original[28]);
  assert.equal(list.filter(v=>v.quarter.hits.length).length,3);
  assert.equal(list.filter(v=>!v.current.harness&&v.half.harness).length,8);
  assert.deepEqual(list.map(v=>v.half.hits[0]).sort(),
    [...Array(7).fill('L hip / L hand'),'L hip / L thumb','R hip / R thumb']);
  assert.equal(cases.filter(r=>r.checks.midpoint[28].half.harness).length,1);
});
