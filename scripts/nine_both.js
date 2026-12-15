'use strict';
// Apply the same rule to every observation before reading either failure list.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles'),g=require('./guided_fit');
const {drawing}=require('./nine_lower'),{contacts,segments}=require('./nine_radii');
const {coords,solve}=require('./nine_targets'),{joints}=require('./nine_elbow');
const {mix,len,sub}=require('../desk/rig-model'),{distal}=require('../desk/hand');

function gap(items,f){
  const rec=g.init();
  g.inspect(items,f,[],[0,0,0],f.upper,rec);
  return rec.wall;
}

function run({payload,routes,limit}){
  const {id,kg,radius,groups}=payload,profile=profiles.find(p=>p.id===id),model=g.shape(profile,64);
  const earlier=routes.find(x=>x.level===25).route.trial.f;
  const full=routes.find(x=>x.level===100).route;
  const f=full.trial.f,from=coords(earlier),to=coords(f),links=segments(full,radius);
  const scale=profile.stature/640;
  for(const {p} of model.groups.stand){
    p.centre=mix(p.lo,p.hi,.5);
    p.bound=Math.max(...p.points.map(x=>len(sub(x,p.centre))))+1e-5;
  }
  const results=groups.map(({label,rows})=>{
    const events=[];
    let maxElbowMm=0;
    assert.equal(new Set(rows.map(x=>x.index)).size,rows.length);
    for(const row of rows)for(let mode=0;mode<4;mode++){
      const items=drawing({...row,mode},profile,model),moved=[],misses=[];
      for(const side of ['L','R']){
        const parts=items.filter(x=>x.p.name.startsWith(side));
        const result=solve(parts,scale,from,to);
        // Independently check the wrist distance using world coordinates.
        const {shoulder,wrist}=joints(parts,scale);
        const d=len(sub(from.world(wrist),to.world(shoulder)));
        const miss=Math.max(0,d-216*scale,8*scale-d);
        assert.ok(Math.abs(miss-(result.miss||0))<1e-7);
        if(!result.moved){
          misses.push({side,mm:miss,handMm:gap(parts.filter(x=>distal(x.p)),earlier)});
          continue;
        }
        maxElbowMm=Math.max(maxElbowMm,result.elbowMm);
        moved.push(...result.moved);
      }
      const key={index:row.index,mode,flag:!!row.flag};
      if(misses.length){
        events.push({...key,status:'range',misses});
        continue;
      }
      assert.equal(moved.length,items.length);
      const wall=gap(moved,f);
      if(wall<=0){
        events.push({...key,status:'wall',wall});
        continue;
      }
      const hits=contacts(moved,links,limit);
      if(hits.length)events.push({...key,status:'support',hits});
    }
    return {label,n:rows.length,maxElbowMm,events};
  });
  return {kg,shape:id,results};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run};
