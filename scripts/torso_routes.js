'use strict';
// Test finite segments against the existing open, triangulated drawings.
const fs=require('node:fs');
const m=require('../desk/rig-model');
const bands=require('../desk/rig-bands');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const {dot,cross,sub}=m;
const EPS=1e-7;
const keys=['front','frontSide','side','rearSide','rear'];

function box(points){
  const lo=points[0].slice(),hi=lo.slice();
  for(const p of points)for(let k=0;k<3;k++){
    lo[k]=Math.min(lo[k],p[k]);
    hi[k]=Math.max(hi[k],p[k]);
  }
  return {lo,hi};
}
function overlap(a,b){
  for(let k=0;k<3;k++)if(a.lo[k]>b.hi[k]+EPS||b.lo[k]>a.hi[k]+EPS)return false;
  return true;
}
function triangle(a,b,c){
  const edges=[sub(b,a),sub(c,b),sub(a,c)];
  const n=m.unit(cross(edges[0],edges[1]));
  return {...box([a,b,c]),p:[a,b,c],inward:edges.map(e=>m.unit(cross(n,e))),n};
}
function hits(a,b,t){
  const x=dot(t.n,sub(a,t.p[0])),y=dot(t.n,sub(b,t.p[0]));
  if((x>EPS&&y>EPS)||(x< -EPS&&y< -EPS))return false;
  // Clip a coplanar segment against all three edge half-planes too.
  let lo=0,hi=1;
  if(Math.abs(x)>EPS||Math.abs(y)>EPS)lo=hi=m.clamp(x/(x-y));
  for(let i=0;i<3;i++){
    const u=dot(t.inward[i],sub(a,t.p[i]))+EPS,v=dot(t.inward[i],sub(b,t.p[i]))+EPS;
    if(u<0&&v<0)return false;
    if(u<0)lo=Math.max(lo,u/(u-v));
    if(v<0)hi=Math.min(hi,u/(u-v));
    if(lo>hi)return false;
  }
  return true;
}
function drawing(profile,pose,n,torsoOnly=false){
  const g=m.shape(profile,pose);
  const mm=v=>m.mul(sub(v,g.spine.o),profile.stature/640);
  const scene=m.figure(g,n);
  const chest=bands.deform({...scene,panels:[]},g,'dip').zones.find(z=>z.name==='Chest');
  // Halfway between the middle two rows of the chest band.
  function centre(index){
    const i=3*(n+(index+n)%n);
    return mm(m.mix(chest.positions.slice(i,i+3),chest.positions.slice(i+3*n,i+3*n+3),.5));
  }
  const roots=Object.fromEntries(keys.map((key,i)=>[key,[-1,1].map(sign=>centre(sign*[1,2,4,6,7][i]*n/16))]));
  for(const [key,row] of Object.entries({backShoulder:8,slope:7,crest:5})){
    roots[key]=['L','R'].map(side=>{
      const strip=scene.zones.find(z=>z.name===side+' yoke');
      return mm(strip.positions.slice(row*9+3,row*9+6));
    });
  }
  const parts=[];
  for(const mesh of scene.body){
    const part=mesh.name==='Trunk'?'trunk':/Head|Neck/.test(mesh.name)?'head':
      /arm|hand|thumb/.test(mesh.name)?'arms':'lower';
    if(torsoOnly&&part!=='trunk'&&part!=='head')continue;
    const points=[],faces=[];
    for(let j=0;j<mesh.positions.length;j+=3)points.push(mm(mesh.positions.slice(j,j+3)));
    for(let j=0;j<mesh.indices.length;j+=3)faces.push(triangle(...mesh.indices.slice(j,j+3).map(k=>points[k])));
    parts.push({...box(points),part,faces,points,name:mesh.name});
  }
  return {roots,parts};
}
function paths(roots,{low,high,anchors}){
  const pair=(a,b)=>a.map((v,i)=>[v,b[i]]);
  const free=pair(high,anchors);
  const routes={waist:[...pair(low,high),...free]};
  for(const key of keys){
    routes[key+'Link']=[...pair(roots[key],high),...free];
    routes[key+'Direct']=pair(roots[key],anchors);
  }
  for(const key of ['backShoulder','slope','crest'])routes[key+'Direct']=pair(roots[key],anchors);
  return routes;
}
function check(scene,points){
  const result={};
  for(const [name,path] of Object.entries(paths(scene.roots,points))){
    const flags=new Set();
    for(const [a,b] of path){
      const bounds=box([a,b]);
      for(const part of scene.parts){
        if(flags.has(part.part)||!overlap(bounds,part))continue;
        if(part.faces.some(t=>overlap(bounds,t)&&hits(a,b,t)))flags.add(part.part);
      }
    }
    result[name]=[...flags];
  }
  return result;
}
function example(scene,points){
  // Only synthetic figures. Save the actual surface hits for a projected overlay.
  return paths(scene.roots,points).backShoulderDirect.map(([a,b])=>{
    const marks=[];
    for(const part of scene.parts)for(const t of part.faces){
      if(!hits(a,b,t))continue;
      const denom=dot(t.n,sub(b,a));
      if(Math.abs(denom)<EPS)throw Error('Coplanar example');
      const at=dot(t.n,sub(t.p[0],a))/denom;
      marks.push({part:part.name,at});
    }
    return {a,b,marks};
  });
}
function run(input){
  if(input.frames){
    const scene=drawing(profiles.find(p=>p.id==='middle'),m.standing(),32,true);
    const pastWall=input.frames.map(({normal,wall})=>scene.parts.some(t=>t.points.some(p=>dot(p,normal)>=wall)));
    return {roots:scene.roots,pastWall,hits:input.frames.map(points=>check(scene,points))};
  }
  const rows=[];
  for(const p of profiles)for(const q of [m.standing(),...poses]){
    const scene=drawing(p,q,input.resolution);
    for(const [kg,points] of Object.entries(input.cases)){
      const preview=kg==='120'&&p.id==='middle'&&['stand','elbows-high'].includes(q.id);
      rows.push({profile:p.id,pose:q.id,kg,hits:check(scene,points),preview:preview?example(scene,points):null,
                 pastWall:scene.parts.some(t=>t.hi[2]>=points.wall)||Object.values(scene.roots).flat().some(p=>p[2]>=points.wall)});
    }
  }
  return rows;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={triangle,hits,paths,drawing,check};
