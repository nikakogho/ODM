// Change the location of the seven interior vertices along each upper panel column.
// Endpoints, bands and the lower panels stay where the original model put them.
const panelSpacing=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  function lines(part){
    const v=part.positions;
    if(v.length!==135)throw Error('Unexpected upper panel grid');
    return Array.from({length:5},(_,i)=>{
      const points=Array.from({length:9},(_,j)=>v.slice(15*j+3*i,15*j+3*i+3));
      const lengths=[0];
      for(let j=1;j<points.length;j++){
        const d=m.len(m.sub(points[j],points[j-1]));
        if(!(d>1e-8&&Number.isFinite(d)))throw Error('Collapsed column');
        lengths.push(lengths[j-1]+d);
      }
      return {points,lengths};
    });
  }
  function reference(scene){
    return Object.fromEntries(scene.panels.filter(p=>p.family==='upper').map(p=>
      [p.name,lines(p).map(({lengths:a})=>a.map(x=>x/a[8]))]));
  }
  function shift(scene,rest,amount){
    if(![0,.5,1].includes(amount))throw Error('Unknown spacing choice');
    if(!amount)return scene;
    const panels=scene.panels.map(part=>{
      if(part.family!=='upper')return part;
      const positions=part.positions.slice();
      lines(part).forEach(({points,lengths},i)=>{
        for(let j=1;j<8;j++){
          const target=(1-amount)*lengths[j]+amount*rest[part.name][i][j]*lengths[8];
          if(Math.abs(target-lengths[j])<1e-10)continue;
          const k=lengths.findIndex(x=>x>=target);
          if(k<1)throw Error('Invalid target distance');
          const point=m.mix(points[k-1],points[k],(target-lengths[k-1])/(lengths[k]-lengths[k-1]));
          for(let axis=0;axis<3;axis++)positions[15*j+3*i+axis]=point[axis];
        }
      });
      return {...part,positions,score:undefined};
    });
    return {...scene,panels,scores:undefined};
  }
  return {lines,reference,shift};
})();
if(typeof module!=='undefined')module.exports=panelSpacing;
