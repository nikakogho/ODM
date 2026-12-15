'use strict';
// Collect the ratios needed to score a fixed scale for the complete upper drawing.
const fs=require('node:fs');
const model=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const source=require('./path_menu');
const {profiles}=require('../project/rig-profiles');
const base=source.baseline(28).edge.upper;
const panels=['L front','L back','R front','R back'];

function limits(lengths){
  if(lengths.length!==560) throw Error('Check upper edge order');
  const ratios=lengths.map((v,i)=>v/base[i]);
  function pick(ratio){
    if(!Number.isFinite(ratio)||ratio<=0) throw Error('Invalid ratio');
    const index=ratios.indexOf(ratio);
    return {ratio,panel:panels[Math.floor(index/140)],edge:index%140};
  }
  return {lo:pick(Math.min(...ratios)),hi:pick(Math.max(...ratios))};
}

function replay(profile,runs){
  const weights=curve.reference(profile,28), upright=model.standing();
  const measure=q=>limits(source.lengths(profile,q,weights,28).edge.upper);
  function moving(frames){
    const rows=frames.map(([torsoRight,torsoUp])=>measure({...upright,torsoRight,torsoUp}));
    const all={};
    for(const key of ['lo','hi']){
      const values=rows.map(r=>r[key].ratio);
      const i=values.indexOf((key==='lo'?Math.min:Math.max)(...values));
      all[key]={...rows[i][key],index:i};
    }
    return {first:rows[0],all};
  }
  return {id:profile.id,upright:measure(upright),runs:runs.map(moving)};
}

const runs=JSON.parse(fs.readFileSync(0,'utf8'));
const [first,step]=process.argv.slice(2).map(Number);
process.stdout.write(JSON.stringify(profiles.filter((_,i)=>i%step===first).map(p=>replay(p,runs))));
