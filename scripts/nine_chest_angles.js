'use strict';
// Standing virtual geometry. Repose arms only. Nothing else is refit to the new pose.
const fs=require('node:fs'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),curve=require('../desk/belt-curve'),rim=require('../desk/chest-rim');
const {crossingFaces}=require('./rig_audit'), boxes=require('./nine_boxes');
const dip=require('./nine_chest_dip'),arm=require('./nine_chest_arm');
const flat=boxes.layout('flat'), angles={original:0,closer:-5,wider:5};
const limb=name=>/^[LR] (arm|forearm|hand|thumb)$/.test(name);

function repose(base,p,n,angle){
  const q=m.armPose(angle),g=m.shape(p,q), figure=m.figure(g,n);
  assert.equal(base.body.length,figure.body.length);
  let moved=0;
  const body=base.body.map((v,i)=>{
    const x=figure.body[i];
    assert.equal(x.name,v.name);
    if(!angle||!limb(v.name)){
      assert.deepEqual(x,v);
      return v;
    }
    assert.deepEqual(x.indices,v.indices);
    assert.ok(x.positions.some((z,k)=>Math.abs(z-v.positions[k])>1e-8));
    moved++;
    return x;
  });
  assert.equal(moved,angle?8:0);
  return {q,g,scene:{...base,body}};
}

function mannequin(scene,g,harness){
  const part=name=>scene.body.find(v=>v.name===name);
  const trunk=part('Trunk'), belt=rim.chest(scene);
  const levels=[];
  for(let i=0;i<belt.positions.length;i+=3){
    levels.push(m.dot(m.sub(belt.positions.slice(i,i+3),g.spine.o),g.spine.y));
  }
  const cut=arm.slab(trunk,g.spine,Math.min(...levels),Math.max(...levels));
  const hits=arm.check(scene,g).arms, out={};
  for(const side of ['L','R']){
    const upper=part(side+' arm'),hit=hits[side];
    const atBand=!!crossingFaces(upper,[cut]).length;
    const anywhere=!!crossingFaces(upper,[trunk]).length;
    assert.equal(!!hit,harness.includes('Chest / '+side+' arm'));
    if(hit){
      assert.equal(hit.band,atBand);
      assert.equal(hit.full,anywhere);
    }
    if(atBand&&!anywhere)throw Error('Inconsistent arm/trunk cut');
    out[side]={anywhere,atBand,hit:!!hit,atColumns:!!hit?.near};
  }
  return out;
}

function screen(p){
  const depth=boxes.setting(p)+10,items=boxes.place(flat,depth);
  const out={depth};
  for(const n of [28,56]){
    const base=boxes.drawing(p,m.standing(),n,curve.reference(p,n),.5);
    const deeper=dip.change(base,m.shape(p,m.standing()),10.5).scene;
    out[n]={};
    for(const [key,angle] of Object.entries(angles)){
      const {q,g,scene}=repose(base,p,n,angle);
      const variants={before:scene,after:{...deeper,body:scene.body}};
      const row=out[n][key]={};
      for(const [k,drawing] of Object.entries(variants)){
        const check=dip.measure(p,q,drawing,items);
        row[k]={...check,mannequin:mannequin(drawing,g,check.harness)};
      }
    }
  }
  return out;
}
if(require.main===module){
  const tasks=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(screen)));
}
module.exports={screen,repose,angles};
