'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),fixed=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles');
const {score}=require('./rig_bands'),{audit}=require('./rig_audit');

function compare(p,frames,layouts={original:false,tapered:true}){
  const rest=b.reference(p),ref=fixed.reference(p);
  return frames.map(q=>{
    const g=m.shape(p,q),row={};
    for(const [name,taper] of Object.entries(layouts)){
      const scene=b.shoulders(b.simulate(p,q,{taper},rest),g,-1);
      const {flags,hits}=score(scene);
      const gear=fixed.inspect(scene,g,ref,fixed.sample(scene),'pivot',fixed.scale(p));
      const chest=scene.zones.find(z=>z.name==='Chest');
      const targets=hits.includes('Chest')?
        scene.body.filter(v=>audit([chest],[v]).body.length).map(v=>v.name):[];
      if(!!targets.length!==hits.includes('Chest'))throw Error('Missed chest contact');
      row[name]={harness:flags.any,chest:!!targets.length,
        upperArm:targets.some(v=>v.endsWith(' arm')),trunk:targets.includes('Trunk'),
        other:targets.some(v=>v!=='Trunk'&&!v.endsWith(' arm')),
        fold:flags.bandFold,degenerate:flags.degenerate,
        gear:gear.some(h=>h.body.length||h.harness.length)};
    }
    return row;
  });
}
if(require.main===module){
  const frames=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(profiles.map(p=>compare(p,frames))));
}
module.exports={compare};
