'use strict';

// Surface intersections in the illustration only. Never interpret scene units as mm.
const {writeFileSync}=require('node:fs');
const motion=require('../desk/body-motion');
const {audit,EPS}=require('../desk/fit-intersections');
const {plan,challenge,ratios}=require('../project/body-motion.json');
const {profiles}=require('../project/body-sizes.json');
const ref=profiles.find(p=>p.id==='middle');
const pairs={
  chest:['Chest zone','Body'],
  left:['L thigh zone','L upper leg'],
  right:['R thigh zone','R upper leg']
};
const layouts=['fixed','free','half','linked','fit'];

// body-map.shape appends two fan centres after its 40-point rings.
// Remove the fans from both meshes even after they rotate out of horizontal.
function shell(part){
  const n=40, vertices=part.positions.length/3-2, rings=vertices/n;
  if(!Number.isInteger(rings)||rings<2)throw Error('Unexpected contour topology');
  const indices=[], fans=[0,0];
  for(let i=0;i<part.indices.length;i+=3){
    const face=part.indices.slice(i,i+3),[a,b,c]=face;
    if(face.every(k=>k<vertices)){indices.push(...face);continue;}
    const end=a-vertices;
    if(![0,1].includes(end)||[b,c].some(k=>Math.floor(k/n)!==end*(rings-1)))
      throw Error('Unexpected cap topology');
    fans[end]++;
  }
  if(fans.some(k=>k!==n)||indices.length!==6*n*(rings-1))throw Error('Incomplete contours');
  return {...part,indices};
}

function probe(parts,[zone,body],coreOnly=false){
  const band=shell(parts.get(zone)),target=shell(parts.get(body));
  if(coreOnly){
    // Compare just the central strip bounded by the two outer rings.
    // Each visible band has four rings, with 2 x 40 triangles per strip.
    if(band.indices.length!==3*80*3)throw Error('Expected four band contours');
    band.indices=band.indices.slice(80*3,160*3);
    if(band.indices.some(k=>k<40||k>=120))throw Error('Unexpected bevel order');
  }
  const result=audit([band,{...target,group:'Torso'}]);
  const hit=result.contacts[0];
  return [hit?.crossing||0,hit?.touching||0,hit?.coplanar||0];
}

function checkScene(scene,coreOnly=false){
  const parts=new Map(scene.map(p=>[p.name,p]));
  if(parts.size!==scene.length)throw Error('Duplicate part name');
  return Object.fromEntries(Object.entries(pairs).map(([k,pair])=>[k,probe(parts,pair,coreOnly)]));
}

function sample(profile,pose,layout,coreOnly=false){
  const size=motion.proportions(profile,ref);
  const results=motion.evaluate(pose,size,layout,ratios);
  return checkScene(motion.scene(pose,size,results),coreOnly);
}

function count(samples){
  const n=cond=>samples.filter(cond).length;
  const torso=r=>r.chest[0]>0, left=r=>r.left[0]>0, right=r=>r.right[0]>0;
  return {samples:samples.length,chest:n(torso),left:n(left),right:n(right),
    eitherThigh:n(r=>left(r)||right(r)),any:n(r=>torso(r)||left(r)||right(r)),
    touching:n(r=>Object.values(r).some(v=>v[1])),
    coplanar:n(r=>Object.values(r).some(v=>v[2]))};
}

function analyze(poses,coreOnly){
  const results={};
  for(const layout of layouts){
    const cases=profiles.map(p=>({profile:p.id,checks:poses.map(pose=>sample(p,pose,layout,coreOnly))}));
    const at=i=>cases.map(c=>c.checks[i]);
    results[layout]={
      keys:count(cases.flatMap(c=>c.checks.slice(0,-1))),
      challenge:count(at(poses.length-1)),
      byPose:poses.map((_,i)=>count(at(i))),
      cases
    };
  }
  return results;
}

function generate(){
  const poses=[...plan.poses_deg,challenge];
  return {scope:'Surface-only check. Repeated stand included in keys. No containment, fit or motion inference.',
    epsilonSceneUnits:EPS,pairs,poseLabels:poses.map(p=>p.label),
    trianglePairColumns:['crossing','touching','coplanar'],
    results:analyze(poses,false),coreOnly:analyze(poses,true)};
}
if(require.main===module){
  const data=generate();
  const text=JSON.stringify(data,null,2).replace(/\[\s+(\d+),\s+(\d+),\s+(\d+)\s+\]/g,'[$1, $2, $3]');
  writeFileSync(__dirname+'/../project/body-crossings.json',text+'\n');
}
module.exports={shell,probe,checkScene,sample,count,generate};
