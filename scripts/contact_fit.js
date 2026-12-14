'use strict';
// Separate body-only overlap from the question of whether a contact plane fits.
const fs=require('node:fs'),m=require('../desk/rig-model'),w=require('./waist_route');
const {profiles}=require('../project/rig-profiles'),s=require('./pull_occupancy');
const {poses}=require('../project/rig-poses');
const {frames}=require('./reach_paths');
const {dot,sub,mul}=m;
function plane(p,local,c){
  const o=local([0,0,0]),d=sub(local(c.normal),o),h=c.wall+dot(o,d);
  const far=d.map((x,j)=>x>0?p.hi[j]:p.lo[j]);
  return dot(far,d)>=h-1e-7&&p.points.some(x=>dot(x,d)>=h-1e-7);
}
function paths(t,c){
  const v=c.tips.map((p,i)=>sub(p,mul(c.normal,c.depth[i])));
  return [0,1].map(j=>[v[j],v[j+2],c.high[j],t.belt[j]]);
}
function overlap(p,local,segments,arm){
  let bits=0;
  for(const side of segments){
    const [low,top,high,belt]=side.map(local);
    if(arm){
      if(s.signed(p,low)<=1e-7)bits|=1;
      if(s.signed(p,top)<=1e-7)bits|=2;
      if(s.signed(p,high)<=1e-7)bits|=4|8;
      if(s.signed(p,belt)<=1e-7)bits|=32;
    }
    const tree=arm?p.solid:p.tree;
    if(w.hit(tree,high,top))bits|=4;
    if(w.hit(tree,high,low))bits|=8;
    if(w.hit(tree,low,top))bits|=16;
    if(w.hit(tree,belt,low))bits|=32;
  }
  // A segment starting inside a closed arm might not cross its surface.
  if(bits&1)bits|=8|16|32;
  if(bits&2)bits|=4|16;
  return bits;
}
function evaluate(t,g,row,layouts,segments){
  const map=frames(g,row.hands),parts=[];
  for(const p of t.parts){
    if(p.arm)continue;
    const f=map[p.name],o=mul(sub(f.o,g.spine.o),t.scale);
    parts.push({p,local:x=>{const v=sub(x,o);return [dot(f.x,v),dot(f.y,v),dot(f.z,v)];}});
  }
  const sets=[parts,...[null,...row.changes].map(q=>s.parts(t.arms,g,row,q))];
  return Object.entries(layouts).map(([kg,c])=>{
    let body=0,arms=0,fixed=true,registered=!!row.cases[kg];
    const variants=[];
    for(const [i,list] of sets.entries()){
      let mask=0;
      for(const {p,local} of list){
        if(fixed&&plane(p,local,c))fixed=false;
        if(registered&&plane(p,local,row.cases[kg]))registered=false;
        mask|=overlap(p,local,segments[kg],i>0);
      }
      if(i){arms|=mask;variants.push(mask);}else body=mask;
    }
    return [arms,body,+fixed,+registered,...variants];
  });
}
function run({rows,layouts},n){
  const out={};
  for(const profile of profiles){
    const t=w.template(profile,n);
    t.arms={...t,parts:t.parts.filter(p=>p.arm).map(p=>s.seal(p,n))};
    const segments=Object.fromEntries(Object.entries(layouts).map(([kg,c])=>[kg,paths(t,c)]));
    const test=row=>evaluate(t,m.shape(profile,row.pose),row,layouts,segments);
    const still=pose=>test({pose,hands:null,changes:[],cases:{}});
    out[profile.id]={standing:still(m.standing()),poses:poses.map(still),rows:rows.map(test)};
  }
  return out;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')),Number(process.argv[2]))));
module.exports={plane,overlap,paths,evaluate,run};
