'use strict';
// Separate direct intersections from the direction of a panel near each boundary.
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {poses}=require('../project/rig-poses'),{scenes}=require('./chest_rim');
const {vertex,waist}=require('../desk/waist-rims'),{chest}=require('../desk/chest-rim');
const {crossingFaces}=require('./rig_audit');
const step=poses.find(q=>q.id==='right-step');
const eps=1e-7;
function directions(panel,g){
  const out={low:[],high:[],first:[],last:[]};
  for(let i=0;i<5;i++){
    const points=Array.from({length:9},(_,j)=>vertex(panel,j*5+i));
    const delta=(a,b)=>m.sub(points[b],points[a]);
    const scores={low:m.dot(delta(0,8),m.Y),high:m.dot(delta(0,8),g.spine.y),
      first:m.dot(delta(0,1),m.Y),last:m.dot(delta(7,8),g.spine.y)};
    for(const [key,v] of Object.entries(scores)){
      if(!Number.isFinite(v))throw Error('Invalid projection');
      if(v<=eps)out[key].push(i);
    }
  }
  return out;
}
function inspect(scene,g){
  const belt=waist(scene),band=chest(scene);
  const out={bands:crossingFaces(belt,[band]).length>0,waist:[],chest:[],deep:[],low:[],high:[],first:[],last:[]};
  for(const p of scene.panels.filter(p=>p.family==='upper')){
    if(crossingFaces(p,[belt]).length)out.waist.push(p.name);
    const hits=crossingFaces(p,[band]);
    if(hits.length)out.chest.push(p.name);
    if(hits.some(j=>j<56))out.deep.push(p.name);
    for(const [k,v] of Object.entries(directions(p,g)))if(v.length)out[k].push(p.name);
  }
  return out;
}
function run(p,n){
  const g=m.shape(p,step),variants=scenes(p,step,n,curve.reference(p,n));
  return Object.fromEntries(Object.entries(variants).map(([k,s])=>[k,inspect(s,g)]));
}
if(require.main===module){
  const {tasks,n}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(t=>run(t,n))));
}
module.exports={step,directions,inspect,run};
