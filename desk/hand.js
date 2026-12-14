// Direction-only comparison for the mannequin. Keep wrist centre and hand size fixed.
const handMotion=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const {add,sub,mul,unit,cross,dot,len}=m;
  function rotation(from,to){
    const a=unit(from),b=unit(to),v=cross(a,b),d=dot(a,b);
    if(d< -1+1e-9)throw Error('Ambiguous wrist rotation');
    return p=>add(p,add(cross(v,p),mul(cross(v,cross(v,p)),1/(1+d))));
  }
  function move(parts,fore,target){
    const rotate=rotation(mul(fore.y,-1),target);
    const wrist=fore.point(0,-104,0);
    return parts.map(mesh=>{
      const positions=mesh.positions.slice();
      for(let i=0;i<positions.length;i+=3){
        const p=add(wrist,rotate(sub(positions.slice(i,i+3),wrist)));
        for(let j=0;j<3;j++)positions[i+j]=p[j];
      }
      return {...mesh,positions};
    });
  }
  const distal=p=>/^[LR] (hand|thumb)$/.test(p.name);
  function apply(scene,g,directions){
    const changed=new Map();
    for(const {side,fore} of g.sides){
      if(!directions[side])continue;
      const parts=scene.body.filter(p=>distal(p)&&p.name.startsWith(side));
      if(parts.length!==2)throw Error('Expected hand and thumb');
      for(const part of move(parts,fore,directions[side]))changed.set(part.name,part);
    }
    return {...scene,body:scene.body.map(p=>changed.get(p.name)||p)};
  }
  function centered(pose,arms){
    const next={...pose};
    for(const [s,k] of [['L','left'],['R','right']])next[k]={...pose[k],lowerArm:arms[s]};
    return next;
  }
  return {rotation,move,distal,apply,centered};
})();
if(typeof module!=='undefined')module.exports=handMotion;
