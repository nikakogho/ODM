// Only two motions and the fixed-size envelopes, sharing the same pose geometry.
const fs=require('node:fs');
const model=require('../desk/rig-model'), bands=require('../desk/rig-bands'), fixed=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles');

function score(p,frames){
  const ref=fixed.reference(p), edges=bands.reference(p), size=fixed.scale(p);
  return frames.map(q=>{
    const g=model.shape(p,q), scene=bands.shoulders(bands.simulate(p,q,{},edges),g,-1);
    const points=fixed.sample(scene);
    function evaluate(layout){
      const hits=fixed.inspect(scene,g,ref,points,layout,size);
      const body=hits.some(h=>h.body.length), harness=hits.some(h=>h.harness.length);
      const {rms}=fixed.measure(ref,points,hits,size);
      if(!Number.isFinite(rms))throw Error('Invalid panel movement');
      return {body,harness,any:body||harness,rms};
    }
    return {trunk:evaluate('trunk'),pivot:evaluate('pivot')};
  });
}
if(require.main===module){
  const frames=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(Object.fromEntries(profiles.map(p=>[p.id,score(p,frames)]))));
}
module.exports={score};
