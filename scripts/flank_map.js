'use strict';
// The complete torso frame, including the region between the earlier boxes.
// Mirror x because the two members of a pair always move together.
const m=require('../desk/rig-model'),bands=require('../desk/rig-bands'),front=require('./belt_front');
const {profiles}=require('../project/rig-profiles');
const size=[310,570,770],count=size.reduce((a,b)=>a*b);
const buffer=()=>Buffer.alloc(Math.ceil(count/8));
function mark(bits,i,j,k){
  const idx=(i*size[1]+j)*size[2]+k;
  bits[idx>>>3]|=1<<(idx&7);
}
function stamp(bits,x,y,z){
  x=Math.abs(x);
  y+=150;z+=420;
  if(x>=310||y<0||y>=570||z<0||z>=770)return;
  if(Math.abs(x-Math.round(x))<1e-5||Math.abs(y-Math.round(y))<1e-5||Math.abs(z-Math.round(z))<1e-5)return;
  mark(bits,Math.floor(x),Math.floor(y),Math.floor(z));
}
function surface(p,n,frames){
  const bits=buffer(),ref=front.reference(p,n),scale=p.stature/640;
  for(const q of frames){
    const scene=front.scenes(p,q,n,ref,[13.5])['13.5'],s=m.shape(p,q).spine;
    for(const part of [...scene.body,...scene.panels,...scene.zones.filter(bands.primary)]){
      const a=part.positions,seen=new Uint8Array(a.length/3);
      for(const v of part.indices){
        if(seen[v])continue;
        seen[v]=1;
        const i=v*3,d=m.sub([a[i],a[i+1],a[i+2]],s.o);
        stamp(bits,scale*m.dot(d,s.x),scale*m.dot(d,s.y),scale*m.dot(d,s.z));
      }
    }
  }
  return bits;
}
// In standing, each central body mesh consists of horizontal rings.
// Slice the actual triangles at half millimetres and fill a point only
// between the two sides of the same mesh. End rings remain open.
function fillSection(bits,points){
  const ymin=Math.min(...points.map(p=>p[1])),ymax=Math.max(...points.map(p=>p[1]));
  if(ymin===ymax)return;
  for(let j=Math.max(0,Math.ceil(ymin+149.5));j<570&&j-149.5<ymax;j++){
    const y=j-149.5,cuts=[];
    for(let i=0;i<3;i++){
      const a=points[i],b=points[(i+1)%3];
      if((a[1]>y)!==(b[1]>y))cuts.push(m.mix(a,b,(y-a[1])/(b[1]-a[1])));
    }
    if(cuts.length!==2)continue;
    let [a,b]=cuts;
    if(a[2]>b[2])[a,b]=[b,a];
    for(let k=Math.max(0,Math.ceil(a[2]+419.5));k<770&&k-419.5<b[2];k++){
      const z=k-419.5,x=a[0]+(b[0]-a[0])*(z-a[2])/(b[2]-a[2]);
      // Each positive-x half of these aligned rings is a single-valued
      // function of z at fixed y. The negative half reaches at least x=0.
      for(let i=0;i<310&&i+.5<x-1e-5;i++)mark(bits,i,j,k);
    }
  }
}
function interior(p,n){
  const bits=buffer(),q=m.standing(),s=m.shape(p,q).spine,scale=p.stature/640;
  const parts=front.scenes(p,q,n,front.reference(p,n),[13.5])['13.5'].body;
  for(const key of ['Trunk','Pelvis','Neck','Head']){
    const part=parts.find(v=>v.name===key);
    const points=[],a=part.positions;
    for(let i=0;i<a.length;i+=3)points.push(m.mul(m.sub([a[i],a[i+1],a[i+2]],s.o),scale));
    const f=part.indices;
    for(let i=0;i<f.length;i+=3)fillSection(bits,[points[f[i]],points[f[i+1]],points[f[i+2]]]);
  }
  return bits;
}
if(require.main===module){
  const {id,n,frames,solid}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
  const p=profiles.find(p=>p.id===id);
  const poses=frames||[m.standing(),...require('../project/rig-poses').poses];
  process.stdout.write(solid?interior(p,n):surface(p,n,poses));
}
module.exports={surface,interior,stamp,size,buffer};
