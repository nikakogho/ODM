'use strict';
// Measure virtual path ratios, independent of the choice of a size menu.
const fs=require('node:fs'),model=require('../desk/rig-model'),panels=require('../desk/rig-panels');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {height}=require('../project/belt-joint'),curve=require('../desk/belt-curve');
const {paths}=require('./band_settings'),{vertex}=require('../desk/waist-rims');
const middle=profiles.find(p=>p.id==='middle');
function lengths(p,q,weights,n){
  const scene=curve.build(p,q,weights,height,n);
  const sizes={path:{upper:[],lower:[]},edge:{upper:[],lower:[]}};
  for(const {family,path} of paths(scene.panels))sizes.path[family].push(path*p.stature/640);
  for(const part of scene.panels){
    const grid=Array.from({length:9},(_,j)=>Array.from({length:5},(_,i)=>vertex(part,j*5+i)));
    for(const {distance} of panels.lengths(grid))sizes.edge[part.family].push(distance*p.stature/640);
  }
  if(sizes.path.upper.length!==20||sizes.path.lower.length!==10||
     sizes.edge.upper.length!==560||sizes.edge.lower.length!==280)throw Error('Incomplete mesh');
  return sizes;
}
function envelope(sample,base){
  const out={};
  for(const m of ['path','edge']){
    out[m]=['upper','lower'].map(f=>{
      const ratios=sample[m][f].map((v,i)=>v/base[m][f][i]);
      const lo=Math.min(...ratios),hi=Math.max(...ratios);
      if(!(lo>0&&Number.isFinite(hi)))throw Error('Invalid ratio');
      return [lo,hi];
    });
  }
  return out;
}
function merge(rows){
  return Object.fromEntries(['path','edge'].map(m=>[m,[0,1].map(i=>[
    Math.min(...rows.map(r=>r[m][i][0])),Math.max(...rows.map(r=>r[m][i][1]))])]));
}
function baseline(n){
  return lengths(middle,model.standing(),curve.reference(middle,n),n);
}
function run(p,base,n=28){
  const weights=curve.reference(p,n);
  const measure=q=>envelope(lengths(p,q,weights,n),base);
  const moving=poses.map(measure);
  return {standing:measure(model.standing()),motion:merge(moving)};
}
if(require.main===module){
  const {tasks}=JSON.parse(fs.readFileSync(0,'utf8')),base=baseline(28);
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,base))));
}
module.exports={baseline,lengths,envelope,merge,run};
