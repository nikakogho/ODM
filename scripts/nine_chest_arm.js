'use strict';
// Compare the actual trunk triangles at band height, in the tilted torso frame.
const fs=require('node:fs'), m=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const {poses}=require('../project/rig-poses'), {drawing}=require('./nine_boxes');
const {crossingFaces}=require('./rig_audit'), {inspect}=require('./chest_turn');
const {chest}=require('../desk/chest-rim');
const height=(s,p)=>m.dot(m.sub(p,s.o),s.y);

// Clip without closing the cuts. Preserve shared edges, and split polygons
// only within the source triangle so non-planar quads keep their diagonals.
function slab(mesh,s,lo,hi){
  if(!(hi>lo))throw Error('Empty height range');
  const points=[], levels=[], cuts=new Map(), indices=[];
  function push(p){
    levels.push(height(s,p));
    return points.push(p)-1;
  }
  for(let i=0;i<mesh.positions.length;i+=3)push(mesh.positions.slice(i,i+3));
  function clip(poly,bound,sign){
    const out=[];
    for(const [j,a] of poly.entries()){
      const b=poly[(j+1)%poly.length];
      const da=sign*(levels[a]-bound), db=sign*(levels[b]-bound);
      if(da>=-1e-9)out.push(a);
      if((da>1e-9&&db< -1e-9)||(da< -1e-9&&db>1e-9)){
        const key=[sign,Math.min(a,b),Math.max(a,b)].join('/');
        if(!cuts.has(key))cuts.set(key,push(m.mix(points[a],points[b],da/(da-db))));
        out.push(cuts.get(key));
      }
    }
    return out;
  }
  for(let i=0;i<mesh.indices.length;i+=3){
    const poly=clip(clip(mesh.indices.slice(i,i+3),lo,1),hi,-1);
    for(let k=1;k<poly.length-1;k++)indices.push(poly[0],poly[k],poly[k+1]);
  }
  return {name:mesh.name,positions:points.flat(),indices};
}
function classify(arm,trunk,s,local,whole){
  const hit=part=>!!crossingFaces(arm,[part]).length;
  const at=(lo,hi)=>hit(slab(trunk,s,lo,hi));
  const full=hit(trunk), band=at(...whole), near=at(...local);
  const above=at(local[1],Infinity), below=at(-Infinity,local[0]);
  if((near&&!band)||(band&&!full)||full!==(near||above||below))throw Error('Unresolved clipped crossing');
  return {near,band,above,below,full};
}
function check(scene,g){
  const {flags,pairs}=inspect(scene);
  const part=name=>scene.body.find(v=>v.name===name);
  const belt=chest(scene), trunk=part('Trunk'), arms={};
  const [a,b]=['L','R'].map(side=>part(side+' thigh'));
  const thighs=!!crossingFaces(a,[b]).length;
  for(const side of ['L','R']){
    const arm=part(side+' arm'), faces=crossingFaces(belt,[arm]);
    if(!!faces.length!==pairs.includes('Chest / '+arm.name))throw Error('Changed chest hit');
    if(!faces.length)continue;
    const width=belt.positions.length/12;
    if(!Number.isInteger(width))throw Error('Expected four rows');
    const columns=new Set(faces.flatMap(i=>belt.indices.slice(i*3,i*3+3).map(j=>j%width)));
    const all=[],local=[];
    for(let j=0;j<4*width;j++){
      const y=height(g.spine,belt.positions.slice(3*j,3*j+3));
      all.push(y);
      if(columns.has(j%width))local.push(y);
    }
    const span=ys=>[Math.min(...ys),Math.max(...ys)];
    if(Math.max(...all)>=g.U)throw Error('Band reaches shoulder origin');
    arms[side]=classify(arm,trunk,g.spine,span(local),span(all));
  }
  return {thighs,flags,arms};
}
function run(p,frames){
  const result={};
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    result[n]=frames.map(q=>check(drawing(p,q,n,w,.5),m.shape(p,q)));
  }
  return result;
}
if(require.main===module){
  const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
  const frames=[m.standing(),poses.find(p=>p.id==='right-step'),...turns];
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,frames))));
}
module.exports={slab,classify,check};
