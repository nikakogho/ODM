'use strict';
// Freeze the lower-band choice while standing. Compare chest joins on one shared scene.
const fs=require('node:fs'), m=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const rim=require('../desk/chest-rim'), waist=require('../desk/waist-rims'), bands=require('../desk/rig-bands');
const {standing}=require('../desk/thigh-choice'), thigh=require('./thigh_choice');
const {audit,crossingFaces}=require('./rig_audit'), {trace}=require('./belt_map'), {targets}=require('./shoulder_map');
const {poses}=require('../project/rig-poses'), {height}=require('../project/belt-joint');
const step=poses.find(p=>p.id==='right-step');
function pair(base,g){
  const overlap=rim.build(base,g), direct=rim.join(overlap,g,'direct');
  if(waist.waist(overlap)!==waist.waist(direct)||rim.chest(overlap)!==rim.chest(direct)||
     overlap.panels.some((v,i)=>v.family==='lower'&&v!==direct.panels[i]))throw Error('Changed lower scene');
  return {overlap,direct};
}
function control(p){
  const base=curve.build(p,step,curve.reference(p,28),height,28);
  const out={};
  for(const [k,scene] of Object.entries(pair(base,m.shape(p,step)))){
    const upper=scene.panels.filter(v=>v.family==='upper'),checks=audit(upper,[]);
    if(checks.degenerate.length)throw Error('Degenerate panel');
    const belt=upper.filter(v=>crossingFaces(v,[waist.waist(scene)]).length).map(v=>v.name+' / Waist');
    out[k]=belt.concat(checks.self.map(v=>v+' / fold')).sort();
  }
  return out;
}
function inspect(scene){
  const parts=scene.panels,upper=parts.filter(p=>p.family==='upper'),lower=parts.filter(p=>p.family==='lower');
  const zones=scene.zones.filter(bands.primary),belt=waist.waist(scene),chest=rim.chest(scene);
  const flags={},pairs=[];
  const body=targets(scene.body);
  const checks=audit(parts,[]);
  if(checks.degenerate.length)throw Error('Degenerate panel');
  for(const part of [...parts,...zones]){
    for(const name of Object.keys(trace(part,body)))pairs.push(part.name+' / '+name);
  }
  flags.body=!!pairs.length;
  flags.hipBody=pairs.some(v=>/^[LR] hip /.test(v));
  flags.thighBody=pairs.some(v=>/^[LR] thigh band /.test(v));
  flags.fold=!!checks.self.length;
  flags.panels=!!checks.other.length;
  const legs=zones.filter(z=>z.name.endsWith(' thigh band'));
  if(legs.length!==2||upper.length!==4||lower.length!==2)throw Error('Changed layout');
  flags.thighBands=!!crossingFaces(legs[0],[legs[1]]).length;
  flags.hipBelt=lower.some(v=>crossingFaces(v,[belt]).length);
  flags.belt=upper.some(v=>crossingFaces(v,[belt]).length);
  const faces=upper.flatMap(v=>crossingFaces(v,[chest]));
  flags.chest=!!faces.length;
  flags.beyond=faces.some(i=>i<56);
  flags.other=flags.body||flags.fold||flags.panels||flags.thighBands||flags.hipBelt||flags.belt;
  flags.any=flags.other||flags.beyond;
  return {flags,pairs};
}
function screen(p,turns){
  const change=standing(p).change, drop=change ? .5 : .25, out={change};
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    out[n]=[step,...turns].map(q=>{
      const {g,current}=thigh.scene(p,q,n,w,drop);
      const [a,b]=current.body.filter(v=>v.name.endsWith(' thigh'));
      const thighs=!!crossingFaces(a,[b]).length;
      const {overlap,direct}=pair(current,g);
      const x=inspect(overlap),y=inspect(direct);
      for(const field of ['hipBody','thighBody','thighBands','hipBelt']){
        if(x.flags[field]!==y.flags[field])throw Error('Unpaired lower-body checks');
      }
      return {thighs,overlap:x.flags,direct:y.flags,bodyPairs:y.pairs,
        newPair:y.pairs.some(v=>!x.pairs.includes(v)),lostPair:x.pairs.some(v=>!y.pairs.includes(v))};
    });
  }
  return out;
}
if(require.main===module){
  const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>turns?screen(p,turns):control(p))));
}
module.exports={control,screen,inspect,pair};
