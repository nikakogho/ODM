'use strict';
const fs=require('node:fs'),blend=require('../desk/shoulder-blend'),m=require('../desk/rig-model');
const source=require('./shoulder_map'),{bodyAndStrips,grids}=require('./shoulder_front');
function inspect(p,n){
  const {scene,g}=bodyAndStrips(p,m.standing(),n);
  const targets=source.targets(scene.body.filter(z=>['Head','Neck'].includes(z.name)));
  return blend.steps.map(amount=>source.yokes(scene).some(z=>
    Object.keys(source.trace(blend.move(z,g,amount),targets)).length>0));
}
function run(p){
  return Object.fromEntries(grids.map(n=>[n,inspect(p,n)]));
}
if(require.main===module){
  const profiles=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(profiles.map(run)));
}
module.exports={inspect,run};
