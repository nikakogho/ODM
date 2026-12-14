// Digital belt width sensitivity. The input is the original, uncorrected mesh.
const waistWidth=(()=>{
  const rims=typeof module==='undefined'?waistRims:require('./waist-rims');
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const widths=[36,27,18];
  function resize(raw,g,width){
    if(!widths.includes(width))throw Error('Unknown width');
    const center=g.h-10;
    const zones=raw.zones.map(band=>{
      if(!/^Waist( centre| accent)?$/.test(band.name))return band;
      const main=band.name==='Waist';
      const positions=band.positions.map((v,i)=>{
        if(i%3!==1)return v;
        if(main&&![17,18].includes(Math.abs(v-center)))throw Error('Unexpected waist profile');
        // Keep the one-unit lip on each rim. Scale the decorative strips separately.
        return main?v+Math.sign(v-center)*(width-36)/2:center+(v-center)*width/36;
      });
      return {...band,positions};
    });
    return {...raw,zones};
  }
  function build(raw,g,width){
    return rims.build(resize(raw,g,width),g,true);
  }
  function columns(scene){
    return scene.panels.flatMap(part=>Array.from({length:5},(_,i)=>{
      const points=Array.from({length:9},(_,k)=>rims.vertex(part,5*k+i));
      const chord=m.len(m.sub(points[8],points[0]));
      const path=points.slice(1).reduce((s,v,j)=>s+m.len(m.sub(v,points[j])),0);
      if(!(path>0&&chord<=path+1e-7))throw Error('Invalid column');
      return {panel:part.name,column:i,path,chord};
    }));
  }
  function bound(rest,posed){
    if(rest.length!==posed.length||!rest.length)throw Error('Missing columns');
    let worst;
    for(const [i,{panel,column,chord,path}] of posed.entries()){
      const standing=rest[i].path;
      if(panel!==rest[i].panel||column!==rest[i].column||!(standing>0&&chord<=path+1e-7))
        throw Error('Column comparison mismatch');
      // Triangle inequality: at least one of the eight edges must grow by this much.
      const floor=100*Math.max(0,chord/standing-1);
      if(!worst||floor>worst.floor)worst={floor,panel,column,standing,chord,path};
    }
    return worst;
  }
  return {widths,resize,build,columns,bound};
})();
if(typeof module!=='undefined')module.exports=waistWidth;
