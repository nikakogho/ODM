'use strict';
// Each option stays fixed to the moving waist for a full replay.
const fs=require('node:fs');
const m=require('../desk/rig-model');
const reach=require('./reach_paths');
const shoulder=require('./shoulder_travel');
const route=require('./torso_routes');
const {profiles}=require('../project/rig-profiles');
const {dot,add,mul,sub}=m;
const local=(f,v)=>[dot(f.x,v),dot(f.y,v),dot(f.z,v)];
const WALL=1<<12;

function tree(faces){
  const lo=faces[0].lo.slice(),hi=faces[0].hi.slice();
  for(const f of faces)for(let i=0;i<3;i++){
    lo[i]=Math.min(lo[i],f.lo[i]);
    hi[i]=Math.max(hi[i],f.hi[i]);
  }
  if(faces.length<=10)return {lo,hi,faces};
  const span=sub(hi,lo),k=span.indexOf(Math.max(...span)),h=faces.length>>1;
  faces.sort((a,b)=>a.lo[k]+a.hi[k]-b.lo[k]-b.hi[k]);
  return {lo,hi,a:tree(faces.slice(0,h)),b:tree(faces.slice(h))};
}
function overlaps(node,a,b){
  let start=0,end=1;
  for(let k=0;k<3;k++){
    const lo=node.lo[k]-1e-6,hi=node.hi[k]+1e-6,d=b[k]-a[k];
    if(Math.max(a[k],b[k])<lo||Math.min(a[k],b[k])>hi)return false;
    if(!d)continue;
    const x=(lo-a[k])/d,y=(hi-a[k])/d;
    start=Math.max(start,Math.min(x,y));
    end=Math.min(end,Math.max(x,y));
    if(start>end)return false;
  }
  return true;
}
function hit(node,a,b){
  if(!overlaps(node,a,b))return false;
  if(node.faces)return node.faces.some(t=>route.hits(a,b,t));
  return hit(node.a,a,b)||hit(node.b,a,b);
}
function template(profile,n){
  const t=reach.template(profile,n);
  const g=m.shape(profile,m.standing());
  const band=m.figure(g,n).zones.find(z=>z.name==='Waist');
  const bandPoints=indices=>indices.map(j=>{
    const k=3*(n+j);
    const centre=m.mix(band.positions.slice(k,k+3),band.positions.slice(k+3*n,k+3*n+3),.5);
    return mul(sub(centre,g.spine.o),t.scale);
  });
  t.belt=bandPoints([3*n/4,n/4]);
  t.rear=bandPoints([5*n/8,3*n/8]);
  for(const p of t.parts){
    p.tree=tree(p.faces);
    p.arm=/arm|hand|thumb/.test(p.name);
    p.bit=p.name.endsWith(' forearm')?8:p.name.endsWith(' arm')?16:
      /hand|thumb/.test(p.name)?32:/Trunk|Head|Neck/.test(p.name)?64:128;
  }
  return t;
}
function paths(t,c,width,rear=null){
  const segments=[];
  let past=0;
  for(let i=0;i<2;i++){
    const delta=[(i?1:-1)*width,0,rear?-rear.depth:0];
    const points=[(rear?t.rear:t.belt)[i],add(c.low[i],delta),add(c.high[i],delta),c.anchors[i]];
    if(points.some(p=>dot(p,c.normal)>=c.wall))past=WALL;
    for(let j=0;j<3;j++)segments.push([points[j],points[j+1],1<<j]);
  }
  return {segments,past};
}
function screen(t,g,row,control,pathsByWidth,change,base){
  const map=reach.frames(g,row.hands);
  if(change){
    const ends=shoulder.origins(t,g,change);
    for(const {side,arm} of g.sides){
      const delta=sub(mul(ends[side],1/t.scale),sub(arm.o,g.spine.o));
      for(const k of ['arm','forearm','hand','thumb']){
        const name=side+' '+k;
        map[name]={...map[name],o:add(map[name].o,delta)};
      }
    }
  }
  const flags=base?base.slice():pathsByWidth.map(p=>p.past);
  for(const p of t.parts){
    if(p.arm!==!!base)continue;
    const f=map[p.name],o=mul(sub(f.o,g.spine.o),t.scale);
    const normal=local(f,control.normal),limit=control.wall-dot(o,control.normal);
    if(p.points.some(v=>dot(v,normal)>=limit)){
      flags.fill(WALL);
      break;
    }
    for(let i=0;i<flags.length;i++){
      if(flags[i]&WALL)continue;
      for(const [a,b,bit] of pathsByWidth[i].segments){
        if(hit(p.tree,local(f,sub(a,o)),local(f,sub(b,o))))flags[i]|=bit|p.bit|(p.bit===8?bit<<13:0);
      }
    }
  }
  return flags;
}
function preview(t,control,widths,rear,n){
  // Standing middle drawing only, looking down through the belt. Front is up.
  const standing=route.drawing(profiles.find(p=>p.id==='middle'),m.standing(),n);
  const xy=([x,y,z])=>[x,-z].map(v=>Math.round(v*100)/100);
  const arms=standing.parts.filter(p=>p.name.endsWith(' forearm'));
  const shapes=arms.map(p=>{
    const outline=[];
    for(const f of p.faces)for(let i=0;i<3;i++){
      const a=f.p[i],b=f.p[(i+1)%3],y=t.belt[0][1]/2;
      if(a[1]<=y&&b[1]>y)outline.push(xy(m.mix(a,b,(y-a[1])/(b[1]-a[1]))));
    }
    const centre=outline.reduce((u,p)=>[u[0]+p[0]/outline.length,u[1]+p[1]/outline.length],[0,0]);
    const angle=p=>Math.atan2(p[1]-centre[1],p[0]-centre[0]);
    return outline.sort((a,b)=>angle(a)-angle(b));
  });
  function links(path){
    return path.segments.filter(s=>s[2]===1).map(([a,b])=>{
      const crosses=arms.some(p=>p.faces.some(f=>route.hits(a,b,f)));
      return {a:xy(a),b:xy(b),crosses};
    });
  }
  return {shapes,rx:t.belt[1][0],rz:-t.rear[1][2]*Math.SQRT2,
    side:widths.map(w=>links(paths(t,control,w))),rear:rear.map(r=>links(paths(t,control,0,r)))};
}
function run({rows,widths,rear,resolution,standing}){
  const output={};
  for(const profile of profiles){
    const t=template(profile,resolution);
    function test(row){
      const g=m.shape(profile,row.pose);
      const out={};
      for(const [kg,c] of Object.entries(row.cases)){
        const pathsByWidth=widths.map(w=>paths(t,c,w)).concat(rear.map(r=>paths(t,c,0,r)));
        const base=screen(t,g,row,c,pathsByWidth,null,null);
        out[kg]=[null,...row.changes].map(q=>screen(t,g,row,c,pathsByWidth,q,base));
      }
      return out;
    }
    const fixed=pose=>test({pose,hands:null,changes:[],cases:standing});
    output[profile.id]={rest:fixed(m.standing()),pooled:require('../project/rig-poses').poses.map(fixed),frames:rows.map(test)};
  }
  const t=template(profiles.find(p=>p.id==='middle'),resolution);
  return {table:output,preview:preview(t,standing['120'],widths,rear,resolution)};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={tree,hit,template,paths,screen,WALL};
