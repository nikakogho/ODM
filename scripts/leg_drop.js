'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const fixed=require('../desk/fixed'),legs=require('../desk/leg-audit');
const {profiles}=require('../project/rig-profiles');
const {audit}=require('./rig_audit'),{score}=require('./rig_bands'),{centered}=require('../desk/hand');
const drops={current:0,quarter:.25,half:.5};
const layouts={...Object.fromEntries(Object.entries(drops).map(([k,drop])=>[k,{drop}])),
  quarterMatched:{drop:.25,matchGap:true},halfMatched:{drop:.5,matchGap:true}};

// Reinspect the union of newly flagged hip panels with both arm assumptions.
function diagnose(p,q,arms){
  const out={};
  for(const [mode,pose] of [['original',q],['midpoint',centered(q,arms)]]){
    const checks=out[mode]={};
    for(const resolution of [28,56,84]){
      const result=checks[resolution]={};
      for(const [name,options] of Object.entries(layouts)){
        const scene=b.shoulders(b.simulate(p,pose,{...options,resolution}),m.shape(p,pose),-1);
        const hits=[];
        for(const panel of scene.panels.filter(v=>v.name.endsWith(' hip'))){
          for(const body of scene.body){
            if(audit([panel],[body]).body.length)hits.push(panel.name+' / '+body.name);
          }
        }
        result[name]={hits,harness:score(scene).flags.any};
      }
    }
  }
  return out;
}

function compare(p,frames){
  const refs=Object.entries(layouts).map(([name,options])=>({
    name,options,rest:b.reference(p,1.2,options.drop,options.matchGap)}));
  const gear=fixed.reference(p);
  return frames.map(frame=>{
    const q=frame.pose??frame;
    const g=m.shape(p,q);
    const row={};
    for(const {name,options,rest} of refs){
      const scene=b.shoulders(b.simulate(p,q,options,rest),g,-1);
      const {panels,bands,opposite}=b.inspect(scene);
      const leg=legs.inspect(scene);
      if(leg.bands!==opposite||[leg.left,leg.right].some((v,i)=>
        !!v.length!==bands.body.includes((i?'R':'L')+' thigh band')))throw Error('Band audit mismatch');
      const gearHits=fixed.inspect(scene,g,gear,fixed.sample(scene),'pivot',fixed.scale(p));
      const hip=scene.scores.filter(v=>v.name.endsWith(' hip'));
      const issues={
        pelvis:[...leg.left,...leg.right].includes('Pelvis'),
        opposite,
        bandBody:!!(leg.left.length||leg.right.length),
        hipBody:panels.body.some(v=>v.endsWith(' hip')),
        panelBody:!!panels.body.length,
        anyBandBody:!!bands.body.length,
        fold:!!(panels.self.length||bands.self.length),
        overlap:!!panels.other.length,
        degenerate:!!(panels.degenerate.length||bands.degenerate.length)
      };
      const harness=Object.values(issues).some(Boolean);
      row[name]={...issues,harness,gear:gearHits.some(h=>h.body.length||h.harness.length),
        growth:Math.max(...hip.map(v=>v.elongation)),shortening:Math.max(...hip.map(v=>v.shortening))};
    }
    if(frame.arms&&!row.current.hipBody&&Object.values(row).some(v=>v.hipBody)){
      row.recheck=diagnose(p,q,frame.arms);
    }
    return row;
  });
}
if(require.main===module){
  const frames=JSON.parse(fs.readFileSync(0,'utf8')).map(q=>q==='standing'?m.standing():q);
  process.stdout.write(JSON.stringify(profiles.map(p=>compare(p,frames))));
}
module.exports={compare,drops};
