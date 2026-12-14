'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const {resize}=require('./rig_arms'),{audit}=require('./rig_audit');
const sides=28;
const directions={closer:-5,original:0,wider:5};

function standing(degrees){
  const q=m.standing();
  if(!degrees)return q;
  const angle=Math.atan(.26)+degrees*Math.PI/180;
  for(const [side,s] of [['left',-1],['right',1]])
    q[side].upperArm=[s*Math.sin(angle),-Math.cos(angle),0];
  return q;
}

// Use the existing mid-arm mesh ring. This is a drawing proxy only.
function ringLength(mesh,axis){
  const p=mesh.positions;
  for(let i=0;i<p.length;i+=3*sides){
    const point=j=>p.slice(i+3*j,i+3*j+3);
    if(Math.abs(m.dot(m.sub(point(0),axis.o),axis.y)+49)>1e-7)continue;
    let length=0;
    for(let j=0;j<sides;j++)length+=m.len(m.sub(point(j),point((j+1)%sides)));
    return length;
  }
  throw Error('Mid-arm ring missing');
}

// In these symmetric upright poses both inner arm columns lie at z = 0.
// Test the lateral span of the trunk at the chest centre, away from the shoulder.
function inside(mesh,g,sign){
  const p=mesh.positions,height=g.spine.o[1]+g.H;
  const stride=3*sides;
  let edge=Infinity;
  for(let i=3*(sign===1?21:7);i+stride<p.length;i+=stride){
    const j=i+stride;
    if(Math.abs(p[i+2])+Math.abs(p[j+2])>1e-7)throw Error('Non-coronal arm');
    if((p[i+1]-height)*(p[j+1]-height)>0)continue;
    const t=(height-p[i+1])/(p[j+1]-p[i+1]);
    edge=Math.min(edge,sign*(p[i]+t*(p[j]-p[i])));
  }
  if(!Number.isFinite(edge))return null;
  if(edge<0)throw Error('Arm lies across midline');
  return edge<g.A-1e-7;
}

function inspect(scene,g,factor,tapered){
  const arms=g.sides.map(({side,arm,s})=>{
    const mesh=scene.body.find(v=>v.name===side+' arm');
    return resize(mesh,arm,factor);
  });
  const chest=scene.zones.find(v=>v.name==='Chest');
  const hits=audit(arms,[chest]);
  if(hits.degenerate.length||hits.body.length===1)throw Error('Expected symmetric arms');
  const [l,r]=arms.map((a,i)=>inside(a,g,g.sides[i].s));
  if(l!==r)throw Error('Asymmetric torso span');
  const next=audit(arms,[tapered]);
  if(next.degenerate.length||next.body.length===1)throw Error('Asymmetric tapered band');
  return {hit:hits.body.length===2,inside:l,taper:next.body.length===2};
}

function check(p,medianRatio){
  if(!(p.flexed>0&&medianRatio>0&&p.stature>0))throw Error('Invalid arm data');
  const row={};
  for(const [key,degrees] of Object.entries(directions)){
    const q=standing(degrees),g=m.shape(p,q);
    // The same unmodified body is shared by both chest drawings.
    const raw={...m.figure(g),panels:[]},scene=bands.deform(raw,g);
    const tapered=bands.deform(raw,g,true).zones.find(v=>v.name==='Chest');
    const other=scene.body.filter(v=>!v.name.endsWith(' arm'));
    const check=audit([tapered],other);
    row[key+'Other']={body:!!check.body.length,fold:!!check.self.length,degenerate:!!check.degenerate.length};
    if(audit([scene.zones.find(v=>v.name==='Chest')],other).body.length)
      throw Error('Original non-upper-arm crossing, review separately');
    const arm=scene.body.find(v=>v.name==='L arm');
    const model=ringLength(arm,g.sides[0].arm)*p.stature/640;
    if(key==='original')row.model=model;
    const relative=(p.flexed/p.stature)/medianRatio;
    const direct=p.flexed/model;
    const factors={original:1,relative,direct,median:direct/relative};
    row[key]=Object.fromEntries(Object.entries(factors).map(([name,k])=>[name,inspect(scene,g,k,tapered)]));
  }
  return row;
}

if(require.main===module){
  const {rows,medianRatio}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(rows.map(p=>check(p,medianRatio))));
}
module.exports={standing,check,ringLength,inspect,inside};
