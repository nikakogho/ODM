'use strict';
// Six vertical arrangements plus a continuous height exclusion using arm vertices.
const fs=require('node:fs'),assert=require('node:assert/strict');
const model=require('../desk/rig-model'),trial=require('./nine_boxes'),curve=require('../desk/belt-curve');
const front=require('./nine_front'),split=require('./nine_split');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');

function column(original,slot,bottom){
  const items=original.map(v=>({...v,centre:v.centre.slice(),mm:v.mm.slice()}));
  assert.equal(items[4].key,'power');
  assert.deepEqual(items[4].mm,[76.2,152.4,71.12]);
  items[4].mm=[152.4,76.2,71.12];
  const order=[7,8];
  order.splice(slot,0,4);
  let y=bottom;
  for(const i of order){
    const v=items[i];
    v.centre=[0,y+v.mm[1]/2,v.centre[2]];
    y+=v.mm[1]+3;
  }
  assert.ok(y-3<=428.4+1e-8);
  assert.deepEqual(trial.collisionPairs(items),[]);
  return items;
}
function layouts(p){
  const base=front.layout(p,0);
  const result={base};
  for(const h of [10,45])for(const [i,key] of ['bottom','middle','top'].entries()){
    result[key+h]=column(base,i,h);
  }
  return result;
}
function merge(spans){
  const result=[];
  for(const [a,b] of spans.sort((u,v)=>u[0]-v[0])){
    if(!result.length||a>result.at(-1)[1])result.push([a,b]);
    else result.at(-1)[1]=Math.max(result.at(-1)[1],b);
  }
  return result;
}
// One strictly interior point rules out an interval of heights for a filled cylinder.
// A point inside for every depth from 0 to 30 mm also rules out that entire shift.
function exclude(x,y,z,shift){
  if(z<shift+.1||z>54.9-.1||Math.abs(x)>=74.9)return null;
  const delta=Math.sqrt(74.9**2-x*x);
  const a=Math.max(85,y-delta),b=Math.min(353.4,y+delta);
  return a<b?[a,b]:null;
}
function collect(scene,p,q,plane,coverage){
  const s=model.shape(p,q).spine;
  for(const part of scene.body){
    if(!/ (arm|forearm|hand|thumb)$/.test(part.name))continue;
    for(let i=0;i<part.positions.length;i+=3){
      const point=model.mul(model.sub(part.positions.slice(i,i+3),s.o),p.stature/640);
      const z=model.dot(point,s.z)-plane;
      if(z<.1||z>54.8)continue;
      const x=model.dot(point,s.x),y=model.dot(point,s.y);
      for(const shift of [0,30]){
        const span=exclude(x,y,z,shift);
        if(span)coverage[shift].push(span);
      }
    }
  }
}
function run({id,n,frames,reference}){
  const p=profiles.find(v=>v.id===id),w=curve.reference(p,n);
  const variants=layouts(p),items=Object.values(variants);
  const b=variants.base[7],plane=b.centre[2]-b.mm[2]/2;
  for(const i of [7,8]){
    assert.deepEqual(variants.base[i].mm,[150,150,54.9]);
    assert.equal(variants.base[i].centre[2],b.centre[2]);
  }
  const coverage={0:[],30:[]},rows=[];
  const actions=reference?[model.standing(),...poses]:frames;
  for(const [i,q] of actions.entries()){
    const scene=trial.drawing(p,q,n,w,.5);
    const checks=split.inspect(p,q,scene,items);
    if(reference||i%32===0||i===actions.length-1){
      assert.deepEqual(checks,items.map(v=>trial.check(p,q,scene,v)));
    }
    if(!reference)collect(scene,p,q,plane,coverage);
    rows.push(checks);
  }
  return {variants,rows,spans:[merge(coverage[0]),merge(coverage[30])]};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={layouts,merge,exclude,run};
