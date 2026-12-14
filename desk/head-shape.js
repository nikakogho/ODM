// Standing torso coordinates only. All heights share the survey waist reference.
const headShape=(()=>{
  function reshape(part,n,adjust){
    const v=part.positions.slice();
    for(let i=0;i<v.length;i+=3){
      const [x,y,z]=adjust(v[i],v[i+1],v[i+2],Math.floor(i/(3*n)));
      v[i]=x;v[i+1]=y;v[i+2]=z;
    }
    return {...part,positions:v};
  }
  function variants(scene,g,n,{profile,vertical,crown,breadth,length}){
    const scale=640/profile.stature;
    if(![scale,vertical,crown,breadth,length].every(x=>Number.isFinite(x)&&x>0)||
       crown<=vertical||Math.abs(g.neck-vertical*scale)>1e-7||g.spine.y[1]!==1)
      throw Error('Expected a standing model with the vertical reference');
    const [head,neck,trunk]=['Head','Neck','Trunk'].map(name=>scene.body.find(z=>z.name===name));
    if(head.positions.length!==24*n||neck.positions.length!==9*n||trunk.positions.length!==24*n)
      throw Error('Unexpected rings');
    const origin=g.h+g.neck,shoulder=g.h+g.U;
    const sy=(crown-vertical)*scale/91,sx=breadth*scale/64,sz=length*scale/72;
    const tall=reshape(head,n,(x,y,z)=>[x,origin+sy*(y-origin),z]);
    const paired=reshape(tall,n,(x,y,z)=>[sx*x,y,sz*z]);
    // Compare changing the last two trunk heights alone, then the lower neck row too.
    function slope(rise){
      return reshape(trunk,n,(x,y,z,j)=>[x,j<6?y:shoulder+(y-shoulder)*rise/22,z]);
    }
    const rise=g.neck-g.U,top=slope(rise),limited=Math.min(22,rise);
    const lower=reshape(neck,n,(x,y,z,j)=>[x,j===0?shoulder+9*limited/22:y,z]);
    return {vertical:{head,neck,trunk},tall:{head:tall,neck,trunk},paired:{head:paired,neck,trunk},
      slope:{head:paired,neck,trunk:top},limited:{head:paired,neck,trunk:slope(limited)},
      linked:{head:paired,neck:lower,trunk:slope(limited)}};
  }
  return {variants};
})();
if(typeof module!=='undefined')module.exports=headShape;
