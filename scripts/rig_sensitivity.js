// Can changing the drawing assumptions reverse the shoulder choice?
const fs=require('node:fs');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const m=require('../desk/rig-model');
const b=require('../desk/rig-bands');
const {bodyAt}=require('./rig_arms');
const {audit}=require('./rig_audit');
const {score}=require('./rig_bands');

function compare(ratio,factor){
  const out={ratio,factor,n:0,opposite:0,base:0,inward:0,outward:0,added:0,removed:0};
  for(const p of profiles){
    const ref=b.reference(p,ratio);
    for(const q of poses){
      const g=m.shape(p,q,ratio);
      const scene=b.simulate(p,q,{ratio},ref);
      scene.body=bodyAt(scene.body,g,factor);
      const baseline=score(scene);
      const other=baseline.flags.opposite||baseline.flags.fold||baseline.flags.overlap||
        baseline.flags.degenerate||baseline.hits.some(name=>!name.endsWith('yoke'));
      if(baseline.flags.bandFold)throw Error('Check band fold source');
      function check(direction){
        const zones=b.shoulders(scene,g,direction).zones.filter(z=>z.name.endsWith('yoke'));
        const hit=audit(zones,scene.body);
        return other||!!(hit.body.length||hit.self.length||hit.degenerate.length);
      }
      const base=baseline.flags.any,inward=check(-1),outward=check(1);
      out.n++;out.opposite+=baseline.flags.opposite;
      out.base+=base;out.inward+=inward;out.outward+=outward;
      out.added+=inward&&!base;out.removed+=base&&!inward;
    }
  }
  return out;
}
function run(){
  const rows=[1,1.2,1.3].flatMap(r=>[.85,1,1.15].map(f=>compare(r,f)));
  const base=rows[4],report=require('../project/rig-bands').pooled;
  for(const k of ['inward','outward','base']){
    if(base[k]!==report[k==='base'?'next':k].counts.any)throw Error('Baseline changed');
  }
  return rows;
}
if(require.main===module)fs.writeFileSync('project/rig-sensitivity.json',JSON.stringify(run(),null,2)+'\n');
module.exports={compare,run};
