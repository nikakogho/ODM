// In the virtual study only the third and fourth rows differ between the two curves.
const shoulderBlend=(()=>{
  const front=typeof module==='undefined'?shoulderFront:require('./shoulder-front');
  const steps=[0,.25,.5,.75,1];
  function move(part,g,amount){
    if(!steps.includes(amount))throw Error('Unknown curve fraction');
    const short=front.move(part,g,'two'),long=front.move(part,g,'medium');
    if(amount===0||short===part)return short;
    if(amount===1)return long;
    const positions=short.positions.slice();
    for(let i=27;i<45;i++)positions[i]+=amount*(long.positions[i]-positions[i]);
    return {...short,positions};
  }
  // The input is an ordered list of standing conflicts. Never use future poses here.
  function choose(blocked){
    if(blocked.length!==steps.length||blocked.some(x=>typeof x!=='boolean'))
      throw Error('Incomplete standing screen');
    function highest(ids){
      const i=ids.find(k=>!blocked[k]);
      return i===undefined?1:steps[i];
    }
    return {long:1,short:0,binary:highest([4,0]),three:highest([4,2,0]),five:highest([4,3,2,1,0])};
  }
  return {steps,move,choose};
})();
if(typeof module!=='undefined')module.exports=shoulderBlend;
