'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const rims=require('../desk/waist-rims'),boxes=require('./nine_boxes');
const dip=require('./nine_chest_dip'),angles=require('./nine_chest_angles');
const bands=require('../desk/rig-bands'),panels=require('../desk/rig-panels');
const chest=require('../desk/chest-rim');
const {crossingFaces,audit}=require('./rig_audit'),{poses}=require('../project/rig-poses');
const step=poses.find(p=>p.id==='right-step'),flat=boxes.layout('flat');
const arm=name=>/^[LR] (arm|forearm|hand|thumb)$/.test(name);
function locks(scene){
  const n=rims.waist(scene).positions.length/12;
  const matched=new Set(scene.matches.flat()),locked=new Set([...matched].map(i=>i%n));
  if(!Number.isInteger(n)||matched.size!==30)throw Error('Unexpected belt topology');
  return {n,matched,locked};
}
function trace(scene){
  const belt=rims.waist(scene),{n,locked}=locks(scene);
  const hits=[];
  for(const limb of scene.body.filter(v=>arm(v.name))){
    const ids=crossingFaces(belt,[limb]);
    if(!ids.length)continue;
    const faces=ids.map(i=>belt.indices.slice(3*i,3*i+3));
    function fixed(canMove){
      const indices=faces.filter(f=>!f.some(canMove)).flat();
      return !!indices.length&&!!crossingFaces({...belt,indices},[limb]).length;
    }
    hits.push({pair:'Waist / '+limb.name,lower:ids.some(i=>i<2*n),
      middle:ids.some(i=>i>=2*n&&i<4*n),upper:ids.some(i=>i>=4*n),
      locked:fixed(i=>!locked.has(i%n)),lockedTop:fixed(i=>i>=2*n&&!locked.has(i%n)),
      upperEnds:fixed(i=>i>=2*n&&!scene.matches.flat().includes(3*n+i%n))});
  }
  return hits;
}
// Freeze the original waist columns and use the chest comparison's lateral
// taper. The lower rows, all attachments and the pose-dependent body stay put.
function reference(p,n){
  const q=m.standing(),g=m.shape(p,q);
  const raw=panels.simulate(p,q,'wrap',{iterations:12,resolution:n,...bands.combined});
  const {replacement,matches}=rims.grid(raw,g),size=replacement.positions.length/12;
  const weights=Array.from({length:size},(_,i)=>{
    const x=rims.vertex(replacement,i)[0], t=m.clamp((Math.abs(x)/(Math.max(g.W,g.P)+6.1)-.8)/.2);
    return t*t*(3-2*t);
  });
  if(matches.flat().some(i=>i>=3*size&&weights[i%size]))throw Error('Upper attachment would move');
  return {replacement,weights};
}
function change(scene,g,ref,amount){
  const belt=rims.waist(scene),{n,matched}=locks(scene),{replacement,weights}=ref;
  if(weights.length!==n||![0,9].includes(amount))throw Error('Changed alternative');
  const raw=replacement.positions.slice();
  for(let i=2*n;i<4*n;i++)raw[3*i+1]-=amount*weights[i%n];
  const upper=bands.deform({zones:[{...replacement,positions:raw}],panels:[]},g).zones[0];
  const positions=belt.positions.slice();
  for(let i=2*n;i<4*n;i++){
    const fixed=!amount||!weights[i%n];
    for(let k=3*i;k<3*i+3;k++){
      if(fixed&&Math.abs(positions[k]-upper.positions[k])>1e-9)throw Error('Control differs');
      if(!fixed)positions[k]=upper.positions[k];
    }
  }
  for(const i of matched)for(let k=3*i;k<3*i+3;k++)
    if(positions[k]!==belt.positions[k])throw Error('Moved a join');
  const revised={...belt,positions};
  const next={...scene,zones:scene.zones.map(z=>z===belt?revised:z)};
  return {scene:next,error:Math.max(rims.check(next),chest.check(next))};
}
function measure(p,q,scene,items){
  const result=dip.measure(p,q,scene,items),belt=rims.waist(scene);
  const test=audit([belt],[]);
  if(test.degenerate.length)throw Error('Degenerate belt');
  if(test.self.length){
    result.harness.push('Waist / fold');
    result.fold.push('Waist');
  }
  for(const v of scene.zones.filter(bands.primary)){
    if(v!==belt&&v.name!=='Chest'&&crossingFaces(belt,[v]).length)result.harness.push('Waist / '+v.name);
  }
  result.waistArm=result.harness.filter(k=>k.startsWith('Waist / ')&&arm(k.slice(8)));
  return result;
}
function run(p,turns){
  const depth=boxes.setting(p)+10, items=boxes.place(flat,depth),out={depth,error:0},standing=m.standing();
  for(const n of [28,56]){
    const w=curve.reference(p,n),ref=reference(p,n);
    const base=boxes.drawing(p,standing,n,w,.5);
    const closer=angles.repose(base,p,n,-5);
    out[n]=[standing,step,...turns,closer.q].map(q=>{
      const old=q===closer.q?closer.scene:q===standing?base:boxes.drawing(p,q,n,w,.5);
      const g=m.shape(p,q),{scene}=dip.change(old,g,10.5);
      const control=change(scene,g,ref,0),next=change(scene,g,ref,9);
      out.error=Math.max(out.error,control.error,next.error);
      const before=measure(p,q,control.scene,items),after=measure(p,q,next.scene,items),hits=trace(scene);
      if(hits.length!==before.waistArm.length||hits.some(x=>!before.waistArm.includes(x.pair)))
        throw Error('Changed arm trace');
      return {before,after,hits};
    });
  }
  return out;
}
if(require.main===module){
  const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,turns))));
}
module.exports={locks,trace,reference,change,run};
