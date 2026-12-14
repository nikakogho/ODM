'use strict';
// Replay only relative torso rotation. The virtual limbs keep their standing directions.
const fs=require('node:fs'),model=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const source=require('./path_menu'),{minimum}=require('./fixed_targets');
const ref=source.baseline(28).edge.upper;
function study(p,cases){
  const stand=model.standing(),weights=curve.reference(p,28);
  const lengths=q=>source.lengths(p,q,weights,28).edge.upper;
  const start=lengths(stand);
  const ratios=start.map((v,i)=>v/ref[i]);
  const target=(Math.min(...ratios)+Math.max(...ratios))/2;
  function evaluate(rows){
    let peak=0;
    for(const row of rows)for(let i=0;i<row.length;i++)peak=Math.max(peak,100*Math.abs(row[i]/(target*ref[i])-1));
    return {standingChoice:peak,family:minimum(rows,ref,ref.length).error,local:minimum(rows,ref,1).error};
  }
  const runs=cases.map(({frames})=>{
    const rows=frames.map(([torsoRight,torsoUp])=>lengths({...stand,torsoRight,torsoUp}));
    return {ascent:evaluate(rows),withStanding:evaluate([start,...rows])};
  });
  return {control:evaluate([start,...poses.map(lengths)]),runs};
}
const {cases}=JSON.parse(fs.readFileSync(0,'utf8'));
const [first,step]=process.argv.slice(2).map(Number);
process.stdout.write(JSON.stringify(profiles.filter((_,i)=>i%step===first).map(p=>({id:p.id,...study(p,cases)}))));
