// Unoccupied drawing study. Match each upper strip to five points on the lower chest rim.
const chestRim=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const bands=typeof module==='undefined'?rigBands:require('./rig-bands');
  const rims=typeof module==='undefined'?waistRims:require('./waist-rims');
  const tau=2*Math.PI;
  const chest=scene=>scene.zones.find(z=>z.name==='Chest');
  function columns(parts,n){
    let grid=Array.from({length:n},(_,i)=>({angle:i*tau/n}));
    for(const part of parts.filter(z=>z.family==='upper')){
      const s=part.name[0]==='L'?-1:1,f=part.name.endsWith('front')?1:-1;
      const arc=Array.from({length:5},(_,i)=>{
        const a=s*.6+(i/4-.5)*f*.45;
        return {angle:((f>0?a:Math.PI-a)+tau)%tau,name:part.name,i};
      }).sort((a,b)=>a.angle-b.angle);
      if(arc[4].angle-arc[0].angle>.46)throw Error('Unexpected chest arc');
      grid=grid.filter(v=>v.angle<arc[0].angle||v.angle>arc[4].angle).concat(arc);
    }
    return grid.sort((a,b)=>a.angle-b.angle);
  }
  function build(scene,g){
    const original=chest(scene),n=original.positions.length/12;
    if(!Number.isInteger(n)||n%4)throw Error('Unexpected chest resolution');
    const grid=columns(scene.panels,n),matches={};
    for(const p of scene.panels.filter(v=>v.family==='upper')){
      const ids=Array.from({length:5},(_,i)=>grid.findIndex(r=>r.name===p.name&&r.i===i));
      if(ids.includes(-1)||ids.slice(1).some((v,j)=>v!==ids[j]+1))throw Error('Unmatched arc');
      matches[p.name]=ids;
    }
    const rows=[-10.5,-9.5,9.5,10.5].map((y,j)=>grid.map(({angle:a})=>{
      const inset=(j===0||j===3)?.9:0;
      const point=g.spine.point((g.A+7-inset)*Math.sin(a),g.H+y,(g.B+5-inset)*Math.cos(a));
      return bands.chestSide(point,g,'dip',a);
    }));
    const raw=m.surface('Chest',original.group,original.color,rows,true);
    const band=bands.deform({zones:[raw],panels:[]},g).zones[0];
    return {...scene,zones:scene.zones.map(z=>z===original?band:z),chestMatches:matches};
  }
  function check(scene){
    const belt=chest(scene);
    let worst=0;
    for(const p of scene.panels.filter(v=>v.family==='upper')){
      for(const [i,j] of scene.chestMatches[p.name].entries())
        worst=Math.max(worst,m.len(m.sub(rims.vertex(belt,j),rims.vertex(p,40+i))));
    }
    if(!(worst<1e-7))throw Error('Unmatched chest rim');
    rims.check(scene);
    return worst;
  }
  function join(scene,g,key){
    if(!['shift','direct'].includes(key))throw Error('Unknown chest join');
    const belt=chest(scene);
    const panels=scene.panels.map(p=>{
      if(p.family==='lower')return p;
      const positions=p.positions.slice();
      for(const [i,j] of scene.chestMatches[p.name].entries()){
        const end=rims.vertex(belt,j),start=rims.vertex(p,i),diff=m.sub(end,rims.vertex(p,40+i));
        for(let row=1;row<=8;row++){
          const id=row*5+i;
          const point=row===8?end:key==='direct'?m.mix(start,end,row/8):
            m.add(rims.vertex(p,id),m.mul(diff,row/8));
          for(let k=0;k<3;k++)positions[3*id+k]=point[k];
        }
      }
      const moved=bands.deform({panels:[{...p,positions}],zones:[]},g).panels[0];
      for(let i=0;i<15;i++){
        moved.positions[i]=positions[i];moved.positions[120+i]=positions[120+i];
      }
      return {...moved,score:undefined};
    });
    const out={...scene,panels};
    check(out);
    return out;
  }
  return {columns,build,check,chest,join};
})();
if(typeof module!=='undefined')module.exports=chestRim;
