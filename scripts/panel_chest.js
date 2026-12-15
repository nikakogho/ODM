'use strict';
// Rebuild the original band and its angular resampling, with exactly the same panel grids.
const fs=require('node:fs'), model=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const rim=require('../desk/chest-rim'), {height}=require('../project/belt-joint');
const {crossingFaces}=require('./rig_audit'), {inspect}=require('./relax_panels');
const {targets}=require('./shoulder_map');

function measure({p,grids}){
  const q=model.standing(),g=model.shape(p,q),scale=p.stature/640;
  if(g.spine.o[0]||g.spine.o[2]||g.spine.y[1]!==1)throw Error('Expected upright spine axis');
  const original=curve.build(p,q,curve.reference(p,28),height,28);
  const upper=original.panels.filter(t=>t.family==='upper');
  if(upper.map(t=>t.name).join()!=='L front,L back,R front,R back')throw Error('Panel order');
  function evaluate(scene){
    const b=rim.chest(scene);
    const prior=inspect(scene,[],targets([b]));
    const hits=prior.hits.filter(k=>k.endsWith(' / Chest')).length;
    const outcomes={};
    for(const [kind,grid] of Object.entries(grids)){
      const crossings=upper.map((part,i)=>{
        const positions=grid[i].flat().map(v=>v/scale);
        if(positions.length!==135||positions.some((v,j)=>(kind==='original'||j<15)&&
          Math.abs(v-part.positions[j])>1e-9))throw Error('Changed source or waist');
        const faces=crossingFaces({...part,positions},[b]);
        return faces.length?(faces.some(j=>j<56)?'beyond':'end'):'none';
      });
      outcomes[kind]=crossings;
    }
    if(outcomes.original.filter(x=>x==='beyond').length!==hits||
       outcomes.original.filter(x=>x==='end').length!==prior.ends.length)throw Error('Changed crossing control');
    return {positions:b.positions.map(x=>x*scale),indices:b.indices,outcomes};
  }
  return {standard:evaluate(original),resampled:evaluate(rim.build(original,g))};
}
process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0,'utf8')).map(measure)));
