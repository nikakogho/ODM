'use strict';
// Both settings are fixed before the first pose. Retain pair identities even in already flagged poses.
const fs=require('node:fs'), trial=require('./chest_turn'), thigh=require('./thigh_choice');
const m=require('../desk/rig-model'),curve=require('../desk/belt-curve'),waist=require('../desk/waist-rims');
const {standing}=require('../desk/thigh-choice'),{crossingFaces,audit}=require('./rig_audit');
const {poses}=require('../project/rig-poses'),step=poses.find(p=>p.id==='right-step');

function measure(p,q,n,w,drop){
  const {g,current}=thigh.scene(p,q,n,w,drop);
  const [a,b]=current.body.filter(v=>v.name.endsWith(' thigh'));
  const thighs=!!crossingFaces(a,[b]).length;
  const {direct}=trial.pair(current,g), {flags,pairs}=trial.inspect(direct);
  const parts=direct.panels, hits=[...pairs];
  if(flags.thighBands)hits.push('L thigh band / R thigh band');
  if(flags.hipBelt||flags.belt){
    for(const v of parts)if(crossingFaces(v,[waist.waist(direct)]).length)hits.push(v.name+' / Waist');
  }
  if(flags.fold)for(const v of audit(parts,[]).self)hits.push(v+' / fold');
  if(flags.panels)for(const [i,v] of parts.entries())for(const z of parts.slice(i+1)){
    if(crossingFaces(v,[z]).length)hits.push(v.name+' / '+z.name);
  }
  if(flags.beyond||flags.any!==!!hits.length)throw Error('Unaccounted crossing');
  return {thighs,flags,pairs,hits};
}

function screen(p,turns){
  const change=standing(p).change,result={change};
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    result[n]=[m.standing(),step,...turns].map(q=>{
      const rule=measure(p,q,n,w,change ? .5 : .25);
      const lower=change ? rule : measure(p,q,n,w,.5);
      if(rule.thighs!==lower.thighs)throw Error('Unpaired mannequin');
      return {thighs:rule.thighs,rule,lower};
    });
  }
  // Recheck only newly introduced pairs where both mannequin meshes had separate thighs.
  result.exceptions=[];
  for(const [i,a] of result[28].entries()){
    const b=result[56][i];
    if(a.thighs||b.thighs)continue;
    const added=r=>r.lower.hits.some(v=>!r.rule.hits.includes(v));
    if(!added(a)&&!added(b))continue;
    if(change)throw Error('Identical settings diverged');
    const q=[m.standing(),step,...turns][i],check={};
    for(const n of [28,56,84,112]){
      const w=curve.reference(p,n);
      const rule=measure(p,q,n,w,.25),lower=measure(p,q,n,w,.5);
      if(rule.thighs!==lower.thighs)throw Error('Different mannequin');
      check[n]={thighs:rule.thighs,rule:rule.hits,lower:lower.hits};
    }
    result.exceptions.push(check);
  }
  return result;
}
if(require.main===module){
  const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>screen(p,turns))));
}
module.exports={screen,measure};
