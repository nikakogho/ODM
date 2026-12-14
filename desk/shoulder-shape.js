// Alter the front arc of both virtual strips in the torso frame.
// At each row translate all three points equally. Both ends and the rear arc stay fixed.
const shoulderShape=(()=>{
  const weights=[0,.65,1,.8,.25,0,0,0,0,0,0];
  const levels={base:0,small:.08,medium:.16,large:.24};
  function move(part,g,key){
    if(!Object.hasOwn(levels,key))throw Error('Unknown strip layout');
    if(!/^[LR] (yoke|inset)$/.test(part.name)||key==='base')return part;
    if(part.positions.length!==99)throw Error('Unexpected shoulder grid');
    const delta=(part.name[0]==='L'?1:-1)*levels[key]*g.S;
    const positions=part.positions.map((x,i)=>x+g.spine.x[i%3]*delta*weights[Math.floor(i/9)]);
    return {...part,positions};
  }
  function apply(scene,g,key){
    return {...scene,zones:scene.zones.map(z=>move(z,g,key))};
  }
  return {weights,levels,move,apply};
})();
if(typeof module!=='undefined')module.exports=shoulderShape;
