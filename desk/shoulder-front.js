// Compare shorter changes to the front of a virtual shoulder strip.
// Move every point in a row together. Both ends and the upper arch stay fixed.
const shoulderFront=(()=>{
  const previous=typeof module==='undefined'?shoulderShape:require('./shoulder-shape');
  const weights={one:[.65,0],half:[.65,.5],two:[.65,1]};
  const keys=['base','medium',...Object.keys(weights)];
  function move(part,g,key){
    if(!Object.hasOwn(weights,key))return previous.move(part,g,key);
    if(!/^[LR] (yoke|inset)$/.test(part.name))return part;
    if(part.positions.length!==99)throw Error('Unexpected shoulder grid');
    const positions=part.positions.slice();
    const shift=(part.name[0]==='L'?1:-1)*previous.levels.medium*g.S;
    for(let j=0;j<2;j++)for(let i=9*(j+1);i<9*(j+2);i++)
      positions[i]+=g.spine.x[i%3]*shift*weights[key][j];
    return {...part,positions};
  }
  function apply(scene,g,key){
    return {...scene,zones:scene.zones.map(z=>move(z,g,key))};
  }
  return {move,apply,keys,weights};
})();
if(typeof module!=='undefined')module.exports=shoulderFront;
