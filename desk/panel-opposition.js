// Reference paths only. All signs are relative to the same build at standing.
const opposition=(()=>{
  const lengths=typeof module==='undefined'?panelLengths:require('./panel-lengths');
  const mean=v=>v.reduce((a,b)=>a+b,0)/v.length;
  function choices(front,back){
    if([front,back].some(v=>v.length!==5||!v.every(Number.isFinite)))throw Error('Expected five finite changes');
    const a=mean(front),b=mean(back),partial=(a-b)/4;
    const opposite=a*b<0?partial:0;
    const capped=Math.sign(opposite)*Math.min(Math.abs(opposite),Math.abs(a),Math.abs(b));
    const s=Math.sign(capped);
    // A continuous alternative that cannot assign more than any one endpoint change.
    const unanimous=s*Math.max(0,Math.min(Math.abs(capped),...front.map(v=>s*v),...back.map(v=>-s*v)));
    return {partial,opposite,capped,unanimous};
  }
  function plans(rest,posed){
    const changes={};
    for(const p of rest.filter(z=>z.family==='upper')){
      const a=lengths.dimensions(p),b=lengths.dimensions(posed.find(v=>v.name===p.name));
      changes[p.name]=a.map((v,i)=>b[i].chord-v.chord);
    }
    const out={};
    for(const [front,back] of lengths.pairs.diagonal){
      const rules=choices(changes[front],changes[back]);
      for(const [rule,d] of Object.entries(rules)){
        const offsets=out[rule]??={};
        offsets[front]=d;
        offsets[back]=-d;
      }
    }
    return out;
  }
  return {plans,choices};
})();
if(typeof module!=='undefined')module.exports=opposition;
