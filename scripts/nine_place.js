// Fixed inert occupancy controls. Coordinates follow the static pelvic drawing frame.
const m=require('../desk/rig-model'),carried=require('../desk/carried');
const {reserveL,sideMm}=require('../project/nine-reserve.json');
const variants=Object.freeze(['sides','front-compact','front-wide','rear-compact','rear-wide']);
function boxes(p,variant){
  if(!variants.includes(variant))throw Error('Unknown control');
  const g=m.shape(p,m.standing()),scale=640/p.stature;
  if(variant==='sides'){
    const h=sideMm*scale/2;
    return carried.boxes(g,'sides').map((v,i)=>({
      ...v,center:[(i?1:-1)*(Math.max(g.W,g.P)+10+h),v.center[1],v.center[2]],half:[h,h,h]
    }));
  }
  const halfEdge=Math.cbrt(reserveL*1e6)*scale/2;
  const half=(variant.endsWith('wide')?[2,1,.5]:[1,1,1]).map(k=>k*halfEdge);
  const side=variant.startsWith('front')?1:-1;
  const center=[0,g.h+5,side*(Math.max(g.D,g.Q,g.B)+10+half[2])];
  return [{name:variant,center,half,axes:[[1,0,0],[0,1,0],[0,0,1]]}];
}
module.exports={variants,boxes};
