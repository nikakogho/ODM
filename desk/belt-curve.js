// Virtual lower-edge alternatives. Keep the full-width upper rim and the two hip arcs.
const beltCurve=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const b=typeof module==='undefined'?rigBands:require('./rig-bands');
  const r=typeof module==='undefined'?rigPanels:require('./rig-panels');
  const rims=typeof module==='undefined'?waistRims:require('./waist-rims');
  const shoulders=typeof module==='undefined'?shoulderShape:require('./shoulder-shape');
  const heights=[0,1.5,3,4.5,6];
  function weight(angle){
    const a=Math.abs(angle)*180/Math.PI;
    const t=m.clamp(Math.min((a-20)/12,(70-a)/12));
    return t*t*(3-2*t);
  }
  function reference(p,resolution=28){
    const q=m.standing(),g=m.shape(p,q),raw=r.simulate(p,q,'wrap',{iterations:12,resolution,...b.combined});
    const {replacement:band,matches}=rims.grid(raw,g),n=band.positions.length/12;
    const weights=Array.from({length:n},(_,i)=>{
      const [x,,z]=rims.vertex(band,i);
      const a=Math.atan2(x/(Math.max(g.W,g.P)+6.1),z/(Math.max(g.D,g.Q)+5.1));
      return weight(a);
    });
    if(matches.flat().some(i=>i<n&&weights[i]!==0))throw Error('Hip boundary would move');
    return weights;
  }
  function change(scene,weights,height){
    if(!heights.includes(height))throw Error('Unknown lower edge');
    const belt=rims.waist(scene),n=belt.positions.length/12;
    if(n!==weights.length)throw Error('Wrong belt resolution');
    const positions=belt.positions.slice();
    // Raise the two bottom rows together along each existing belt column.
    // The undeformed span between the inner rows is 34 drawing units.
    for(const [i,w] of weights.entries()){
      if(w===0)continue;
      const delta=m.mul(m.sub(rims.vertex(belt,2*n+i),rims.vertex(belt,n+i)),height*w/34);
      for(const j of [i,n+i])for(let k=0;k<3;k++)positions[3*j+k]+=delta[k];
    }
    const changed={...scene,zones:scene.zones.map(z=>z===belt?{...z,positions}:z)};
    rims.check(changed);
    return changed;
  }
  function build(p,q,weights,height,resolution=28){
    const g=m.shape(p,q),raw=r.simulate(p,q,'wrap',{iterations:12,resolution,...b.combined});
    const scene=shoulders.apply(rims.build(raw,g,true),g,'medium');
    return change(scene,weights,height);
  }
  return {heights,weight,reference,change,build};
})();
if(typeof module!=='undefined')module.exports=beltCurve;
