// Narrow from the top while retaining the hip boundary of the original drawing.
const waistAnchor=(()=>{
  const width=typeof module==='undefined'?waistWidth:require('./waist-width');
  const rims=typeof module==='undefined'?waistRims:require('./waist-rims');
  function build(raw,g,w){
    const resized=width.resize(raw,g,w);
    const shift=(w-36)/2;
    const zones=resized.zones.map(z=>!z.name.startsWith('Waist')?z:{...z,
      positions:z.positions.map((v,i)=>i%3===1?v+shift:v)});
    return rims.build({...resized,zones},g,true);
  }
  return {build};
})();
if(typeof module!=='undefined')module.exports=waistAnchor;
