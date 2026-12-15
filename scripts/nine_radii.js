'use strict';
// Screen uniform virtual offsets along the rebalanced routes, in model mm.
const fs=require('node:fs'),assert=require('node:assert/strict');
const {profiles}=require('../project/rig-profiles'),g=require('./guided_fit');
const {drawing}=require('./nine_lower'),{paths}=require('./nine_elbow');
const {hit}=require('./waist_route'),{inside,signed}=require('./pull_occupancy'),{near}=require('./arm_gaps');
const {add,sub,dot,mul,mix,clamp,len}=require('../desk/rig-model');
const axis=(q,M)=>M.map(u=>dot(u,q));

function segments({trial,low,high},radius){
  const out=paths(trial,radius).filter(x=>['under','outer','rise','line'].includes(x.name))
    .map(x=>({...x,bit:x.name==='line'?32:16,end:'shared'}));
  const put=([a,b],name,j,bit,end)=>out.push({name,side:j?'R':'L',bit,end,
    a:axis(a,trial.f.upper),b:axis(b,trial.f.upper)});
  for(let j=0;j<2;j++){
    put(low[3*j],'approach',j,8,'shared');
    put(low[3*j+1],'return',j,8,'shared');
    for(const [i,end] of ['fixed','projected'].entries()){
      put(low[i?6+j:3*j+2],'lowerTip',j,8,end);
      put(high[i*4+j*2],'upperStart',j,4,end);
      put(high[i*4+j*2+1],'upperTip',j,4,end);
    }
  }
  assert.equal(out.length,24);
  return out.map(x=>{
    const v=sub(x.b,x.a),sq=dot(v,v);
    assert.ok(sq>1);
    return {...x,v,sq};
  });
}

function contacts(items,links,max){
  const minima=new Map();
  for(const {o,axes,p} of items){
    const centre=axes.reduce((q,u,i)=>add(q,mul(u,p.centre[i])),o);
    for(const [i,{a,b,v,sq,radius}] of links.entries()){
      const limit=radius||max,t=clamp(dot(v,sub(centre,a))/sq);
      const diff=sub(centre,add(a,mul(v,t)));
      if(dot(diff,diff)>(p.bound+limit)**2)continue;
      const x=axis(sub(a,o),axes),y=axis(sub(b,o),axes);
      const gap=hit(p.solid,x,y)||inside(p,x)?0:near(p.solid,x,y,limit+1);
      if(gap<=limit&&gap<(minima.get(i)?.gap??Infinity))minima.set(i,{i,gap,part:p.name});
    }
  }
  // Check both ends against every part. An occupied endpoint survives
  // any rerouting between the same endpoints. Include the upper junction
  // embedded in the last lower span as a third landmark.
  for(const h of minima.values()){
    const link=links[h.i],points=[link.a,link.b];
    if(link.name==='lowerTip')points.push(mix(link.a,link.b,.9));
    h.landmarkMm=points.map(q=>{
      const gap=Math.min(...items.map(({o,axes,p})=>signed(p,axis(sub(q,o),axes),max+1)));
      assert.ok(Math.max(0,gap)+1e-6>=h.gap);
      return gap<=max?gap:null;
    });
  }
  return [...minima.values()];
}

function run({payload,route,mesh,baseline,max}){
  const {kg,id,radius,groups}=payload,f=route.trial.f;
  const profile=profiles.find(p=>p.id===id);
  assert.equal(route.trial.branch,1.9);
  const model=g.shape(profile,mesh),links=segments(route,radius);
  for(const {p} of model.groups.stand){
    p.centre=mix(p.lo,p.hi,.5);
    p.bound=Math.max(...p.points.map(q=>len(sub(q,p.centre))))+1e-5;
  }
  const results=groups.map(({label,rows})=>{
    const prior=baseline.results.find(x=>x.label===label),events=[],problems=[];
    assert.equal(prior.n,rows.length);
    for(const row of rows)for(let mode=0;mode<4;mode++){
      const items=drawing({...row,mode},profile,model),rec=g.init();
      const wall=!!(g.inspect(items,f,[],[0,0,0],f.upper,rec)&64);
      const hits=contacts(items,links,max);
      const code=wall?-1:hits.reduce((a,h)=>a|(h.gap<=(links[h.i].radius||0)?links[h.i].bit:0),0);
      if(code)problems.push({mode,index:row.index,code});
      if(wall||hits.length)events.push({mode,index:row.index,flag:!!row.flag,wall,hits});
    }
    if(mesh===64)assert.deepEqual(problems,prior.problems);
    return {label,n:rows.length,events};
  });
  return {kg,shape:id,mesh,results,links:links.map(({name,side,bit,end})=>({name,side,bit,end}))};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run,segments,contacts};
