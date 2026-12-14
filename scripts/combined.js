'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),fixed=require('../desk/fixed');
const {centered}=require('../desk/hand'),{score}=require('./rig_bands');
const {profiles}=require('../project/rig-profiles');

const layouts={original:{},chest:{taper:'dip'},legs:{drop:.25,matchGap:true},
  combined:b.combined};

function compare(p,frames,variants=layouts){
  const refs=Object.entries(variants).map(([name,options])=>({
    name,options,rest:b.reference(p,1.2,options.drop,options.matchGap)}));
  const equipment=fixed.reference(p);
  return frames.map(({pose,arms})=>{
    const result={};
    const poses={original:pose};
    if(arms)poses.midpoint=centered(pose,arms);
    for(const [mode,q] of Object.entries(poses)){
      const row=result[mode]={},g=m.shape(p,q);
      for(const {name,options,rest} of refs){
        const scene=b.shoulders(b.simulate(p,q,options,rest),g,-1);
        const {flags,hits}=score(scene);
        const blocks=fixed.inspect(scene,g,equipment,fixed.sample(scene),'pivot',fixed.scale(p));
        row[name]={harness:flags.any,gear:blocks.some(h=>h.body.length||h.harness.length),
          parts:[...new Set(hits)],other:Object.keys(flags).filter(k=>
            flags[k]&&!['any','body','band'].includes(k))};
      }
    }
    return result;
  });
}
function surveyPair(p){
  const {controls}=require('./leg_conflicts');
  const frames=[controls.standing,controls.rightStep].map(pose=>({pose}));
  const [standing,rightStep]=compare(p,frames,{original:{},combined:layouts.combined});
  return {standing:standing.original,rightStep:rightStep.original};
}
// Repeat newly exposed wrist cases at finer mesh resolutions, including the chest-only control.
function recheck({profile,pose,arms}){
  const p=profiles.find(p=>p.id===profile);
  const {audit}=require('./rig_audit');
  const checks={};
  for(const resolution of [28,56,84]){
    const result=checks[resolution]={};
    for(const [mode,q] of [['original',pose],['midpoint',centered(pose,arms)]]){
      for(const variant of ['chest','combined']){
        const scene=b.shoulders(b.simulate(p,q,{...layouts[variant],resolution}),m.shape(p,q),-1);
        const hits=[];
        for(const mesh of [...scene.panels,...scene.zones.filter(b.primary)]){
          for(const body of scene.body){
            if(audit([mesh],[body]).body.length)hits.push(mesh.name+' / '+body.name);
          }
        }
        result[mode+'_'+variant]={hits,harness:score(scene).flags.any};
      }
    }
  }
  return checks;
}
if(require.main===module){
  const input=JSON.parse(fs.readFileSync(0,'utf8'));
  const rows=input.recheck?input.recheck.map(recheck):input.survey?input.survey.map(surveyPair):profiles.map(p=>compare(p,input));
  process.stdout.write(JSON.stringify(rows));
}
module.exports={layouts,compare,surveyPair};
