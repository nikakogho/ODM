'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),blend=require('../desk/shoulder-blend');
const {variants}=require('../desk/head-shape'),{bodyAndStrips,grids}=require('./shoulder_front');
const {crossingFaces}=require('./rig_audit'),{yokes}=require('./shoulder_map');

function rings(part,n){
  const v=part.positions;
  return Array.from({length:v.length/(3*n)},(_,j)=>{
    const start=j*3*n;
    let perimeter=0;
    for(let i=0;i<n;i++){
      const a=start+3*i,b=start+3*((i+1)%n);
      if(v[a+1]!==v[start+1])throw Error('Tilted cross section');
      perimeter+=Math.hypot(v[a]-v[b],v[a+2]-v[b+2]);
    }
    // Each ring encloses the centre axis in the standing figure.
    if(v[start+2]<=0||v[start+3*n/2+2]>=0||v[start+3*n/4]<=0||v[start+9*n/4]>=0)
      throw Error('Centre axis outside ring');
    return {height:v[start+1],perimeter};
  });
}
function setup(task,n){
  const p={...task.profile,torso:task.vertical};
  const {scene,g}=bodyAndStrips(p,m.standing(),n);
  const forms=variants(scene,g,n,task);
  const strips=[1,0].map(amount=>yokes(scene).map(z=>blend.move(z,g,amount)));
  return {forms,g,strips};
}
function inspect(task,n){
  const {forms,g,strips}=setup(task,n),cache=new Map(),scale=640/task.profile.stature;
  function metrics(part){
    if(!cache.has(part)){
      const rows=rings(part,n);
      cache.set(part,{rows,order:rows.some((r,i)=>i>0&&r.height<=rows[i-1].height),
        hits:strips.map(group=>group.some(z=>crossingFaces(z,[part]).length>0))});
    }
    return cache.get(part);
  }
  const result={};
  for(const [key,{head,neck,trunk}] of Object.entries(forms)){
    const h=metrics(head),t=metrics(trunk),k=metrics(neck);
    const overlap=h.rows[0].height<t.rows.at(-1).height-1e-7;
    const crosses=overlap&&!!crossingFaces(head,[trunk]).length;
    const long=h.hits[0]||k.hits[0],short=h.hits[1]||k.hits[1];
    result[key]={perimeter:Math.max(...h.rows.map(r=>r.perimeter))/scale,
      crown:(h.rows.at(-1).height-g.h)/scale,overlap,crosses,hidden:overlap&&!crosses,
      order:h.order||k.order||t.order,neckOrder:k.order,neckGap:k.rows[0].height>=t.rows.at(-1).height,
      long,short,switch:long&&!short,longHead:h.hits[0],longNeck:k.hits[0],longTrunk:t.hits[0],
      shortTrunk:t.hits[1],any:long||t.hits[0],anyShort:short||t.hits[1]};
  }
  return result;
}
function run(task){return Object.fromEntries(grids.map(n=>[n,inspect(task,n)]))}
if(require.main===module)process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(run)));
module.exports={setup,inspect,rings,run};
