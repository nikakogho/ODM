// Geometric reference only. The posed harness and its collision checks never change.
const panelLengths=(()=>{
  const pairs={
    sides:[['L front','L back'],['R front','R back']],
    diagonal:[['L front','R back'],['R front','L back']]
  };
  function dimensions(panel){
    const v=panel.positions;
    if(v.length!==135)throw Error('Expected five columns of nine points');
    const distance=(i,j)=>Math.hypot(v[i]-v[j],v[i+1]-v[j+1],v[i+2]-v[j+2]);
    return Array.from({length:5},(_,column)=>{
      const i=3*column;
      let path=0;
      for(let j=i;j<i+120;j+=15)path+=distance(j,j+15);
      return {path,chord:distance(i,i+120)};
    });
  }
  function offsets(rest,posed,key){
    const lookup=(panel,list)=>list.find(p=>p.name===panel);
    const change=name=>{
      const a=dimensions(lookup(name,rest)),b=dimensions(lookup(name,posed));
      return b.reduce((v,t,i)=>v+(t.chord-a[i].chord),0)/a.length;
    };
    const out={};
    for(const [a,b] of pairs[key]){
      out[a]=(change(a)-change(b))/2;
      out[b]=-out[a];
    }
    return out;
  }
  function reference(rest,delta,fraction=1){
    if(!Number.isFinite(fraction)||fraction<0||fraction>1)throw Error('Invalid fraction');
    return rest.map(panel=>{
      if(panel.family==='lower')return panel;
      const v=panel.positions,positions=v.slice();
      for(const [i,{path}] of dimensions(panel).entries()){
        const shift=fraction*delta[panel.name]/path;
        if(!Number.isFinite(shift)||shift<=-1)throw Error('Invalid virtual length');
        for(let j=1;j<=8;j++)for(let k=0;k<3;k++){
          const start=i*3+k,end=start+15*j;
          positions[end]+=shift*(v[end]-v[start]);
        }
      }
      return {...panel,positions,score:undefined};
    });
  }
  return {pairs,dimensions,offsets,reference};
})();
if(typeof module!=='undefined')module.exports=panelLengths;
