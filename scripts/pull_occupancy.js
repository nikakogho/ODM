'use strict';
// Point occupancy of the virtual arm shapes, with planar ends on each tube.
const fs=require('node:fs'),m=require('../desk/rig-model'),w=require('./waist_route');
const {profiles}=require('../project/rig-profiles');
const {frames}=require('./reach_paths'),{origins}=require('./shoulder_travel');
const {triangle}=require('./torso_routes'),{near}=require('./arm_gaps');
const {split}=require('./fixed_bends');
const {dot,cross,sub,add,mul,len}=m;
function seal(p,n){
  const faces=p.faces.slice();
  if(p.points.length%n)throw Error('Incomplete ring');
  for(const [start,end] of [[0,false],[p.points.length-n,true]]){
    const ring=p.points.slice(start,start+n);
    const centre=mul(ring.reduce(add,[0,0,0]),1/n);
    for(let i=0;i<n;i++){
      const a=ring[i],b=ring[(i+1)%n];
      faces.push(end?triangle(centre,a,b):triangle(centre,b,a));
    }
  }
  return {...p,n,closed:faces,solid:w.tree(faces.slice())};
}
function inside(p,[x,y,z]){
  // Exact horizontal polygon of the triangle strips, including the diagonals.
  const {points:v,n}=p;
  if(y<v[0][1]||y>v[v.length-1][1])return false;
  let j=0;
  while(j+2*n<v.length&&v[j+n][1]<y)j+=n;
  const u=(y-v[j][1])/(v[j+n][1]-v[j][1]);
  let odd=false;
  function edge(a,b){
    if((a[2]>z)!==(b[2]>z)&&x<a[0]+(z-a[2])*(b[0]-a[0])/(b[2]-a[2]))odd=!odd;
  }
  for(let k=0;k<n;k++){
    const a=j+k,b=j+(k+1)%n;
    const mid=m.mix(v[b],v[a+n],u);
    edge(m.mix(v[a],v[a+n],u),mid);
    edge(mid,m.mix(v[b],v[b+n],u));
  }
  return odd;
}
function winding(p,x){
  let sum=0;
  for(const f of p.closed){
    const [a,b,c]=f.p.map(v=>sub(v,x)),la=len(a),lb=len(b),lc=len(c);
    sum+=2*Math.atan2(dot(a,cross(b,c)),la*lb*lc+dot(a,b)*lc+dot(b,c)*la+dot(c,a)*lb);
  }
  return sum/(4*Math.PI);
}
function signed(p,x,cap=31){
  for(let j=0;j<3;j++)if(x[j]<p.lo[j]-cap||x[j]>p.hi[j]+cap)return cap;
  const contained=inside(p,x);
  const d=near(p.solid,x,x,contained?Infinity:cap);
  return contained?-d:d;
}
function parts(t,g,row,change){
  const map=frames(g,row.hands),shoulders=origins(t,g,change);
  const offsets={};
  for(const {side,arm} of g.sides)
    offsets[side]=sub(shoulders[side],mul(sub(arm.o,g.spine.o),t.scale));
  return t.parts.map(p=>{
    const f=map[p.name],o=add(mul(sub(f.o,g.spine.o),t.scale),offsets[p.name[0]]);
    const local=x=>{const r=sub(x,o);return [dot(f.x,r),dot(f.y,r),dot(f.z,r)];};
    return {p,local};
  });
}
function template(profile,n){
  const t=w.template(profile,n);
  t.parts=t.parts.filter(p=>p.arm).map(p=>seal(p,n));
  return t;
}
function measure(arms,points,validate){
  let minimum=31,bits=0,sides=0;
  for(const {p,local} of arms)for(let i=0;i<points.length;i++){
    const q=local(points[i]),d=signed(p,q);
    minimum=Math.min(minimum,d);
    if(d<=1e-7){
      bits|=p.bit;
      sides|=1<<i;
      if(validate&&d< -1e-7&&Math.abs(Math.abs(winding(p,q))-1)>1e-6)
        throw Error('Winding disagrees with slice');
    }
  }
  return [bits,sides,minimum];
}
function run({rows,standing,options,resolution}){
  const result={};
  for(const profile of profiles){
    const t=template(profile,resolution);
    const paths=Object.values(standing).flatMap(c=>options.map(q=>split(t,c,q)));
    const base=paths.map(()=>0),control={normal:[0,0,0],wall:Infinity};
    result[profile.id]=rows.map(row=>{
      const g=m.shape(profile,row.pose);
      const flags=base.slice();
      const modes=[null,...row.changes].map(q=>{
        const a=parts(t,g,row,q);
        const pathsHit=w.screen(t,g,row,control,paths,q,base);
        for(let i=0;i<flags.length;i++)flags[i]|=pathsHit[i]&7;
        return Object.values(standing).map(c=>measure(a,c.high,true));
      });
      return Object.values(standing).map((_,k)=>{
        const segment=flags.slice(k*options.length,(k+1)*options.length);
        return [segment,...modes.map(x=>x[k])];
      });
    });
  }
  return result;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={seal,inside,winding,signed,template,parts,measure};
