// Discrete geometry sensitivity. Surface contact includes tangencies.
const {writeFileSync}=require('node:fs');
const motion=require('../desk/body-motion');
const {probe,checkScene,shell}=require('./body_crossings');
const {audit}=require('../desk/fit-intersections');
const {plan,frames,challenge}=require('../project/body-motion.json');
const {profiles}=require('../project/body-sizes.json');
const types=['own','opposite','bands','thighs','arm','below'];
// Limit both thigh surfaces to the first five contour rings, up to the
// original y=-36 contour. The remaining rings run inside the drawn pelvis.
function below(parts){
  const crop=side=>{
    const leg=shell(parts.get(side+' upper leg'));
    if(leg.indices.length!==6*240)throw Error('Unexpected leg contours');
    return {...leg,indices:leg.indices.slice(0,4*240)};
  };
  return audit([crop('L'),{...crop('R'),group:'Torso'}]).contacts.length>0;
}
function checks(scene){
  const parts=new Map(scene.map(p=>[p.name,p]));
  const hit=(a,b)=>probe(parts,[a,b]).some(Boolean);
  const arm=['L','R'].some(side=>{
    const get=name=>shell(parts.get(side+' '+name));
    return audit([get('thigh zone'),...['hand','thumb','forearm','upper arm'].map(name=>
      ({...get(name),group:'Torso'}))]).contacts.length>0;
  });
  return {own:Object.values(checkScene(scene)).some(v=>v.some(Boolean)),
    opposite:hit('L thigh zone','R upper leg')||hit('R thigh zone','L upper leg'),
    bands:hit('L thigh zone','R thigh zone'),thighs:hit('L upper leg','R upper leg'),arm,below:below(parts)};
}
function generate(){
  const variants=[0,10,-10].map(degrees=>{
    const rows=profiles.map(p=>{
      const size=motion.proportions(p,profiles[0]);
      const hits=Array.from({length:frames+1},(_,i)=>
        checks(motion.step(i===frames?challenge:motion.pose(plan,i),size,degrees)));
      return {profile:p.id,flags:hits.map(h=>types.map(k=>+h[k]).join(''))};
    });
    const flags=rows.flatMap(r=>r.flags);
    const counts=Object.fromEntries(types.map((k,i)=>[k,flags.filter(s=>s[i]==='1').length]));
    return {degrees,samples:flags.length,counts,rows};
  });
  return {scope:'One bit per sampled surface pair group. Final sample is the extra bend.',types,variants};
}
if(require.main===module){
  const d=generate();
  writeFileSync(__dirname+'/../project/body-step.json',JSON.stringify(d,null,2)+'\n');
  console.table(d.variants.map(x=>({degrees:x.degrees,...x.counts})));
}
module.exports={generate,checks};
