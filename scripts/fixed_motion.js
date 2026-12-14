const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),f=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
function evaluate(p,q,ref,edges){
  const g=m.shape(p,q),scene=b.shoulders(b.simulate(p,q,{},edges),g,-1);
  const points=f.sample(scene);
  const result={};
  for(const [name,size] of [['scaled',1],['fixed',f.scale(p)]]){
    const runs=result[name]={};
    for(const layout of ['pelvis','trunk','fit','pivot','sides']){
      const hits=f.inspect(scene,g,ref,points,layout,size);
      const body=hits.some(h=>h.body.length),harness=hits.some(h=>h.harness.length);
      runs[layout]={body,harness,any:body||harness};
      if(layout!=='sides')Object.assign(runs[layout],f.measure(ref,points,hits,size));
    }
  }
  return result;
}
function batch(frames){
  return Object.fromEntries(profiles.map(p=>{
    const ref=f.reference(p),edges=b.reference(p);
    return [p.id,frames.map(q=>evaluate(p,q,ref,edges))];
  }));
}
if(require.main===module){
  const request=JSON.parse(fs.readFileSync(0,'utf8'));
  const groups=request.controls?[m.standing(),...poses]:request.frames;
  process.stdout.write(JSON.stringify(batch(groups)));
}
module.exports={evaluate,batch};
