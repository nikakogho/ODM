'use strict';
// Independent check using half-space clipping for prisms inside and outside
// the circular cross-section, with end planes clipped last.
const assert=require('node:assert/strict');

function prism(a,[x,y,z],outside){
  const count=32;
  const radius=outside?75.01:74.99*Math.cos(Math.PI/count);
  const shift=outside ? .01 : -.01;
  const planes=Array.from({length:count},(_,i)=>{
    const angle=2*Math.PI*i/count;
    return [Math.cos(angle),Math.sin(angle),0,radius];
  });
  planes.push([0,0,-1,shift],[0,0,1,54.9+shift]);
  for(let i=0;i<a.length;i+=9){
    let poly=[];
    for(let j=i;j<i+9;j+=3)poly.push([a[j]-x,a[j+1]-y,a[j+2]-z]);
    if(poly.every(v=>v[2]< -shift)||poly.every(v=>v[2]>54.9+shift))continue;
    for(const [u,v,w,c] of planes){
      const next=[];
      let prev=poly.at(-1),p=u*prev[0]+v*prev[1]+w*prev[2]-c;
      for(const point of poly){
        const d=point[0]*u+point[1]*v+point[2]*w-c;
        if((d>0)!==(p>0)){
          next.push(prev.map((r,k)=>r+(point[k]-r)*p/(p-d)));
        }
        if(d<=0)next.push(point);
        prev=point;p=d;
      }
      poly=next;
      if(!poly.length)break;
    }
    if(poly.length)return true;
  }
  return false;
}

function verify(a,pair){
  for(const v of pair){
    assert.ok(Math.abs(v[0])<75&&v[1]>=86&&v[1]<=352&&v[2]>=1&&v[2]<=29);
    assert.equal(prism(a,v,true),false);
  }
  const [x,y,z]=pair[1];
  assert.equal(prism(a,[-x,y,z],false),true);
  return true;
}
module.exports={verify,prism};
