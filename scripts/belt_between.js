'use strict';
// The undeformed waist is in the pelvis frame. Its grid depends only on the build.
// Reuse that grid, then reapply the torso contour in every recorded orientation.
const fs=require('node:fs'),m=require('../desk/rig-model'),panels=require('../desk/rig-panels');
const bands=require('../desk/rig-bands'),rims=require('../desk/waist-rims'),curve=require('../desk/belt-curve');
const map=require('./belt_map'),source=require('./shoulder_map'),{height}=require('../project/belt-joint');
function reference(p,n){
  const q=m.standing(),g=m.shape(p,q);
  const raw=panels.simulate(p,q,'wrap',{iterations:12,resolution:n,...bands.combined});
  return {grid:rims.grid(raw,g).replacement,weights:curve.reference(p,n)};
}
function pair(p,q,n,ref){
  const g=m.shape(p,q),{body}=m.figure(g,n,.25,true);
  // No panel or equipment scores here. Full model equivalence is tested separately.
  const base=bands.deform({zones:[ref.grid],panels:[],body},g);
  return {body,level:rims.waist(base),curve:rims.waist(curve.change(base,ref.weights,height))};
}
function replay(p,frames){
  const refs=new Map(map.resolutions.map(n=>[n,reference(p,n)]));
  return frames.map(q=>map.resolutions.map(n=>{
    const scene=pair(p,q,n,refs.get(n)),targets=source.targets(scene.body);
    return ['level','curve'].map(k=>Object.keys(map.trace(scene[k],targets)));
  }));
}
if(require.main===module){
  const {index,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(replay(source.profiles[index],frames)));
}
module.exports={reference,pair,replay};
