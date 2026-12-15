'use strict';
// Unoccupied drawing screens. All stored box coordinates are in torso-local mm.
const fs=require('node:fs'),m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const cargo=require('../desk/divided-boxes'),carried=require('../desk/carried'),curve=require('../desk/belt-curve');
const thigh=require('./thigh_choice'),chest=require('./chest_turn'),legacy=require('./divided_replay');
const {standing}=require('../desk/thigh-choice'),{poses}=require('../project/rig-poses');
const inventory=require('../project/box-audit'),{profiles}=require('../project/rig-profiles');
const earlier=require('../project/packed-layout').cases.find(c=>c.name==='refined').items;
const actions=[m.standing(),...poses];

function collisionPairs(items){
  const pairs=[];
  for(const [i,a] of items.entries())for(const b of items.slice(i+1)){
    if(a.mm.every((v,k)=>Math.abs(a.centre[k]-b.centre[k])*2<v+b.mm[k]-1e-7))pairs.push([a.index,b.index]);
  }
  return pairs;
}
function layout(mode){
  const items=[],gap=3,base=10;
  function add(key,x,y,z,order){
    const dims=inventory.boxes[key].mm,mm=order.map(k=>dims[k]);
    if(new Set(order).size!==3||!mm.every(v=>v>0))throw Error('Invalid axis choice');
    items.push({key,index:items.length,mm,centre:[x,base+y+mm[1]/2,-z-mm[2]/2]});
  }
  function pair(key,x,y,z,order=[0,1,2]){
    for(const sign of [-1,1])add(key,x*sign,y,z,order);
  }
  const d=inventory.boxes.drive.mm[0],b=inventory.boxes.brake.mm[0];
  const [,w,h]=inventory.boxes.power.mm;
  const [,l]=inventory.boxes.limiter.mm;
  const e=inventory.boxes.controller.mm[1];
  if(mode==='flat'){
    pair('limiter',(l+gap)/2,0,0,[1,2,0]);
    for(const sign of [-1,1])add(sign<0?'controller':'other',sign*(l+1.5*gap+e/2),0,0,[1,2,0]);
    add('power',0,l+gap,0,[1,2,0]);
    pair('drive',(w+d)/2+gap,l+gap,0);
    pair('brake',(b+gap)/2,l+h+2*gap,0);
  }else if(mode==='stack'){
    pair('brake',(b+gap)/2,0,0);
    pair('drive',(d+gap)/2,b+gap,0);
    add('power',0,b+d+2*gap,0,[2,1,0]);
    pair('limiter',(b+gap)/2,0,inventory.boxes.brake.mm[2]+gap,[1,2,0]);
    for(const sign of [-1,1])add(sign<0?'controller':'other',sign*(d+gap)/2,b+gap,
      inventory.boxes.drive.mm[2]+gap,[1,2,0]);
  }else throw Error('Unknown layout');
  for(const [key,box] of Object.entries(inventory.boxes)){
    if(items.filter(x=>x.key===key).length!==box.quantity)throw Error('Changed inventory');
  }
  return items;
}
function place(items,plane){
  return items.map(v=>({...v,centre:[v.centre[0],v.centre[1],v.centre[2]-plane]}));
}
function drawing(p,q,n,w,drop){
  const {g,current}=thigh.scene(p,q,n,w,drop);
  return chest.pair(current,g).direct;
}
function surfaces(scene){
  return {body:scene.body,harness:[...scene.panels,...scene.zones.filter(bands.primary)]};
}
function setting(p){
  const scene=drawing(p,actions[0],28,curve.reference(p,28),.5);
  const parts=Object.values(surfaces(scene)).flat();
  const extent=Math.max(...parts.map(v=>-Math.min(...v.positions.filter((x,i)=>i%3===2))))*p.stature/640;
  return Math.ceil((extent+2)/5)*5;
}
function check(p,q,scene,items){
  const parts=surfaces(scene),result={body:[],harness:[]};
  for(const b of cargo.boxes(p,q,items)){
    const item=items[b.index];
    if(b.half.some((v,k)=>Math.abs(2*v*p.stature/640-item.mm[k])>1e-7))throw Error('Scaled box');
    for(const [kind,meshes] of Object.entries(parts))for(const v of meshes){
      if(carried.crosses(b,v))result[kind].push([b.index,v.name]);
    }
  }
  return result;
}
function recover(p,n){
  const hits=legacy.run(p,actions,n,[earlier],true).map(r=>r[0]);
  return {profile:p.id,mesh:n,count:hits.filter(r=>r.length).length,standing:hits[0],
    boxes:[...new Set(hits.flat().map(v=>v[0]))].sort((a,b)=>a-b)};
}
function screen(p,n,layouts,fixed){
  const w=curve.reference(p,n),plane=setting(p),drop=standing(p).change ? .5 : .25;
  const tests={};
  for(const [name,items] of Object.entries(layouts)){
    for(const [setting,depth] of Object.entries({fixed,adjusted:plane}))tests[name+'-'+setting]=place(items,depth);
  }
  const rows=actions.map(q=>{
    const rule=drawing(p,q,n,w,drop),lower=drop===.5?rule:drawing(p,q,n,w,.5);
    const results={};
    for(const [key,items] of Object.entries(tests)){
      const a=check(p,q,rule,items),b=rule===lower?a:check(p,q,lower,items);
      if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Separate the two thigh settings');
      results[key]=a;
    }
    return {pose:q.id,results};
  });
  return {profile:p.id,mesh:n,plane,drop,rows};
}
if(require.main===module){
  const {ids,control}=JSON.parse(fs.readFileSync(0,'utf8'));
  const layouts={flat:layout('flat'),stack:layout('stack')},fixed=setting(profiles.find(p=>p.id==='middle'));
  const runs=ids.flatMap(id=>[28,56].map(n=>{
    const p=profiles.find(v=>v.id===id);
    return control?recover(p,n):screen(p,n,layouts,fixed);
  }));
  const collisions=Object.fromEntries(Object.entries(layouts).map(([k,v])=>[k,collisionPairs(v)]));
  process.stdout.write(JSON.stringify({layouts,fixed,collisions,runs}));
}
module.exports={layout,collisionPairs,place,drawing,setting,check,screen,recover};
