'use strict';
const assert=require('node:assert/strict');
const m=require('../desk/rig-model'),hand=require('../desk/hand');
const {inspect,template}=require('./reach_paths');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const {preview}=require('../project/torso-routes');

// Cross-check rigid-part transforms against freshly generated world meshes
// using a separate Moller-Trumbore intersection test.
function check(a,b,points,indices){
  const d=m.sub(b,a);
  for(let i=0;i<indices.length;i+=3){
    const [x,y,z]=indices.slice(i,i+3).map(j=>points[j]);
    const e=m.sub(y,x),f=m.sub(z,x),r=m.cross(d,f),s=m.sub(a,x),t=m.cross(s,e);
    const det=m.dot(e,r);
    if(Math.abs(det)<1e-10)continue;
    const u=m.dot(s,r)/det,v=m.dot(d,t)/det,at=m.dot(f,t)/det;
    if(u>=0&&v>=0&&u+v<=1&&at>=0&&at<=1)return true;
  }
  return false;
}
const control={anchors:preview.stand.map(x=>x.b),normal:m.Z,wall:460,
  low:[[-355,0,0],[355,0,0]], high:[[-390,300,40],[390,300,40]]};
const directions={L:m.unit([1,2,1]),R:m.unit([-2,2,1])};
let handHits=0;
for(const p of profiles.filter(p=>['middle','short','tall'].includes(p.id))){
  const t=template(p,32);
  for(const pose of [m.standing(),...poses.filter(q=>['elbows-high','left-turn','right-reach'].includes(q.id))]){
    const g=m.shape(p,pose),base=m.figure(g,32);
    const mm=v=>m.mul(m.sub(v,g.spine.o),p.stature/640);
    const shoulder=['L','R'].map(s=>mm(base.zones.find(z=>z.name===s+' yoke').positions.slice(75,78)));
    for(const dir of [null,directions]){
      const result=inspect(t,g,dir,control);
      const scene=dir?hand.apply(base,g,dir):base;
      const hits={shoulder:[],waist:[],past:[]};
      for(const part of scene.body){
        const points=[];
        for(let i=0;i<part.positions.length;i+=3)points.push(mm(part.positions.slice(i,i+3)));
        const test=(a,b)=>check(a,b,points,part.indices);
        if(points.some(v=>v[2]>=control.wall))hits.past.push(part.name);
        if(shoulder.some((a,i)=>test(a,control.anchors[i])))hits.shoulder.push(part.name);
        if(control.high.some((a,i)=>test(control.low[i],a)||test(a,control.anchors[i])))hits.waist.push(part.name);
      }
      for(const k in hits)assert.deepEqual(result[k],hits[k]);
      handHits+=hits.shoulder.filter(n=>n.endsWith('hand')).length;
      if(dir){
        const wrist=Object.fromEntries(g.sides.map(s=>[s.side,mm(s.fore.point(0,-104,0))]));
        const identity=inspect(t,g,dir,control,wrist);
        for(const k in hits)assert.deepEqual(identity[k],hits[k]);
      }
    }
  }
}
assert.ok(handHits>0);
console.log('Independent full mesh and rigid part comparisons passed');
