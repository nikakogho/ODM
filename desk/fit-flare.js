// Optional reshaping of the six elliptical vest bands in the visual study.
// Split long faces at the waist so the upper outline remains unchanged.
const fitFlare=(()=>{
  const names=['Inner liner','Outer band','Upper binding','Lower binding','Centre stripe','Waist accent'];
  const n=80, stride=n*3;
  function reshape(part,delta){
    const p=part.positions;
    if(p.length!==8*stride)throw Error('Unexpected band topology');
    if(p.every((x,i)=>i%3!==1||x>=0))return part;
    const positions=[],indices=[];
    for(let start=0;start<p.length;start+=stride){
      const y=p[start+1],next=(start+stride)%p.length,v=p[next+1];
      for(let i=0;i<n;i++){
        const k=start+i*3;
        const shift=delta*Math.max(0,-y/44)*Math.sin(i/n*2*Math.PI);
        positions.push(p[k]+shift,y,p[k+2]);
      }
      if(y*v<0){
        for(let i=0;i<stride;i+=3){
          const interp=k=>p[start+k]+(p[next+k]-p[start+k])*(-y/(v-y));
          positions.push(interp(i),0,interp(i+2));
        }
      }
    }
    const normals=Array(positions.length).fill(0);
    function face(a,b,c){
      indices.push(a,b,c);
      const x=positions;
      const u=[0,1,2].map(i=>x[3*b+i]-x[3*a+i]);
      const v=[0,1,2].map(i=>x[3*c+i]-x[3*a+i]);
      const normal=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
      const length=Math.hypot(...normal);
      if(!length)throw Error('Degenerate band face');
      for(const vertex of [a,b,c])for(let j=0;j<3;j++)normals[3*vertex+j]+=normal[j]/length;
    }
    for(let a=0;a<positions.length/3;a+=n){
      const b=(a+n)%(positions.length/3);
      for(let i=0;i<n;i++){
        const j=(i+1)%n;
        face(a+i,a+j,b+i);face(b+i,a+j,b+j);
      }
    }
    for(let i=0;i<normals.length;i+=3){
      const length=Math.hypot(normals[i],normals[i+1],normals[i+2]);
      if(!length)throw Error('Invalid band normal');
      for(let k=0;k<3;k++)normals[i+k]/=length;
    }
    return {...part,positions,indices,normals};
  }
  function apply(parts,delta){
    if(!Number.isFinite(delta)||delta<0)throw Error('Invalid visual offset');
    if(delta===0)return parts;
    return parts.map(p=>names.includes(p.name)?reshape(p,delta):p);
  }
  return {apply,names};
})();
if(typeof module!=='undefined')module.exports=fitFlare;
