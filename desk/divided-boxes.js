// Posed rectangular estimates only. No connectors or mounting structure.
const dividedBoxes=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  function boxes(p,q,items){
    const g=m.shape(p,q),mm=640/p.stature,s=g.spine;
    return items.map(v=>({name:'Volume '+(v.index+1),index:v.index,
      center:s.point(...v.centre.map(x=>x*mm)),axes:[s.x,s.y,s.z],half:v.mm.map(x=>x*mm/2)}));
  }
  return {boxes};
})();
if(typeof module!=='undefined')module.exports=dividedBoxes;
