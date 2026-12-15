'use strict';
// Bracket the first and last contact along each lower span in model coordinates.
const fs=require('node:fs'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),hand=require('../desk/hand');
const {profiles}=require('../project/rig-profiles'),{shape}=require('./guided_fit');
const {paths}=require('./nine_elbow'),{arms}=require('./nine_ends');
const {turned,inspect}=require('./nine_grip_cases'),{prepare}=require('./nine_branch');
const {inside,winding}=require('./pull_occupancy'),{hit}=require('./waist_route');
const {sub,dot,mix}=m;
const labels=['bend','lower','lowerProjected'];

function first(p,a,b){
  if(inside(p,a)){
    assert.ok(Math.abs(Math.abs(winding(p,a))-1)<1e-6);
    return 0;
  }
  let lo=0,hi=1;
  for(let k=0;k<24;k++){
    const mid=(lo+hi)/2;
    if(hit(p.solid,a,mix(a,b,mid)))hi=mid;
    else lo=mid;
  }
  return hi;
}

function bounds(items,segments){
  const found=[];
  for(const {p,o,axes} of items){
    const local=q=>axes.map(x=>dot(x,sub(q,o)));
    for(const link of segments){
      const a=local(link.a),b=local(link.b);
      if(!hit(p.solid,a,b)&&!inside(p,a))continue;
      const start=first(p,a,b),end=1-first(p,b,a);
      assert.ok(start<=end+2e-7);
      found.push({part:p.name,side:link.side,path:link.name,start,end});
    }
  }
  return found;
}

function drawing(row,profile,model){
  const pose=row.mode>=2?hand.centered(row.pose,row.fore):row.pose;
  const base=arms(model,profile,pose);
  return row.mode%2?turned(profile,pose,base,row.rays):base;
}

function run({kg,shape:id,trials,rows,radius}){
  const profile=profiles.find(p=>p.id===id),model=shape(profile,64);
  const checks=trials.map(t=>prepare(t,radius));
  const links=trials.map(t=>paths(t,radius).filter(x=>labels.includes(x.name)));
  return {kg,shape:id,records:rows.map(row=>{
    const items=drawing(row,profile,model);
    const hits=links.map((segments,i)=>{
      assert.equal(inspect(items,checks[i]),row.values[i]);
      const details=bounds(items,segments);
      assert.equal(!!details.length,!!(row.values[i]&8));
      return details;
    });
    const {index,label,mode,flag}=row;
    return {index,label,mode,flag,hits};
  })};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={drawing,bounds,first,run};
