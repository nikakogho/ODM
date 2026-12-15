'use strict';
// Consume measurement-only drawings in memory. Never write individual inputs or results.
const fs=require('node:fs'), model=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const rims=require('../desk/waist-rims'), menu=require('./path_menu'), axis=require('./path_axis');
const {height}=require('../project/belt-joint'), {edges}=require('./fixed_targets');
const {profiles}=require('../project/rig-profiles');
const middle=profiles.find(p=>p.id==='middle'), upright=model.standing(), ref=menu.baseline(28).edge.upper;

function points(p){
  const scene=curve.build(p,upright,curve.reference(p,28),height,28);
  if(scene.chestMatches||scene.matches.length!==6)throw Error('Changed interface');
  rims.check(scene);
  const parts=scene.panels.filter(q=>q.family==='upper');
  if(parts.map(q=>q.name).join()!=='L front,L back,R front,R back')throw Error('Changed order');
  return parts.map(q=>Array.from({length:45},(_,i)=>model.mul(rims.vertex(q,i),p.stature/640)));
}

function evaluate(p,runs){
  const weights=curve.reference(p,28);
  function lengths(q){
    const result=menu.lengths(p,q,weights,28).edge.upper.map((x,i)=>x/ref[i]);
    if(!result.every(x=>Number.isFinite(x)&&x>0))throw Error('Invalid edge');
    return result;
  }
  const original=points(p), standing=lengths(upright);
  const moving=runs.map(run=>axis.extreme(run.map(([torsoRight,torsoUp])=>({
    edge:lengths({...upright,torsoRight,torsoUp})
  })),'edge'));
  return {original,standing,moving};
}

const {tasks,runs}=JSON.parse(fs.readFileSync(0,'utf8'));
const rows=tasks.map(p=>{
  try{return evaluate(p,runs);}
  catch(e){return {failed:'drawing'};}
});
process.stdout.write(JSON.stringify({base:points(middle),ref,edges,rows}));
