// Virtual settings between the two existing positions. Both band centres lie
// in the same linear interval of the drawn thigh taper.
const thighStep=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const r=typeof module==='undefined'?rigPanels:require('./rig-panels');
  const steps=[0,.25,.5,.75,1];
  function blend(a,b,t){
    if(!steps.includes(t))throw Error('Unknown setting');
    if(a.length!==b.length)throw Error('Incompatible meshes');
    return t===0?a.slice():t===1?b.slice():a.map((v,i)=>v+t*(b[i]-v));
  }
  function endpoints(g,n){
    const figures=[.25,.5].map(d=>m.figure(g,n,d,true));
    return {figure:figures[0],low:figures[1].zones};
  }
  function bands({figure,low},t){
    return figure.zones.map((z,i)=>{
      if(!/ thigh (band|accent)$/.test(z.name))return z;
      if(low[i].name!==z.name)throw Error('Changed band order');
      return {...z,positions:blend(z.positions,low[i].positions,t)};
    });
  }
  function seeds(g,t){
    const [a,b]=[.25,.5].map(drop=>r.seeds(g,true,drop,true));
    return a.map((part,i)=>part.family==='lower'?
      part.points.map((row,j)=>row.map((v,k)=>blend(v,b[i].points[j][k],t))):null);
  }
  function rawScene(p,q,n,t){
    const g=m.shape(p,q),base=r.simulate(p,q,'wrap',{iterations:12,resolution:n,drop:.25,matchGap:true});
    const zones=bands({figure:base,low:m.figure(g,n,.5,true).zones},t);
    const rest=seeds(m.shape(p,m.standing()),t),moving=seeds(g,t);
    const panels=base.panels.map((z,i)=>{
      if(z.family!=='lower')return z;
      const positions=moving[i].flat(2),edges=r.lengths(rest[i]);
      r.relax(positions,edges,12,null);
      return {...z,positions,score:undefined};
    });
    // Old scores no longer apply. Callers use the matching standing reference after rim alignment.
    return {body:base.body,zones,panels};
  }
  function pick(blocked,indices){
    const i=indices.find(j=>!blocked[j]);
    return i===undefined?0:i;
  }
  return {steps,blend,endpoints,bands,seeds,rawScene,pick};
})();
if(typeof module!=='undefined')module.exports=thighStep;
