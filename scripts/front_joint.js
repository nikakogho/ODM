'use strict';
// Reuse unchanged body and panel checks across shoulder variants in each drawing.
const fs=require('node:fs'),front=require('../desk/shoulder-front'),fixed=require('../desk/fixed');
const b=require('../desk/rig-bands'),m=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {audit}=require('./rig_audit'),source=require('./shoulder_map'),motion=require('./panel_motion');
const {controls}=require('./current_survey'),carried=require('../desk/carried');
const prior=require('../project/belt-joint'),{grids}=require('./shoulder_front');
const keys=['base','medium','one','half','two'];
function reference(p,n){
  const scene=source.make(p,m.standing(),n).scene;
  return {weights:curve.reference(p,n),boxes:fixed.reference(p,scene)};
}
function evaluate(p,q,n,ref){
  const {scene,g}=source.make(p,q,n);
  const current=curve.change(scene,ref.weights,prior.height);
  const common={...current,zones:current.zones.filter(z=>!z.name.endsWith(' yoke'))};
  const {panels,bands,opposite}=b.inspect(common);
  const harness=opposite||[panels,bands].some(a=>a.body.length||a.self.length||a.degenerate.length)||panels.other.length>0;
  const gear=fixed.inspect(common,g,ref.boxes,fixed.sample(common),'pivot',fixed.scale(p))
    .some(v=>v.body.length||v.harness.length);
  const rest={harness,gear};
  const boxes=fixed.follow(ref.boxes,fixed.sample(current),fixed.scale(p),true);
  const body=source.targets(current.body);
  const neighbors=source.targets([...current.panels,...common.zones.filter(b.primary)]);
  const result={};
  for(const key of keys){
    const strips=source.yokes(current).map(z=>front.move(z,g,key)),check=audit(strips,[]);
    if(check.degenerate.length)throw Error('Invalid shoulder');
    const pairs=targets=>strips.flatMap(z=>Object.keys(source.trace(z,targets)).map(v=>z.name+' / '+v));
    const contacts=pairs(body),adjacent=pairs(neighbors);
    const gear=rest.gear||boxes.some(box=>strips.some(z=>carried.crosses(box,z)));
    const fold=check.self.length>0,other=check.other.length>0;
    result[key]={harness:rest.harness||fold||contacts.length>0,gear,fold,other,contacts,adjacent};
  }
  return result;
}
function replay(p,frames){
  const refs=Object.fromEntries(grids.map(n=>[n,reference(p,n)]));
  return frames.map(([clip,group,q])=>({profile:p.id,clip,group,
    ...Object.fromEntries(grids.map(n=>[n,evaluate(p,q,n,refs[n])]))}));
}
function compare(rows){
  const count=f=>rows.filter(f).length;
  const out={n:rows.length};
  for(const k of keys){
    const value=out[k]={};
    for(const flag of ['harness','gear','fold','other']){
      value[flag]={total:count(r=>r[k][flag]),added:count(r=>r[k][flag]&&!r.medium[flag]),
        cleared:count(r=>!r[k][flag]&&r.medium[flag])};
    }
    for(const id of ['contacts','adjacent']){
      const hits=rows.map(r=>r[k][id]),extra=rows.map(r=>r[k][id].filter(x=>!r.medium[id].includes(x)));
      value[id]={total:hits.filter(h=>h.length).length,pairs:source.count(hits),
        added:extra.filter(a=>a.length).length,addedNames:source.count(extra)};
    }
  }
  return out;
}
function summary(rows){
  return {n:rows.length,...Object.fromEntries(grids.map(n=>[n,compare(rows.map(r=>r[n]))]))};
}
function verify(result,old){
  if(result.n!==old.n)throw Error('Wrong drawing count');
  for(const n of grids){
    const control=result[n].medium;
    if(control.harness.total!==old[n].flag.changed||control.gear.total!==old[n].gear.changed)
      throw Error('Changed full-body control');
  }
}
function viewer(){
  const rows=source.profiles.flatMap(p=>replay(p,[m.standing(),...source.poses].map(q=>['viewer',q.id,q])));
  const standing=summary(rows.filter(r=>r.group==='stand')),moving=summary(rows.filter(r=>r.group!=='stand'));
  verify(standing,prior.viewer.standing);verify(moving,prior.viewer.moving);
  return {standing,moving};
}
function survey(p,n){
  const ref=reference(p,n);
  return Object.fromEntries(Object.entries(controls).map(([id,q])=>[id,evaluate(p,q,n,ref)]));
}
function combine(parts){return motion.combine(parts,summary,verify,prior)}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else if(process.argv[2]==='survey'){
    const {profiles,n}=JSON.parse(fs.readFileSync(0,'utf8'));
    process.stdout.write(JSON.stringify(profiles.map(p=>survey(p,n))));
  }else motion.main(replay,combine);
}
module.exports={reference,evaluate,replay,compare,summary,verify,viewer,survey,combine,keys};
