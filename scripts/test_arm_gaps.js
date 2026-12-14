'use strict';
const assert=require('node:assert/strict');
const {point,pair,gap,near}=require('./arm_gaps');
const {tree}=require('./waist_route'),{triangle,hits}=require('./torso_routes');
const {add,mul,sub,dot}=require('../desk/rig-model');
const close=(a,b,eps=1e-7)=>assert.ok(Math.abs(a-b)<eps,a+' vs '+b);
const f=triangle([0,0,0],[4,0,0],[0,4,0]);
close(gap([1,1,3],[1,1,-2],f),0);
close(gap([-1,1,2],[5,1,2],f),2);
close(gap([-2,-1,0],[-2,-1,0],f),Math.sqrt(5));
close(gap([1,1,3],[1,1,3],f),3);
close(gap([2,2,1],[1,1,5],f),1);
close(gap([3,3,0],[4,4,0],f),Math.sqrt(2));
close(pair([0,0,0],[0,0,0],[0,0,1],[0,0,3]),1);
close(pair([-1,0,0],[1,0,0],[0,1,3],[0,-1,3]),3);
close(pair([1,0,0],[5,0,0],[2,1,0],[3,1,0]),1);
let seed=315;
const scalar=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296-.5)*100;
const xyz=()=>[scalar(),scalar(),scalar()];
// Independent point-to-face distance, minimized along the segment by convex search.
function reference(a,b,face){
  const at=t=>{
    const p=add(a,mul(sub(b,a),t));
    if(face.p.every((v,k)=>dot(face.inward[k],sub(p,v))>=0))
      return Math.abs(dot(face.n,sub(p,face.p[0])));
    return Math.min(...face.p.map((x,i)=>point(p,x,face.p[(i+1)%3])));
  };
  let lo=0,hi=1;
  for(let i=0;i<75;i++){
    const u=(2*lo+hi)/3,v=(lo+2*hi)/3;
    if(at(u)<at(v))hi=v;else lo=u;
  }
  return at(.5*(lo+hi));
}
const faces=Array.from({length:45},()=>triangle(xyz(),xyz(),xyz()));
const index=tree(faces);
for(let i=0;i<300;i++){
  const a=xyz(),b=xyz(),t=faces[i%faces.length];
  close(gap(a,b,t),reference(a,b,t));
  assert.equal(gap(a,b,t)<1e-7,hits(a,b,t));
  const expected=Math.min(...faces.map(f=>gap(a,b,f)));
  for(const cap of [5,31,100])close(near(index,a,b,cap),Math.min(cap,expected));
  close(gap(a,b,t),gap(b,a,t));
}
const {split}=require('./fixed_bends');
const control={low:[[-355,0,0],[355,0,0]],high:[[-390,300,39],[390,300,39]],
  anchors:[[-740,3330,340],[740,3330,340]],wall:5000,normal:[0,0,1]};
const template={rear:[[-135,-27,-98],[135,-27,-98]]};
for(const row of require('../project/fixed-bends.json').cases['60'].rows){
  const path=split(template,control,row);
  assert.deepEqual(path.segments.map(s=>s[2]),[1,2,4,1,2,4]);
  for(const side of [0,1]){
    const [link,first,end]=path.segments.slice(3*side,3*side+3);
    assert.deepEqual(link[0],template.rear[side]);
    assert.deepEqual(link[1],first[0]);
    assert.deepEqual(first[1],end[0]);
    assert.deepEqual(end[1],control.high[side]);
    close(Math.hypot(...sub(first[0],first[1])),3*Math.hypot(...sub(end[1],end[0])));
  }
}
console.log('Arm gap tests passed for 300 comparisons, 900 tree searches and 12 path splits');
