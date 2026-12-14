// Virtual side volumes use local x along body depth and local z outward.
// Preserve the old drawing's inner face and bottom edge.
const sideBoxes=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const gear=typeof module==='undefined'?fixedGear:require('./fixed');
  const c=typeof module==='undefined'?carried:require('./carried');
  function make(p,q,mm){
    if(mm.length!==3||mm.some(x=>!Number.isFinite(x)||x<=0))throw Error('Invalid side extent');
    const half=mm.map(x=>x*320/p.stature);
    return c.boxes(m.shape(p,q),'sides',gear.scale(p)).map((b,i)=>{
      const delta=[(i?1:-1)*(half[2]-b.half[2]),half[1]-b.half[1],0];
      return {...b,half,center:m.add(b.center,delta)};
    });
  }
  return {make};
})();
if(typeof module!=='undefined')module.exports=sideBoxes;
