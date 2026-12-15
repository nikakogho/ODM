'use strict';
// Conservative per-surface bounds in the torso frame, including both front and rear.
const fs=require('node:fs'),assert=require('node:assert/strict'),front=require('./nine_front');
const model=require('../desk/rig-model'),bands=require('../desk/rig-bands'),curve=require('../desk/belt-curve');
const trial=require('./nine_boxes'),cargo=require('../desk/divided-boxes'),carried=require('../desk/carried');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');

function bounds(mesh,spine,scale){
  const {o,x,y,z}=spine,v=mesh.positions;
  let u=Infinity,w=Infinity,t=Infinity,U=-Infinity,W=-Infinity,T=-Infinity;
  for(let i=0;i<v.length;i+=3){
    const a=v[i]-o[0],b=v[i+1]-o[1],c=v[i+2]-o[2];
    const X=a*x[0]+b*x[1]+c*x[2],Y=a*y[0]+b*y[1]+c*y[2],Z=a*z[0]+b*z[1]+c*z[2];
    u=Math.min(u,X);U=Math.max(U,X);
    w=Math.min(w,Y);W=Math.max(W,Y);
    t=Math.min(t,Z);T=Math.max(T,Z);
  }
  assert.ok(Number.isFinite(u+w+t+U+W+T));
  return {mesh,lo:[u*scale,w*scale,t*scale],hi:[U*scale,W*scale,T*scale]};
}
function overlaps({lo,hi},item){
  return item.centre.every((c,i)=>lo[i]<=c+item.mm[i]/2+1e-5&&hi[i]>=c-item.mm[i]/2-1e-5);
}
function inspect(p,q,scene,layouts){
  const {spine}=model.shape(p,q);
  const parts=[...scene.body,...scene.panels,...scene.zones.filter(bands.primary)]
    .map((m,i)=>({...bounds(m,spine,p.stature/640),kind:i<scene.body.length?'body':'harness'}));
  return layouts.map(items=>{
    const row={body:[],harness:[]};
    for(const box of cargo.boxes(p,q,items)){
      for(const part of parts){
        if(overlaps(part,items[box.index])&&carried.crosses(box,part.mesh)){
          row[part.kind].push([box.index,part.mesh.name]);
        }
      }
    }
    return row;
  });
}
function run({id,n,frames,control}){
  const p=profiles.find(v=>v.id===id),w=curve.reference(p,n);
  const layouts=[0,30].map(extra=>front.layout(p,extra));
  const actions=control?[model.standing(),...poses]:frames;
  const hits=[];
  for(const [i,q] of actions.entries()){
    const scene=trial.drawing(p,q,n,w,.5);
    const rows=inspect(p,q,scene,layouts);
    if(control||i%32===0||i===actions.length-1){
      assert.deepEqual(rows,layouts.map(items=>trial.check(p,q,scene,items)));
    }
    if(rows.some(r=>r.body.length||r.harness.length))hits.push([i,...rows]);
  }
  return {count:actions.length,hits};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={bounds,overlaps,inspect,run};
