'use strict';
// Reuse the upper ends from the original overlapping drawing. Only the waist is a shared rim.
const fs=require('node:fs'), model=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const rims=require('../desk/waist-rims'), axis=require('./path_axis');
const {height}=require('../project/belt-joint'), {edges}=require('./fixed_targets');
const {profiles}=require('../project/rig-profiles');
const middle=profiles.find(p=>p.id==='middle');

function drawing(p){
  const scene=curve.build(p,model.standing(),curve.reference(p,28),height,28);
  if(scene.chestMatches||scene.matches.length!==6)throw Error('Review changed upper interface');
  rims.check(scene);
  return scene.panels.filter(v=>v.family==='upper');
}
function points(part,p){
  if(part.positions.length!==135)throw Error('Changed panel grid');
  return Array.from({length:45},(_,i)=>model.mul(rims.vertex(part,i),p.stature/640));
}

const base=drawing(middle);
function build([width,length]){
  return base.map(panel=>points(axis.adjust(axis.adjust(panel,length/width,true),width,false),middle));
}
function compare(choices){
  const names=base.map(p=>p.name);
  if(names.join()!=='L front,L back,R front,R back')throw Error('Panel order');
  const drawings=profiles.map(p=>{
    const parts=drawing(p);
    if(parts.map(v=>v.name).join()!==names.join())throw Error('Changed correspondence');
    return {id:p.id,label:p.label,original:parts.map(panel=>points(panel,p)),
      uniform:build(choices[p.id].uniform),separate:build(choices[p.id].separate)};
  });
  return {names,edges,drawings};
}
if(require.main===module)process.stdout.write(JSON.stringify(compare(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={compare};
