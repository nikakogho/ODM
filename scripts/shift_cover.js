'use strict';
// A vertex inside a box excludes a volume in translation space. Keep only
// vertices used by a mesh face. Shrink each exclusion by 0.001 mm per face.
const {mesh}=require('./front_scan'), front=require('./belt_front'),m=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const eps=.001;
function cover(points,lower,upper){
  // Every slab includes both boundaries. Require the vertex to stay inside
  // throughout the slab and the entire allowed lateral range.
  if(!(lower[1]<upper[1]&&lower[2]<upper[2]&&lower[0]<=upper[0]))throw Error('Invalid region');
  let max=-Infinity,proof=new Set(),at=null;
  const sorted=points.slice().sort((a,b)=>b.far-a.far);
  for(let y=lower[1];y<upper[1];y+=1){
    const top=Math.min(y+1,upper[1]);
    let cursor=upper[2],i=0;
    while(cursor>=lower[2]){
      let next=cursor,w;
      while(i<sorted.length && sorted[i].far>=cursor){
        const p=sorted[i++];
        if(p.bottom<=y&&p.top>=top&&p.near<next){next=p.near;w=p}
      }
      if(!w)break;
      proof.add(w);
      cursor=next;
    }
    if(cursor>max){max=cursor;at=[y,top]}
  }
  return {max,at,proof:[...proof]};
}
function run({id,n,items,lower,upper}){
  const p=profiles.find(r=>r.id===id),ref=front.reference(p,n);
  const points=[];
  for(const [pose,q] of [m.standing(),...poses].entries()){
    for(const [part,{pts,indices}] of mesh(p,n,q,ref).entries()){
      function add(v,index,end,t,box){
          const l=v.map((d,i)=>d-box.centre[i]-box.mm[i]/2+eps);
          const h=v.map((d,i)=>d-box.centre[i]+box.mm[i]/2-eps);
          if(l[0]>lower[0]||h[0]<upper[0]||l[1]>upper[1]||h[1]<lower[1]||
              l[2]>upper[2]||h[2]<lower[2])return;
          points.push({bottom:l[1],top:h[1],near:l[2],far:h[2],pose,part,index,end,t,v,box:box.index});
      }
      for(const index of new Set(indices)){
        for(const box of items)add(pts[index],index,index,0,box);
      }
      // Also use points on faces' edges, especially where the edge enters
      // the common horizontal footprint of every translated copy of a box.
      for(let i=0;i<indices.length;i++){
        const j=indices[i],k=indices[i%3===2?i-2:i+1],a=pts[j],b=pts[k];
        if(j<k){
          // Extra edge samples where the coarse exclusion leaves a narrow gap.
          for(const box of items){
            if(Math.max(a[0],b[0])<box.centre[0]-box.mm[0]/2||
               Math.min(a[0],b[0])>box.centre[0]+box.mm[0]/2||
               Math.max(a[2],b[2])<box.centre[2]-box.mm[2]/2+lower[2]||
               Math.min(a[2],b[2])>box.centre[2]+box.mm[2]/2+upper[2])continue;
            for(let t=1/8;t<1;t+=1/8)add(m.mix(a,b,t),j,k,t,box);
          }
        }
        if(a[0]===b[0])continue;
        for(const box of items){
          const l=box.centre[0]-box.mm[0]/2+upper[0]+2*eps;
          const r=box.centre[0]+box.mm[0]/2+lower[0]-2*eps;
          if(Math.max(a[0],b[0])<l||Math.min(a[0],b[0])>r)continue;
          for(const x of [l,r]){
            const t=(x-a[0])/(b[0]-a[0]);
            if(t>0&&t<1)add(m.mix(a,b,t),j,k,t,box);
          }
        }
      }
    }
  }
  const {max,at,proof}=cover(points,lower,upper);
  return {id,n,max,at,points:proof.map(r=>[r.pose,r.part,r.index,r.end,r.t,r.box,...r.v])};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(require('node:fs').readFileSync(0,'utf8')))));
module.exports={run,cover};
