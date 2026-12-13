// Orthographic software rasterizer for the static concept. No GPU or network required.
const fitRender=(()=>{
  function draw(meshes,w,h,yaw,pitch){
    const pixels=new Uint8ClampedArray(w*h*4);
    const depth=new Float32Array(w*h).fill(-Infinity);
    const s=Math.sin(yaw),c=Math.cos(yaw),u=Math.sin(pitch),v=Math.cos(pitch);
    const scale=Math.min(w/570,h/735);
    for(const mesh of meshes){
      const {indices,positions:p,normals:n,color}=mesh;
      const rgb=parseInt(color.slice(1),16),red=rgb>>16,green=(rgb>>8)&255,blue=rgb&255;
      const points=new Float32Array(p.length),light=new Float32Array(p.length);
      for(let i=0;i<p.length;i+=3){
        const x=p[i],y=p[i+1]-162,z=p[i+2],d=s*x-c*z;
        points[i]=w*.5+scale*(-c*x-s*z);
        points[i+1]=h*.5-scale*(v*y-u*d);
        points[i+2]=v*d+u*y;
        const nd=s*n[i]-c*n[i+2],nx=-c*n[i]-s*n[i+2],ny=v*n[i+1]-u*nd,nz=v*nd+u*n[i+1];
        const key=Math.max(0,-.53*nx+.68*ny+.505*nz);
        const fill=.66+.51*key+.11*ny;
        const shine=27*Math.max(0,-.32*nx+.42*ny+.843*nz)**22+16*(1-Math.max(0,nz))**3;
        light[i]=red*fill+shine;
        light[i+1]=green*fill+shine;
        light[i+2]=blue*fill+shine+4;
      }
      for(let k=0;k<indices.length;k+=3){
        const a=indices[k]*3,b=indices[k+1]*3,f=indices[k+2]*3;
        const x=points[a],y=points[a+1],bx=points[b]-x,by=points[b+1]-y,fx=points[f]-x,fy=points[f+1]-y;
        const area=bx*fy-by*fx;
        if(area>=-1e-6)continue;
        const x1=Math.max(0,Math.ceil(x+Math.min(0,bx,fx))),x2=Math.min(w-1,x+Math.max(0,bx,fx));
        const y1=Math.max(0,Math.ceil(y+Math.min(0,by,fy))),y2=Math.min(h-1,y+Math.max(0,by,fy));
        const db=fy/area,df=-by/area;
        for(let j=y1;j<=y2;j++){
          let t=((x1-x)*fy-(j-y)*fx)/area,r=((j-y)*bx-(x1-x)*by)/area;
          for(let i=x1;i<=x2;i++,t+=db,r+=df){
            const l=1-t-r;
            if(t<-.000001||r<-.000001||l<-.000001)continue;
            const q=j*w+i,z=l*points[a+2]+t*points[b+2]+r*points[f+2];
            if(z<=depth[q])continue;
            depth[q]=z;
            for(let m=0;m<3;m++)pixels[q*4+m]=l*light[a+m]+t*light[b+m]+r*light[f+m];
            pixels[q*4+3]=255;
          }
        }
      }
    }
    // Short, soft contact shadows at visible depth steps.
    const step=Math.max(1,Math.round(3*scale));
    const offsets=[1,-1,w,-w,step,-step,w*step,-w*step,step*3,-step*3,w*step*3,-w*step*3];
    for(let q=0;q<depth.length;q++){
      if(depth[q]===-Infinity)continue;
      let shade=1;
      for(const delta of offsets){
        const diff=depth[q+delta]-depth[q];
        if(diff>4&&diff<90)shade-=.037*(1-diff/100);
      }
      for(let m=0;m<3;m++)pixels[q*4+m]*=shade;
    }
    return pixels;
  }
  return {draw};
})();
if(typeof module!=='undefined')module.exports=fitRender;
