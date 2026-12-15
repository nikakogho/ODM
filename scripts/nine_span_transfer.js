'use strict';
const fs=require('node:fs'),{profiles}=require('../project/rig-profiles');
const {shape,inspect,init}=require('./guided_fit'), {drawing}=require('./nine_lower');
const {segments,contacts}=require('./nine_radii'), {solve,coords}=require('./nine_targets');
const {mul,mix,sub,add,len}=require('../desk/rig-model');
const {row,routes}=JSON.parse(fs.readFileSync(0,'utf8'));
const profile=profiles.find(p=>p.id==='short');

// The earlier 2D comparison put the joint at x=0. Preserve lateral translation here.
function located(f){
  const base=coords(f),shift=[f.lateralMm,0,0];
  return {basis:base.basis,world:x=>add(base.world(x),shift),local:x=>base.local(sub(x,shift))};
}

function run(mesh){
  const model=shape(profile,mesh),from=located(routes[0].trial.f);
  for(const {p} of model.groups.stand){
    p.centre=mix(p.lo,p.hi,.5);
    p.bound=Math.max(...p.points.map(q=>len(sub(q,p.centre))))+1e-5;
  }
  const drawings=[0,1,2,3].map(mode=>drawing({...row,mode},profile,model));
  return routes.map(route=>{
    const f=route.trial.f,to=located(f),links=segments(route,5.5);
    function evaluate(parts){
      const rec=init();
      inspect(parts,f,[],[0,0,0],f.upper,rec);
      const hits=contacts(parts,links,10);
      return {wallGapMm:rec.wall,wallPart:rec.wallPart,hits};
    }
    return drawings.map(items=>{
      const misses={},moved=[];
      for(const side of ['L','R']){
        const answer=solve(items.filter(x=>x.p.name.startsWith(side)),profile.stature/640,from,to);
        if(answer.moved)moved.push(...answer.moved);
        else misses[side]=answer.miss;
      }
      return {torso:evaluate(items),wristMissMm:misses,
              held:Object.keys(misses).length?null:evaluate(moved)};
    });
  });
}
process.stdout.write(JSON.stringify({64:run(64),128:run(128)}));
