// Compare only existing virtual band heights. Select while standing, never using future poses.
const thighChoice=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const audit=typeof module==='undefined'?legAudit:require('./leg-audit');
  function standing(p,ratio=1.2,degrees=0,n=28){
    const g=m.shape(p,audit.stance(degrees),ratio);
    function test(drop){
      const scene=m.figure(g,n,drop,true);
      const flags=audit.inspect(scene);
      const across=name=>scene[name==='R thigh'?'body':'zones'].find(z=>z.name===name)
        .positions.some((x,i)=>i%3===0&&x<0);
      if(across('R thigh')!==flags.thighs||across('R thigh band')!==flags.bands)
        throw Error('Standing centre plane disagrees with surface audit');
      return {bands:flags.bands,thighs:flags.thighs,body:!!(flags.left.length||flags.right.length)};
    }
    const lower=test(.25),lowest=test(.5);
    return {lower,lowest,change:lower.bands&&!lower.thighs&&!lowest.bands&&!lowest.body};
  }
  return {standing};
})();
if(typeof module!=='undefined')module.exports=thighChoice;
