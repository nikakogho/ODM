'use strict';
// Compare the two complete dashboard layouts on identical dimension-only records.
const fs=require('node:fs'),m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const r=require('../desk/rig-panels'),rims=require('../desk/waist-rims'),curve=require('../desk/belt-curve');
const shape=require('../desk/shoulder-shape'),fixed=require('../desk/fixed');
const {height}=require('../project/belt-joint'),{poses}=require('../project/rig-poses');
const {crossingFaces}=require('./rig_audit'),map=require('./belt_map'),source=require('./shoulder_map');
const controls={standing:m.standing(),rightStep:poses.find(q=>q.id==='right-step')};
function inspect(p,g,scene,ref){
  // Only discrete surface flags are needed. No panel length scores enter the comparison.
  const {panels,bands,opposite}=b.inspect(scene);
  const flags={fold:panels.self.length>0,overlap:panels.other.length>0,bandFold:bands.self.length>0,
    opposite,degenerate:panels.degenerate.length+bands.degenerate.length>0};
  const blocks=fixed.inspect(scene,g,ref,fixed.sample(scene),'pivot',fixed.scale(p));
  const parts=[...new Set([...bands.body,...panels.body])],other=Object.keys(flags).filter(k=>flags[k]);
  const targets=source.targets(scene.body),pairs=[];
  for(const name of parts){
    const part=[...scene.panels,...scene.zones].find(z=>z.name===name);
    const contacts=Object.keys(map.trace(part,targets));
    if(!contacts.length)throw Error('Missing body attribution');
    for(const body of contacts)pairs.push(name+' / '+body);
  }
  return {harness:!!(parts.length||other.length),gear:blocks.some(h=>h.body.length||h.harness.length),parts,other,pairs};
}
function compare(p,n){
  const weights=curve.reference(p,n),out={};
  let prior,latest;
  for(const [key,q] of Object.entries(controls)){
    const g=m.shape(p,q),raw=r.simulate(p,q,'wrap',{iterations:12,resolution:n,...b.combined});
    const base=b.shoulders(b.deform(raw,g,b.combined.taper),g,-1);
    const level=shape.apply(rims.build(raw,g,true),g,'medium');
    const current=curve.change(level,weights,height);
    if(key==='standing'){
      prior=fixed.reference(p);latest=fixed.reference(p,current);
    }
    const lower=inspect(p,g,base,prior),next=inspect(p,g,current,latest);
    const panelBelt=current.panels.filter(part=>crossingFaces(part,[rims.waist(current)]).length).map(part=>part.name);
    const levelHits=Object.keys(map.trace(rims.waist(level),source.targets(level.body)));
    const curveHits=next.pairs.filter(s=>s.startsWith('Waist / ')).map(s=>s.slice(8));
    out[key]={lower,next,panelBelt,levelHits,curveHits};
  }
  return out;
}
if(require.main===module){
  const {profiles,n}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(profiles.map(p=>compare(p,n))));
}
module.exports={controls,compare};
