// Closed tube parity in grid units. A ray on a seam is discarded, never rounded to a hit.
const m=require('../desk/rig-model');
const eps=1e-8;
function closed(v,n){
  const count=v.positions.length/3;
  if(!Number.isInteger(n)||n<3||count<2*n||count%n||v.indices.length!==6*(count-n))
    throw Error('Unexpected tube topology');
  const f=Array.from(v.indices);
  for(const j of [0,count-n])for(let i=1;i<n-1;i++)f.push(j,j+i,j+i+1);
  return {p:v.positions,f};
}
function line(mesh,k,y,z){
  const {p,f}=mesh,u=(k+1)%3,v=(k+2)%3;
  const cuts=[];
  for(let j=0;j<f.length;j+=3){
    const a=3*f[j],b=3*f[j+1],c=3*f[j+2];
    const y0=p[a+u],y1=p[b+u],y2=p[c+u];
    if(Math.min(y0,y1,y2)>y+eps||Math.max(y0,y1,y2)<y-eps)continue;
    const z0=p[a+v],z1=p[b+v],z2=p[c+v];
    if(Math.min(z0,z1,z2)>z+eps||Math.max(z0,z1,z2)<z-eps)continue;
    const det=(y1-y0)*(z2-z0)-(z1-z0)*(y2-y0);
    if(Math.abs(det)<=eps)return null;
    const s=((y-y0)*(z2-z0)-(z-z0)*(y2-y0))/det;
    const t=((z-z0)*(y1-y0)-(y-y0)*(z1-z0))/det;
    const w=1-s-t;
    if(Math.min(s,t,w)<-eps)continue;
    if(Math.min(s,t,w)<=eps)return null;
    const x=w*p[a+k]+s*p[b+k]+t*p[c+k];
    if(!Number.isFinite(x)||cuts.some(v=>Math.abs(x-v)<=eps))return null;
    cuts.push(x);
  }
  return cuts.length%2===0?cuts:null;
}
function crossParity(cuts,x){
  if(cuts===null)return null;
  let right=0;
  for(const cut of cuts){
    if(Math.abs(cut-x)<=eps)return null;
    if(cut>x)right++;
  }
  return right%2;
}
function check(mesh,point,cachedX){
  const answers=[];
  for(let k=0;k<3&&answers.length<2;k++){
    const cuts=k===0&&cachedX!==undefined?cachedX:line(mesh,k,point[(k+1)%3],point[(k+2)%3]);
    const b=crossParity(cuts,point[k]);
    if(b!==null)answers.push(b);
  }
  // A shear rotates the ray direction without moving the query off the tested point.
  for(const [a,b] of [[.347,-.589],[-.731,.217]]){
    if(answers.length>=2)break;
    const p=[];
    for(let j=0;j<mesh.p.length;j+=3){
      const x=mesh.p[j]-point[0];
      p.push(x,mesh.p[j+1]-point[1]+a*x,mesh.p[j+2]-point[2]+b*x);
    }
    const answer=crossParity(line({p,f:mesh.f},0,0,0),0);
    if(answer!==null)answers.push(answer);
  }
  if(answers.length!==2||answers[0]!==answers[1])return 'unresolved';
  return answers[0]?'inside':'outside';
}
function classify(v,n,point){
  return check(closed(v,n),point);
}
function run({profile,poses,n,dims,originMm,stepMm,indices}){
  const [nx,ny,nz]=dims,mm=profile.stature/640,step=stepMm/mm;
  const pivot=m.shape(profile,m.standing()).spine.o;
  const lowCorner=m.sub(m.add(pivot,m.mul(originMm,1/mm)),m.mul(dims,step/2));
  const active=Array.from({length:ny*nz},()=>[]);
  for(const i of indices)active[Math.floor(i/nx)].push(i%nx);
  const eligible=new Set(),inside=new Set(),unresolved=new Set();
  const counts={inside:0,outside:0,unresolved:0};
  let tubes=0;
  for(const pose of poses){
    const g=m.shape(profile,pose||m.standing());
    if(m.len(m.sub(g.spine.o,pivot))>eps)throw Error('Changed hinge');
    for(const part of m.figure(g,n,.5,true).body){
      tubes++;
      const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
      const positions=[];
      for(let j=0;j<part.positions.length;j++){
        const k=j%3,x=(part.positions[j]-lowCorner[k])/step;
        lo[k]=Math.min(lo[k],x);hi[k]=Math.max(hi[k],x);
        positions.push(x);
      }
      if(!lo.concat(hi).every(Number.isFinite))throw Error('Invalid tube');
      const first=lo.map(x=>Math.max(0,Math.ceil(x-1e-7)));
      const end=hi.map((x,k)=>Math.min(dims[k],Math.floor(x+1e-7)));
      if(first.some((a,k)=>a>=end[k]))continue;
      let mesh;
      for(let z=first[2];z<end[2];z++)for(let y=first[1];y<end[1];y++){
        let cuts;
        for(const x of active[y+ny*z]){
          if(x<first[0]||x>=end[0])continue;
          if(!mesh)mesh=closed({positions,indices:part.indices},n);
          if(cuts===undefined)cuts=line(mesh,0,y+.5,z+.5);
          const i=x+nx*(y+ny*z);
          eligible.add(i);
          const result=check(mesh,[x+.5,y+.5,z+.5],cuts);
          counts[result]++;
          if(result==='inside')inside.add(i);
          if(result==='unresolved')unresolved.add(i);
        }
      }
    }
  }
  const sorted=s=>[...s].sort((a,b)=>a-b);
  return {shape:profile.id,n,poses:poses.length,tubes,counts,
          eligible:sorted(eligible),inside:sorted(inside),unresolved:sorted(unresolved)};
}
module.exports={classify,run};
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(require('node:fs').readFileSync(0,'utf8')))));
