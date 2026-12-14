// Independent virtual motion hypotheses. There is no mounting or force model.
const fixedGear=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const b=typeof module==='undefined'?rigBands:require('./rig-bands');
  const c=typeof module==='undefined'?carried:require('./carried');
  const {add,sub,mul,cross,len}=m;
  const labels={pelvis:'Back · follows waist',trunk:'Back · follows torso',fit:'Back · follows panels',
    pivot:'Back · panel rotation only',sides:'Both sides',off:'Harness only'};
  const scale=p=>1728/p.stature;
  const center=points=>mul(points.reduce(add,[0,0,0]),1/points.length);
  // Jacobi diagonalisation of the symmetric quaternion objective. Choose
  // the largest algebraic eigenvalue (the magnitude can tie for planar data).
  function eigen(a){
    const n=a.length;
    const v=a.map((row,i)=>row.map((_,j)=>Number(i===j)));
    for(let step=0;step<64;step++){
      let p=0,q=1;
      for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){
        if(Math.abs(a[i][j])>Math.abs(a[p][q])){p=i;q=j}
      }
      if(Math.abs(a[p][q])<1e-12)break;
      const ang=.5*Math.atan2(2*a[p][q],a[q][q]-a[p][p]);
      const cs=Math.cos(ang),sn=Math.sin(ang);
      const update=r=>{
        const vp=r[p],vq=r[q];
        r[p]=cs*vp-sn*vq;r[q]=sn*vp+cs*vq;
      };
      v.forEach(update);a.forEach(update);
      for(let k=0;k<n;k++){
        const x=a[p][k],y=a[q][k];
        a[p][k]=cs*x-sn*y;a[q][k]=sn*x+cs*y;
      }
      a[p][q]=a[q][p]=0;
    }
    const diag=a.map((row,i)=>row[i]),k=diag.indexOf(Math.max(...diag));
    const sorted=diag.slice().sort((x,y)=>y-x);
    if(!(sorted[0]-sorted[1]>1e-9))throw Error('Ambiguous rigid fit');
    return v.map(row=>row[k]);
  }
  function fit(source,target){
    if(source.length!==target.length||source.length<3)throw Error('Unmatched points');
    const a=center(source),d=center(target),s=Array.from({length:3},()=>[0,0,0]);
    source.forEach((x,i)=>{
      const u=sub(x,a),w=sub(target[i],d);
      for(let j=0;j<3;j++)for(let k=0;k<3;k++)s[j][k]+=u[j]*w[k];
    });
    const [[xx,xy,xz],[yx,yy,yz],[zx,zy,zz]]=s;
    const [w,...v]=eigen([
      [xx+yy+zz,yz-zy,zx-xz,xy-yx],
      [yz-zy,xx-yy-zz,xy+yx,xz+zx],
      [zx-xz,xy+yx,-xx+yy-zz,yz+zy],
      [xy-yx,xz+zx,yz+zy,-xx-yy+zz]
    ]);
    const rotate=p=>add(p,mul(cross(v,add(cross(v,p),mul(p,w))),2));
    return {rotate,move:p=>add(d,rotate(sub(p,a)))};
  }
  function sample(scene){
    const ends=[],interior=[];
    for(const side of ['L','R']){
      const strip=scene.panels.find(p=>p.name===side+' back');
      if(!strip||strip.positions.length!==135)throw Error('Two intact back strips required');
      const at=(i,j)=>strip.positions.slice(15*i+3*j,15*i+3*j+3);
      ends.push(at(0,2),at(8,2));
      for(let i=1;i<8;i++)for(let j=0;j<5;j++)interior.push(at(i,j));
    }
    return {ends,interior};
  }
  function reference(p,custom){
    const q=m.standing(),g=m.shape(p,q);
    const scene=custom||b.shoulders(b.simulate(p,q),g,-1);
    return {g,points:sample(scene)};
  }
  function transform(ref,points){
    return fit(ref.points.ends,points.ends);
  }
  function follow(ref,points,size,pivot=false){
    const t=transform(ref,points),o=ref.g.spine.o;
    const move=p=>pivot?add(o,t.rotate(sub(p,o))):t.move(p);
    return c.boxes(ref.g,'pelvis',size).map(box=>({...box,
      center:move(box.center),axes:box.axes.map(t.rotate)}));
  }
  function inspect(scene,g,ref,points,layout,size,rise=0,direction=m.Y){
    if(layout!=='fit'&&layout!=='pivot')return c.inspect(scene,g,layout,size,10,rise,direction);
    const harness=[...scene.panels,...scene.zones.filter(b.primary)];
    return follow(ref,points,size,layout==='pivot').map(box=>({box,
      body:scene.body.filter(p=>c.crosses(box,p)).map(p=>p.name),
      harness:harness.filter(p=>c.crosses(box,p)).map(p=>p.name)
    }));
  }
  function distance(box,point){
    const v=c.local(box,point);
    return Math.hypot(...v.map((x,i)=>Math.max(0,Math.abs(x)-box.half[i])));
  }
  function measure(ref,points,hits,size){
    const boxes=hits.map(h=>h.box),start=c.boxes(ref.g,'pelvis',size);
    const height=2*start[0].half[1],factor=100/height;
    // Both blocks move as a rigid pair, so either local frame works.
    const residuals=points.interior.map((v,i)=>len(sub(
      c.local(boxes[0],v),c.local(start[0],ref.points.interior[i]))));
    const gaps=points.ends.map((v,i)=>{
      const nearest=(group,p)=>Math.min(...group.map(box=>distance(box,p)));
      return factor*(nearest(boxes,v)-nearest(start,ref.points.ends[i]));
    });
    return {rms:factor*Math.sqrt(residuals.reduce((a,v)=>a+v*v,0)/residuals.length),
      peak:factor*Math.max(...residuals),waist:Math.max(0,gaps[0],gaps[2]),chest:Math.max(0,gaps[1],gaps[3])};
  }
  return {labels,scale,fit,sample,reference,follow,inspect,distance,measure};
})();
if(typeof module!=='undefined')module.exports=fixedGear;
