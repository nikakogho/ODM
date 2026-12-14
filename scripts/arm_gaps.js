'use strict';
// Distances from virtual path segments to the triangulated arm surfaces in mm.
const fs=require('node:fs');
const m=require('../desk/rig-model'), w=require('./waist_route');
const {frames}=require('./reach_paths'),{origins}=require('./shoulder_travel');
const {bend}=require('./bent_support'),{profiles}=require('../project/rig-profiles');
const {dot,cross,sub,add,mul,len,clamp}=m;
const local=(f,v)=>[dot(f.x,v),dot(f.y,v),dot(f.z,v)];
const MAX=31;
function point(p,a,b){
  const u=sub(b,a),v=sub(p,a);
  return len(sub(v,mul(u,clamp(dot(v,u)/(dot(u,u)||1)))));
}
function pair(a,b,c,d){
  const u=sub(b,a),v=sub(d,c),z=sub(c,a),n=cross(u,v),norm=dot(n,n);
  if(norm>0){
    const s=dot(cross(z,v),n)/norm,t=dot(cross(z,u),n)/norm;
    if(s>=0&&s<=1&&t>=0&&t<=1)return Math.abs(dot(n,z))/Math.sqrt(norm);
  }
  return Math.min(point(a,c,d),point(b,c,d),point(c,a,b),point(d,a,b));
}
function gap(a,b,f){
  // Clip to where the projection falls inside the face. Else the closest
  // point on the triangle is on an edge, including the vertices.
  let lo=0,hi=1,dist=Infinity;
  for(let k=0;k<3;k++){
    const p=f.p[k],n=f.inward[k];
    dist=Math.min(dist,pair(a,b,p,f.p[(k+1)%3]));
    const x=dot(n,sub(a,p)),y=dot(n,sub(b,p));
    if(x<0&&y<0)hi=-1;
    else if(x<0)lo=Math.max(lo,x/(x-y));
    else if(y<0)hi=Math.min(hi,x/(x-y));
  }
  if(hi<lo)return dist;
  const x=dot(f.n,sub(a,f.p[0])),dy=dot(f.n,sub(b,a));
  const u=x+lo*dy,v=x+hi*dy;
  return u*v<=0?0:Math.min(dist,Math.abs(u),Math.abs(v));
}
function near(tree,a,b,limit){
  if(limit===0)return 0;
  let lo=0,hi=1;
  for(let k=0;k<3;k++){
    const x=tree.lo[k]-limit,y=tree.hi[k]+limit,d=b[k]-a[k];
    if(Math.max(a[k],b[k])<x||Math.min(a[k],b[k])>y)return limit;
    if(d){
      const p=(x-a[k])/d,q=(y-a[k])/d;
      lo=Math.max(lo,Math.min(p,q));hi=Math.min(hi,Math.max(p,q));
      if(lo>hi)return limit;
    }
  }
  if(!tree.faces)return near(tree.b,a,b,near(tree.a,a,b,limit));
  for(const f of tree.faces)limit=Math.min(limit,gap(a,b,f));
  return limit;
}
function metrics(t,g,row,path,change){
  const map=frames(g,row.hands),shoulder=origins(t,g,change);
  const closest=[MAX,MAX,MAX],flags=[];
  for(const {side,arm,fore} of g.sides){
    const delta=sub(shoulder[side],mul(sub(arm.o,g.spine.o),t.scale));
    const elbow=add(delta,mul(sub(fore.o,g.spine.o),t.scale));
    const [sho,elb,upa]=row.markers?.[side]||[];
    if(sho&&len(sub(m.unit(sub(elb,sho)),m.unit(sub(elbow,shoulder[side]))))>1e-7)
      throw Error('Different upper-arm direction');
    for(const p of t.parts){
      if(!p.arm||p.name[0]!==side)continue;
      const f=map[p.name],o=add(delta,mul(sub(f.o,g.spine.o),t.scale));
      for(const [a,b,bit] of path.segments){
        const j=bit===4?2:bit-1;
        const x=local(f,sub(a,o)),y=local(f,sub(b,o));
        const distance=near(p.tree,x,y,Math.max(closest[j],1e-5));
        closest[j]=Math.min(closest[j],distance);
        if(!sho||distance>1e-7||!p.name.endsWith(' arm'))continue;
        if(bit!==2)throw Error('Unexpected new upper-arm crossing');
        const shifted=target=>{
          const h=local(f,target);
          return near(p.tree,sub(x,h),sub(y,h),500);
        };
        flags.push({side,marker:pair(a,b,sho,elb),upper:point(upa,a,b),
          shoError:len(sub(sho,shoulder[side])),elbError:len(sub(elb,elbow)),
          alignShoulder:shifted(sub(sho,shoulder[side])),alignElbow:shifted(sub(elb,elbow))});
      }
    }
  }
  return {closest,flags};
}
function run({rows,resolution,setting}){
  const out={};
  for(const profile of profiles){
    const t=w.template(profile,resolution);
    const grid=out[profile.id]={'60':[],'120':[]};
    for(const row of rows){
      const g=m.shape(profile,row.pose);
      for(const [kg,c] of Object.entries(row.cases)){
        const path=bend(t,c,setting);
        const paths=[w.paths(t,c,0),...[0,100,200,300].map(depth=>w.paths(t,c,0,{depth})),path];
        const base=w.screen(t,g,row,c,paths,null,null);
        const modes=[null,...row.changes];
        const sets=modes.map(q=>w.screen(t,g,row,c,paths,q,base));
        const valid=sets.every(bits=>bits.every(b=>!(b&w.WALL)));
        grid[kg].push(!valid?null:modes.map((q,j)=>{
          const result=metrics(t,g,row,path,q);
          const bits=sets[j].at(-1);
          if(!!(bits&16)!==!!result.flags.length||!!(bits&7)!==(Math.min(...result.closest)<=1e-7))
            throw Error('Triangle distance disagrees with previous intersection');
          return result;
        }));
      }
    }
  }
  return out;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={point,pair,gap,near,metrics};
