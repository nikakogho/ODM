'use strict';
const m=require('../desk/rig-model'),rims=require('../desk/waist-rims'),curve=require('../desk/belt-curve');
const carried=require('../desk/carried'),bands=require('../desk/rig-bands');
const map=require('./belt_map'),source=require('./shoulder_map'),motion=require('./panel_motion');
const {audit}=require('./rig_audit'),prior=require('../project/belt-map');
const {resolutions}=map,{heights}=curve,{fixed}=source;
function replay(p,frames){
  const refs={};
  for(const n of resolutions)refs[n]={weights:curve.reference(p,n),
    boxes:fixed.reference(p,map.make(p,m.standing(),n).scene)};
  return frames.map(([clip,group,q])=>{
    const row={profile:p.id,clip,group};
    for(const n of resolutions){
      const {scene}=map.make(p,q,n),slots=row[n]={};
      const boxes=fixed.follow(refs[n].boxes,fixed.sample(scene),fixed.scale(p),true);
      const body=source.targets(scene.body),panels=source.targets(scene.panels);
      const other=source.targets(scene.zones.filter(z=>bands.primary(z)&&z.name!=='Waist'));
      for(const h of heights){
        const belt=rims.waist(curve.change(scene,refs[n].weights,h));
        const flags=audit([belt],[]);
        if(flags.degenerate.length)throw Error('Invalid belt');
        slots[h]={body:Object.keys(map.trace(belt,body)),panels:Object.keys(map.trace(belt,panels)),
          bands:Object.keys(map.trace(belt,other)),fold:flags.self,
          gear:boxes.filter(box=>carried.crosses(box,belt)).map(box=>box.name)};
      }
    }
    return row;
  });
}
function summary(rows){
  const result={n:rows.length};
  for(const n of resolutions){
    const out=result[n]={};
    for(const h of heights){
      const stats=out[h]={};
      for(const key of ['body','panels','bands','fold','gear']){
        const before=rows.map(r=>r[n][0][key]),after=rows.map(r=>r[n][h][key]);
        const added=after.map((a,i)=>a.filter(v=>!before[i].includes(v)));
        const cleared=before.map((a,i)=>a.filter(v=>!after[i].includes(v)));
        stats[key]={total:after.filter(a=>a.length).length,pairs:source.count(after),
          added:added.filter(a=>a.length).length,addedNames:source.count(added),
          cleared:cleared.filter(a=>a.length).length,clearedNames:source.count(cleared)};
      }
    }
  }
  return result;
}
function verify(row,expected){
  if(row.n!==expected.n)throw Error('Schedule mismatch');
  for(const n of resolutions){
    const control=row[n][0].body;
    if(control.total!==expected[n].total)throw Error('Changed waist total');
    for(const [name,d] of Object.entries(expected[n].parts))
      if(control.pairs[name]!==d.count)throw Error('Changed waist contact');
  }
}
function viewer(){
  const rows=source.profiles.flatMap(p=>replay(p,[m.standing(),...source.poses].map(q=>['viewer',q.id,q])));
  const standing=summary(rows.filter(r=>r.group==='stand')),moving=summary(rows.filter(r=>r.group!=='stand'));
  verify(standing,prior.viewer.standing);verify(moving,prior.viewer.moving);
  return {standing,moving};
}
function combine(parts){return motion.combine(parts,summary,verify,prior)}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={replay,summary,verify,viewer,combine};
