'use strict';
// A common axis for every vertex in a given middle-profile panel. Never move the wearer.
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {height}=require('../project/belt-joint'),{vertex}=require('../desk/waist-rims');
const {lengths}=require('../desk/rig-panels'),{paths}=require('./band_settings');
const middle=profiles.find(v=>v.id==='middle');
const menus={original:[.1,1],half20:[.2,.5],quarter20:[.2,.25],quarter30:[.3,.25]};
function adjust(panel,k,axis){
  const a=vertex(panel,2),u=m.unit(m.sub(vertex(panel,42),a));
  const positions=[];
  for(let i=0;i<45;i++){
    const p=vertex(panel,i),d=m.sub(p,a),along=axis?m.mul(u,m.dot(u,d)):d;
    positions.push(...m.add(p,m.mul(along,k-1)));
  }
  return {...panel,positions};
}
function vector(p,parts){
  const path=paths(parts).map(v=>v.path*p.stature/640);
  const edge=parts.flatMap(part=>{
    const grid=Array.from({length:9},(_,j)=>Array.from({length:5},(_,i)=>vertex(part,j*5+i)));
    return lengths(grid).map(v=>v.distance*p.stature/640);
  });
  if(path.length!==30||edge.length!==840||![...path,...edge].every(v=>v>0&&Number.isFinite(v)))throw Error('Bad lengths');
  return {path,edge};
}
function panels(p,q,w,n=28){
  return curve.build(p,q,w,height,n).panels;
}
function references(n=28){
  const base=panels(middle,m.standing(),curve.reference(middle,n),n);
  const out={};
  for(const [name,[span,fraction]] of Object.entries(menus))for(const axis of [false,true]){
    out[name+(axis?'Axis':'Uniform')]=Array.from({length:9},(_,j)=>{
      const offset=(j-4)*span/4;
      return vector(middle,base.map(v=>adjust(v,1+offset*(v.family==='lower'?fraction:1),axis)));
    });
  }
  return out;
}
function extreme(samples,key){
  const low=samples[0][key].slice(),high=low.slice();
  for(const row of samples.slice(1))for(let i=0;i<low.length;i++){
    low[i]=Math.min(low[i],row[key][i]);high[i]=Math.max(high[i],row[key][i]);
  }
  return {low,high};
}
function peak({low,high},target){
  let best=0;
  for(let i=0;i<low.length;i++)best=Math.max(best,1-low[i]/target[i],high[i]/target[i]-1);
  return best*100;
}
function compare(standing,moving,targets){
  const result={};
  for(const key of ['path','edge']){
    const s=extreme([standing],key),v=extreme(moving,key);
    result[key]={standing:targets.map(t=>peak(s,t[key])),motion:targets.map(t=>peak(v,t[key]))};
  }
  return result;
}
function run(p,refs,n=28){
  const w=curve.reference(p,n),sample=q=>vector(p,panels(p,q,w,n));
  const standing=sample(m.standing()),moving=poses.map(sample);
  return Object.fromEntries(Object.entries(refs).map(([key,t])=>[key,compare(standing,moving,t)]));
}
if(require.main===module){
  const {tasks}=JSON.parse(fs.readFileSync(0,'utf8')),refs=references();
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,refs))));
}
module.exports={adjust,vector,panels,references,extreme,peak,compare,run};
