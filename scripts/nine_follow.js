// Pose-only transform of the same front control. No change to the motion model.
const m=require('../desk/rig-model'),place=require('./nine_place');
const {reserveL}=require('../project/nine-place.json');
function boxes(p,variant,litres,q,frame){
  if(!['front-compact','front-wide'].includes(variant)||
     !['pelvis','torso'].includes(frame)||![reserveL,15].includes(litres))throw Error('Unknown comparison');
  const [v]=place.boxes(p,variant);
  if(litres!==reserveL){
    const scale=Math.cbrt(litres/reserveL);
    const near=v.center[2]-v.half[2];
    v.half=v.half.map(x=>x*scale);
    v.center[2]=near+v.half[2];
  }
  if(frame==='torso'){
    const {spine,h}=m.shape(p,q);
    v.center=spine.point(v.center[0],v.center[1]-h,v.center[2]);
    v.axes=[spine.x,spine.y,spine.z];
  }
  return [v];
}
module.exports={boxes};
