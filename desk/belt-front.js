// Virtual waist rim comparison. Alter the two upper rows in front before contouring.
// Retain the curved lower rows and every hip and rear connection exactly.
const beltFront=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const bands=typeof module==='undefined'?rigBands:require('./rig-bands');
  const rims=typeof module==='undefined'?waistRims:require('./waist-rims');
  const chest=typeof module==='undefined'?chestRim:require('./chest-rim');
  const drops=[0,4.5,9,13.5,18];
  function weight(angle){
    const t=m.clamp((72-Math.abs(angle)*180/Math.PI)/30);
    return t*t*(3-2*t);
  }
  function prepare(base,g){
    const raw=rims.grid(base,g).replacement;
    const count=raw.positions.length/12;
    const w=Math.max(g.W,g.P)+6.1,d=Math.max(g.D,g.Q)+5.1;
    const weights=Array.from({length:count},(_,i)=>{
      const [x,y,z]=rims.vertex(raw,i);
      if(Math.abs(Math.hypot(x/w,z/d)-1)>1e-7||Math.abs(y-g.h+28)>1e-7)
        throw Error('Unexpected waist');
      return weight(Math.atan2(x/w,z/d));
    });
    return {raw,count,weights};
  }
  function change(scene,g,ref,amount){
    if(!drops.includes(amount))throw Error('Unknown drawing');
    if(!amount)return scene;
    const {raw,count,weights}=ref,belt=rims.waist(scene);
    if(belt.positions.length!==raw.positions.length)throw Error('Different grids');
    const positions=raw.positions.slice();
    for(let j=2;j<=3;j++)for(let i=0;i<count;i++)
      positions[3*(j*count+i)+1]-=amount*weights[i];
    const top=bands.deform({zones:[{...raw,positions}],panels:[]},g).zones[0];
    const revised={...belt,positions:belt.positions.slice(0,6*count).concat(top.positions.slice(6*count))};
    const panels=scene.panels.map((p,j)=>{
      if(p.family==='lower')return p;
      const start=scene.matches[j].flatMap(id=>rims.vertex(revised,id));
      if(!p.name.endsWith('front')){
        if(start.some((v,i)=>v!==p.positions[i]))throw Error('Rear moved');
        return p;
      }
      return {...p,positions:start.concat(p.positions.slice(15))};
    });
    const zones=scene.zones.map(z=>z===belt?revised:z);
    const joined=chest.join({...scene,panels,zones},g,'direct');
    for(const [i,z] of joined.panels.entries())if(!z.name.endsWith('front')&&
      z.positions.some((v,k)=>scene.panels[i].positions[k]!==v))throw Error('Unrelated change');
    return joined;
  }
  return {drops,weight,prepare,change};
})();
if(typeof module!=='undefined')module.exports=beltFront;
