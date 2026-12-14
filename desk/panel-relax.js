// Numerical experiment only. Relax interior vertices and keep both ends pinned.
const panelRelax=(()=>{
  const r=typeof module==='undefined'?rigPanels:require('./rig-panels');
  const b=typeof module==='undefined'?rigBands:require('./rig-bands');
  const rims=typeof module==='undefined'?waistRims:require('./waist-rims');
  const lengths=typeof module==='undefined'?panelLengths:require('./panel-lengths');
  const opposite=typeof module==='undefined'?opposition:require('./panel-opposition');
  function edges(part){
    return r.lengths(Array.from({length:9},(_,j)=>Array.from({length:5},(_,i)=>rims.vertex(part,5*j+i))));
  }
  function project(g,positions){
    const mesh={name:'upper',group:'Transition',positions};
    const result=b.deform({panels:[mesh],zones:[]},g).panels[0].positions;
    let max=0;
    for(let i=15;i<120;i++){
      max=Math.max(max,Math.abs(result[i]-positions[i]));
      positions[i]=result[i];
    }
    return max;
  }
  function targets(rest,scene,key){
    if(key==='fixed')return rest.panels;
    const delta=opposite.plans(rest.panels,scene.panels)[key];
    if(!delta)throw Error('Unknown rule');
    return lengths.reference(rest.panels,delta);
  }
  function solve(scene,g,refs,passes){
    if(!Number.isInteger(passes)||passes<0||passes>96)throw Error('Invalid pass count');
    const panels=scene.panels.map((p,i)=>{
      if(p.name!==refs[i].name)throw Error('Changed correspondence');
      if(p.family==='lower')return p;
      const positions=p.positions.slice();
      const step=r.relax(positions,edges(refs[i]),passes,v=>project(g,v));
      if(positions.some((v,j)=>!Number.isFinite(v)||((j<15||j>=120)&&v!==p.positions[j])))
        throw Error('Moved a pinned vertex or lost a coordinate');
      return {...p,positions,step,score:undefined};
    });
    const out={...scene,panels};
    rims.check(out);
    return out;
  }
  return {edges,project,targets,solve};
})();
if(typeof module!=='undefined')module.exports=panelRelax;
