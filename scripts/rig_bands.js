const {simulate,reference,inspect,shoulders}=require('../desk/rig-bands');
const {audit}=require('./rig_audit');
const m=require('../desk/rig-model'),r=require('../desk/rig-panels');
const {profiles}=require('../project/rig-profiles');
const fs=require('node:fs');
function score(scene){
  const {panels,bands,opposite}=inspect(scene);
  const flags={
    body:panels.body.length>0,fold:panels.self.length>0,overlap:panels.other.length>0,
    band:bands.body.length>0,bandFold:bands.self.length>0,opposite,
    degenerate:panels.degenerate.length+bands.degenerate.length>0
  };
  flags.any=Object.values(flags).some(Boolean);
  return {flags,hits:[...bands.body,...panels.body],
    drift:scene.drift||0,
    growth:Math.max(...scene.scores.map(s=>s.elongation)),
    shortening:Math.max(...scene.scores.map(s=>s.shortening))};
}
function assess(p,frames,options={}){
  const ref=reference(p,options.ratio);
  return frames.map(q=>{
    const old=score(r.simulate(p,q,'wrap',options));
    const scene=simulate(p,q,options,ref),next=score(scene);
    const g=m.shape(p,q,options.ratio);
    function changed(sign){
      const zones=shoulders(scene,g,sign).zones.filter(z=>z.name.endsWith('yoke'));
      const auditResult=audit(zones,scene.body);
      const hits=next.hits.filter(z=>!z.endsWith('yoke')).concat(auditResult.body);
      const band=hits.some(x=>!/(front|back|hip)$/.test(x));
      const flags={...next.flags,band,any:false};
      flags.bandFold=!!auditResult.self.length||next.flags.bandFold;
      flags.degenerate=!!auditResult.degenerate.length||next.flags.degenerate;
      flags.any=Object.values(flags).some(Boolean);
      return {...next,flags,hits};
    }
    return {old,next,inward:changed(-1),outward:changed(1)};
  });
}
if(require.main===module){
  const frames=JSON.parse(fs.readFileSync(0,'utf8')).map(q=>q==='stand'?m.standing():q);
  const result=Object.fromEntries(profiles.map(p=>[p.id,assess(p,frames)]));
  process.stdout.write(JSON.stringify(result));
}
module.exports={score,assess};
