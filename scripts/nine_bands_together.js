'use strict';
// Matched thigh-only, waist-only and paired edits on the same virtual mannequin.
const fs=require('node:fs'), m=require('../desk/rig-model'), bands=require('../desk/rig-bands');
const {waist}=require('../desk/waist-rims'), {reference}=require('../desk/belt-curve');
const thigh=require('./nine_thigh_edge'), belt=require('./nine_waist_arm'), chest=require('./nine_chest_dip');
const boxes=require('./nine_boxes'), {repose}=require('./nine_chest_angles'), {poses}=require('../project/rig-poses');
const {audit,crossingFaces}=require('./rig_audit');
const step=poses.find(v=>v.id==='right-step'), flat=boxes.layout('flat');
if(!step||flat.length!==9||boxes.collisionPairs(flat).length)throw Error('Unexpected inputs');

function measure(p,q,scene,items){
  // The thigh screen already checks both thigh bands against the waist, as
  // well as chest versus waist. Use the waist study's naming for the former.
  const row=thigh.measure(p,q,scene,items), belt=waist(scene), checks=audit([belt],[]);
  if(checks.degenerate.length)throw Error('Degenerate waist');
  if(checks.self.length){
    row.fold.push('Waist');
    row.harness.push('Waist / fold');
  }
  for(const k of row.extra){
    const [name,target]=k.split(' / ');
    row.harness.push(target==='Waist'?'Waist / '+name:k);
  }
  for(const z of scene.zones.filter(bands.primary)){
    if(z!==belt&&z.name!=='Chest'&&!z.name.endsWith('thigh band')&&crossingFaces(belt,[z]).length)
      row.harness.push('Waist / '+z.name);
  }
  return row;
}

function variants(scene,g,ref){
  const a=thigh.dip(scene,g), b=belt.change(scene,g,ref,9), both=belt.change(a.changed,g,ref,9);
  if(both.scene.body!==scene.body||both.scene.panels!==scene.panels)throw Error('Changed shared geometry');
  const w=waist(b.scene);
  for(const [i,z] of both.scene.zones.entries()){
    if(z.name==='Waist'){
      if(z.positions.length!==w.positions.length||z.positions.some((v,k)=>v!==w.positions[k]))
        throw Error('Waist changed with thigh contour');
    }else if(z!==a.changed.zones[i])throw Error('Unexpected second edit');
  }
  return {before:a.changed, waist:b.scene, after:both.scene, error:Math.max(a.joinError,b.error,both.error)};
}

function screen(p,turns){
  const depth=boxes.setting(p)+10, items=boxes.place(flat,depth), out={depth,error:0};
  for(const n of [28,56]){
    const w=reference(p,n), ref=belt.reference(p,n), stand=m.standing();
    const base=boxes.drawing(p,stand,n,w,.5), closer=repose(base,p,n,-5);
    out[n]=[stand,step,...turns,closer.q].map(q=>{
      const old=q===closer.q?closer.scene:q===stand?base:boxes.drawing(p,q,n,w,.5);
      const g=m.shape(p,q), {scene}=chest.change(old,g,10.5);
      const {before,waist,after,error}=variants(scene,g,ref);
      out.error=Math.max(out.error,error);
      return {thighs:thigh.trace(scene).thighs,before:measure(p,q,before,items),
              waist:measure(p,q,waist,items),after:measure(p,q,after,items)};
    });
  }
  return out;
}
if(require.main===module){
  const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>screen(p,turns))));
}
module.exports={variants,measure,screen};
