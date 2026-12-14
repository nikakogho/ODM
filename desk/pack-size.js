// Space comparison only. Preserve the inner side faces and the near face of both blocks.
const packSize=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const gear=typeof module==='undefined'?fixedGear:require('./fixed');
  const bands=typeof module==='undefined'?rigBands:require('./rig-bands');
  const c=typeof module==='undefined'?carried:require('./carried');
  function resize(boxes,p,mm){
    if(boxes.length!==2||mm.length!==3||!mm.every(v=>v>0&&Number.isFinite(v)))throw Error('Invalid blocks');
    return boxes.map((box,i)=>{
      const half=mm.map(v=>v*320/p.stature);
      const dx=(i?1:-1)*(half[0]-box.half[0]),dz=box.half[2]-half[2];
      const center=m.add(box.center,m.add(m.mul(box.axes[0],dx),m.mul(box.axes[2],dz)));
      return {...box,center,half};
    });
  }
  function base(p,q,scene,ref,mode){
    if(mode==='trunk')return c.boxes(m.shape(p,q),'trunk',gear.scale(p));
    if(mode!=='pivot')throw Error('Unexpected motion');
    return gear.follow(ref,gear.sample(scene),gear.scale(p),true);
  }
  function inspect(scene,boxes){
    const parts=[...scene.panels,...scene.zones.filter(bands.primary)];
    return boxes.map(box=>({box,body:scene.body.filter(v=>c.crosses(box,v)).map(v=>v.name),
      harness:parts.filter(v=>c.crosses(box,v)).map(v=>v.name)}));
  }
  return {resize,base,inspect};
})();
if(typeof module!=='undefined')module.exports=packSize;
