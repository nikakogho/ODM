'use strict';
// Transfer the same observations to each balanced stance. Keep wall losses as events.
const assert=require('node:assert/strict'),fs=require('node:fs');
const {profiles}=require('../project/rig-profiles'),g=require('./guided_fit');
const {drawing}=require('./nine_lower'),{contacts,segments}=require('./nine_radii');
const {mix,len,sub}=require('../desk/rig-model');

function run({payload,routes,limit,control}){
  const {id,kg,groups,radius}=payload,profile=profiles.find(p=>p.id===id);
  const model=g.shape(profile,64);
  for(const {p} of model.groups.stand){
    p.centre=mix(p.lo,p.hi,.5);
    p.bound=Math.max(...p.points.map(q=>len(sub(q,p.centre))))+1e-5;
  }
  const tests=routes.map(({level,route})=>({level,f:route.trial.f,links:segments(route,radius)}));
  const results=groups.map(({label,rows})=>{
    const prior=control.results.find(x=>x.label===label),events=[];
    assert.equal(rows.length,prior.n);
    const expected=new Map(prior.events.map(e=>[4*e.index+e.mode,e]));
    for(const row of rows)for(let mode=0;mode<4;mode++){
      const items=drawing({...row,mode},profile,model),seen=[],margins=[];
      for(const {level,f,links} of tests){
        const rec=g.init(),wall=!!(g.inspect(items,f,[],[0,0,0],f.upper,rec)&64);
        margins.push({level,wallMm:f.wall,gap:rec.wall,part:rec.wallPart});
        const hits=contacts(items,links,limit);
        if(level===25){
          const e=expected.get(4*row.index+mode);
          assert.equal(wall,!!e?.wall);
          const kept=(e?.hits||[]).filter(h=>h.gap<=limit);
          assert.deepEqual(hits,kept.map(h=>({...h,landmarkMm:h.landmarkMm.map(v=>v>limit?null:v)})));
        }
        if(wall||hits.length)seen.push({level,wall,hits});
      }
      // In the torso frame, signed clearance equals plane offset minus
      // the farthest mesh vertex along the plane normal. Swap terms separately.
      const ref=margins.find(x=>x.level===25);
      const walls=margins.map(({level,wallMm,gap,part})=>{
        const delta=wallMm-ref.wallMm;
        return {level,gap,part,offsetOnly:ref.gap+delta,angleOnly:gap-delta};
      }).filter(w=>Math.min(w.gap,w.offsetOnly,w.angleOnly)<=0);
      if(seen.length||walls.length)events.push({index:row.index,mode,flag:!!row.flag,seen,walls});
    }
    return {label,n:rows.length,events};
  });
  return {shape:id,kg,results};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run};
