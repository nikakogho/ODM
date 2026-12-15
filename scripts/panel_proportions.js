'use strict';
// Derive all target edge ratios from one width and length change per drawing.
const fs=require('node:fs'), model=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const {profiles}=require('../project/rig-profiles'), {vertex}=require('../desk/waist-rims');
const axis=require('./path_axis'), menu=require('./path_menu'), {edges}=require('./fixed_targets');
const middle=profiles.find(p=>p.id==='middle');
const upright=model.standing(), base=menu.baseline(28).edge.upper;
const parts=axis.panels(middle,upright,curve.reference(middle,28)).filter(p=>p.family==='upper');
const along=parts.flatMap(panel=>{
  const direction=model.unit(model.sub(vertex(panel,42),vertex(panel,2)));
  return edges.map(([i,j])=>{
    const d=model.sub(vertex(panel,i),vertex(panel,j));
    return (model.dot(d,direction)/model.len(d))**2;
  });
});
if(parts.length!==4||along.length!==560)throw Error('Changed upper grid');

function rebuild([width,length]){
  const changed=parts.map(p=>axis.adjust(axis.adjust(p,length/width,true),width,false));
  return changed.flatMap(p=>edges.map(([i,j])=>
    model.len(model.sub(vertex(p,i),vertex(p,j)))*middle.stature/640
  )).map((v,i)=>v/base[i]);
}

function measure(p,runs){
  const weights=curve.reference(p,28);
  const ratios=q=>menu.lengths(p,q,weights,28).edge.upper.map((v,i)=>v/base[i]);
  const moving=runs.map(frames=>{
    const rows=frames.map(([torsoRight,torsoUp])=>ratios({...upright,torsoRight,torsoUp}));
    const {low,high}=axis.extreme(rows.map(edge=>({edge})),'edge');
    return {first:rows[0],low,high};
  });
  return {id:p.id,standing:ratios(upright),moving};
}

const input=JSON.parse(fs.readFileSync(0,'utf8'));
if(input.choices){
  process.stdout.write(JSON.stringify({along,targets:input.choices.map(rebuild)}));
}else{
  const [first,step]=process.argv.slice(2).map(Number);
  process.stdout.write(JSON.stringify(profiles.filter((_,i)=>i%step===first).map(p=>measure(p,input.runs))));
}
