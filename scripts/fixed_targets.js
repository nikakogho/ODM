'use strict';
// Independent fixed target lengths give an optimistic bound, even without a realizable mesh.
const fs=require('node:fs'),model=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {height}=require('../project/belt-joint'),{profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses'),source=require('./path_menu');
const panels=require('../desk/rig-panels'),{vertex}=require('../desk/waist-rims');
const labels={upper:['L front','L back','R front','R back'],lower:['L hip','R hip']};
const names=['stand',...poses.map(p=>p.id)];
function topology(){
  const p=profiles.find(v=>v.id==='middle');
  const sample=curve.build(p,model.standing(),curve.reference(p,28),height,28);
  const edges=sample.panels.map(part=>{
    const grid=Array.from({length:9},(_,j)=>Array.from({length:5},(_,i)=>vertex(part,j*5+i)));
    return panels.lengths(grid).map(({i,j})=>[i/3,j/3]);
  });
  for(const f of Object.keys(labels)){
    if(sample.panels.filter(v=>v.family===f).map(v=>v.name).join()!==labels[f].join())throw Error('Changed order');
  }
  if(edges[0].length!==140||!edges.every(v=>JSON.stringify(v)===JSON.stringify(edges[0])))throw Error('Changed mesh');
  return edges[0];
}
const edges=topology();
function minimum(rows,ref,group){
  let best={error:-1};
  for(let start=0;start<ref.length;start+=group){
    let lo=Infinity,hi=-Infinity,short,long;
    for(let i=start;i<start+group;i++)for(let j=0;j<rows.length;j++){
      const x=rows[j][i]/ref[i];
      if(x<lo){lo=x;short=j}
      if(x>hi){hi=x;long=j}
    }
    const error=100*(hi-lo)/(hi+lo);
    if(!Number.isFinite(error)||!(lo>0))throw Error('Invalid length');
    if(error>best.error)best={error,start,short,long};
  }
  return best;
}
function study(values,ref,f,metric){
  const rows=values.map(v=>v[metric][f]),base=ref[metric][f],width=metric==='edge'?140:5;
  const family=minimum(rows,base,base.length),panel=minimum(rows,base,width),local=minimum(rows,base,1);
  const noTurns=minimum(rows.filter((_,i)=>!names[i].endsWith('-turn')),base,1);
  const column=local.start%width;
  return {family:family.error,panel:panel.error,local:local.error,noTurns:noTurns.error,
    name:labels[f][Math.floor(local.start/width)],location:metric==='edge'?edges[column]:[column],
    short:names[local.short],long:names[local.long]};
}
function run(p,base){
  const weights=curve.reference(p,28);
  const values=[model.standing(),...poses].map(q=>source.lengths(p,q,weights,28));
  return Object.fromEntries(['edge','path'].map(m=>[m,Object.fromEntries(
    Object.keys(labels).map(f=>[f,study(values,base,f,m)]))]));
}
if(require.main===module){
  const {tasks}=JSON.parse(fs.readFileSync(0,'utf8')),base=source.baseline(28);
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,base))));
}
module.exports={minimum,run,edges};
