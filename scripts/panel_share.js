'use strict';
// Idealized exchange of length targets. No surface, attachment or force changes.
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {panels}=require('./path_axis'),{paths}=require('./band_settings');
const {profiles}=require('../project/rig-profiles');
const families=['L front','L back','R front','R back'];
const plans={together:[[0,2,1,3]],sides:[[0,1],[2,3]],across:[[0,2],[1,3]],diagonal:[[0,3],[2,1]]};
function available(rows,e){
  let lo=-Infinity,hi=Infinity;
  for(const {a,b,side} of rows){
    const min=b/(1+e)-a,max=e>=1?Infinity:b/(1-e)-a;
    lo=Math.max(lo,side>0?min:-max);hi=Math.min(hi,side>0?max:-min);
  }
  return lo<=hi?[lo,hi]:null;
}
function error(rows,t){
  let peak=0;
  for(const {a,b,side} of rows){
    const target=a+side*t;
    if(!(target>0&&b>0))return Infinity;
    peak=Math.max(peak,Math.abs(b/target-1));
  }
  return 100*peak;
}
function best(rows){
  let lo=0,hi=error(rows,0)/100+1e-12;
  if(!Number.isFinite(hi))throw Error('Invalid lengths');
  for(let k=0;k<42;k++){
    const mid=(lo+hi)/2;
    if(available(rows,mid))hi=mid;else lo=mid;
  }
  const [a,b]=available(rows,hi),t=Math.max(a,Math.min(0,b));
  const score=error(rows,t);
  if(Math.abs(score-100*hi)>1e-7)throw Error('Interval mismatch');
  return score;
}
function measure(base,actual){
  const parts=families.map(name=>{
    const group=actual.map((p,i)=>({...p,original:base[i]})).filter(p=>p.panel===name);
    if(group.length!==5||group.some(p=>p.original.panel!==name||p.original.column!==p.column))throw Error('Panel order');
    return group.map(p=>({a:p.original.path,b:p.path,change:p.chord-p.original.chord}));
  });
  const out={fixed:error(parts.flat().map(p=>({...p,side:1})),0)};
  const hip=actual.map((p,i)=>p.family==='lower'?Math.abs(p.path/base[i].path-1)*100:0);
  out.hip=Math.max(...hip);
  for(const [name,groups] of Object.entries(plans)){
    const scores=groups.map(indices=>{
      const rows=indices.flatMap((j,k)=>parts[j].map(p=>({...p,side:k<indices.length/2?1:-1})));
      const t=rows.reduce((s,r)=>s+r.change*r.side,0)/rows.length;
      const estimate=error(rows,t);
      if(!Number.isFinite(estimate))throw Error('Nonpositive chord estimate');
      return {ideal:best(rows),estimate};
    });
    out[name]=Math.max(...scores.map(v=>v.ideal));
    out[name+'Chord']=Math.max(...scores.map(v=>v.estimate));
    if(out[name]>Math.min(out.fixed,out[name+'Chord'])+1e-7)throw Error('Infeasible bound');
  }
  if(out.sides>out.together+1e-7)throw Error('Independent values cannot do worse');
  return out;
}
function run(p,frames,n=28){
  const w=curve.reference(p,n),read=q=>paths(panels(p,q,w,n)),base=read(m.standing());
  return frames.map(([, ,cases])=>Object.fromEntries(Object.entries(cases).map(([key,q])=>[key,measure(base,read(q))])));
}
if(require.main===module){
  const {tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(id=>run(profiles.find(p=>p.id===id),frames))));
}
module.exports={available,error,best,measure,run};
