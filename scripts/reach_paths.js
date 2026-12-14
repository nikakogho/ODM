'use strict';
// Move each route into the local coordinates of each rigid drawing part.
const fs=require('node:fs');
const m=require('../desk/rig-model');
const hand=require('../desk/hand');
const route=require('./torso_routes');
const profiles=require('../project/rig-profiles').profiles;
const pooled=require('../project/rig-poses').poses.find(p=>p.id==='elbows-high');
const {add,sub,mul,dot}=m;
const axes=(f,v)=>[dot(f.x,v),dot(f.y,v),dot(f.z,v)];
const local=(f,v)=>axes(f,sub(v,f.o));
function frames(g,directions){
  const map={Trunk:g.spine,Head:g.spine,Neck:g.spine,Pelvis:m.frame([0,0,0],m.Y)};
  for(const {side,arm,fore,thigh,shin,foot} of g.sides){
    let distal=fore;
    if(directions){
      const rotate=hand.rotation(mul(fore.y,-1),directions[side]);
      const pivot=fore.point(0,-104,0);
      distal={o:add(pivot,rotate(sub(fore.o,pivot))),x:rotate(fore.x),y:rotate(fore.y),z:rotate(fore.z)};
    }
    for(const [k,f] of Object.entries({arm,forearm:fore,thigh,shin,foot,hand:distal,thumb:distal}))
      map[side+' '+k]=f;
  }
  return map;
}
function bounds(points){
  const lo=points[0].slice(),hi=lo.slice();
  for(const p of points)for(let i=0;i<3;i++){
    lo[i]=Math.min(lo[i],p[i]);
    hi[i]=Math.max(hi[i],p[i]);
  }
  return {lo,hi};
}
function template(p,n){
  const g=m.shape(p,m.standing()),mesh=m.figure(g,n),map=frames(g),scale=p.stature/640;
  const roots=['L','R'].map(s=>{
    const strip=mesh.zones.find(z=>z.name===s+' yoke');
    return local(g.spine,strip.positions.slice(75,78));
  });
  const parts=mesh.body.map(part=>{
    const points=[],faces=[],f=map[part.name];
    for(let i=0;i<part.positions.length;i+=3)
      points.push(mul(local(f,part.positions.slice(i,i+3)),scale));
    for(let j=0;j<part.indices.length;j+=3)
      faces.push(route.triangle(...part.indices.slice(j,j+3).map(i=>points[i])));
    return {name:part.name,points,faces,...bounds(points)};
  });
  return {scale,roots,parts};
}
function overlaps(box,a,b){
  for(let i=0;i<3;i++){
    if(Math.min(a[i],b[i])>box.hi[i]+1e-7||Math.max(a[i],b[i])<box.lo[i]-1e-7)return false;
  }
  return true;
}
function inspect(t,g,directions,control,wrist=null,shoulders=null){
  const map=frames(g,directions);
  const shoulder=t.roots.map(v=>mul(sub(g.spine.point(...v),g.spine.o),t.scale));
  const {anchors,low,high,normal,wall}=control;
  const pair=(a,b)=>a.map((x,i)=>[x,b[i]]);
  const segments={shoulder:pair(shoulder,anchors),waist:[...pair(low,high),...pair(high,anchors)]};
  const result={shoulder:[],waist:[],past:[],excess:0,lines:[]};
  if(wrist){
    // Diagnostic only. Translate drawn hands to the observed midpoint without extending the forearms.
    result.shift={};
    for(const {side,fore} of g.sides){
      const from=mul(sub(fore.point(0,-104,0),g.spine.o),t.scale);
      const delta=sub(wrist[side],from);
      result.shift[side]=m.len(delta);
      for(const k of ['hand','thumb']){
        const key=side+' '+k;
        map[key]={...map[key],o:add(map[key].o,mul(delta,1/t.scale))};
      }
    }
  }
  if(shoulders){
    // Preserve the connected arm chain. Only the shoulder origin changes relative to the torso.
    result.shift={};
    for(const {side,arm} of g.sides){
      const delta=sub(shoulders[side],mul(sub(arm.o,g.spine.o),t.scale));
      result.shift[side]=m.len(delta);
      for(const k of ['arm','forearm','hand','thumb']){
        const key=side+' '+k;
        map[key]={...map[key],o:add(map[key].o,mul(delta,1/t.scale))};
      }
    }
  }
  for(const v of shoulder.concat(low,high))if(dot(v,normal)>=wall){
    result.past.push('point');
    result.excess=Math.max(result.excess,dot(v,normal)-wall);
  }
  for(const part of t.parts){
    const f=map[part.name],o=mul(sub(f.o,g.spine.o),t.scale);
    const direction=axes(f,normal),limit=wall-dot(o,normal);
    let max=-Infinity;
    for(const p of part.points)max=Math.max(max,dot(p,direction));
    if(max>=limit){
      result.past.push(part.name);
      result.excess=Math.max(result.excess,max-limit);
    }
    for(const [key,path] of Object.entries(segments)){
      for(const [i,[start,end]] of path.entries()){
        const a=axes(f,sub(start,o)),b=axes(f,sub(end,o));
        if(overlaps(part,a,b)&&part.faces.some(face=>overlaps(face,a,b)&&route.hits(a,b,face))){
          if(!result[key].includes(part.name))result[key].push(part.name);
          if(key==='shoulder')result.lines.push('LR'[i]);
        }
      }
    }
  }
  return result;
}
function run({rows,resolution}){
  const data={};
  for(const profile of profiles){
    const t=template(profile,resolution),fixed=m.shape(profile,pooled);
    data[profile.id]=rows.map(({pose,mid,hands,wrist,shoulders,cases})=>{
      const original=m.shape(profile,pose),center=m.shape(profile,hand.centered(pose,mid));
      const out={};
      for(const [kg,c] of Object.entries(cases)){
        const test=(g,directions)=>inspect(t,g,directions,c);
        out[kg]={pooled:test(fixed),original:test(original),turned:test(original,hands),
                 midpoint:test(center),both:test(center,hands),shifted:inspect(t,center,hands,c,wrist),
                 relocated:inspect(t,center,hands,c,null,shoulders)};
      }
      return out;
    });
  }
  return data;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={frames,template,inspect};
