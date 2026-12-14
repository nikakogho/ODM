'use strict';
// Project each clipped mesh face onto the depth axis. A triangle touching a
// box footprint excludes an interval of displacements, including any gaps
// through which an arm moves across the front assembly.
const {mesh}=require('./front_scan'),{clip}=require('./divided_space');
const m=require('../desk/rig-model'),front=require('./belt_front');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
function merge(records){
  const out=[];
  for(const r of records.sort((a,b)=>a.lo-b.lo)){
    const last=out.at(-1);
    if(!last||r.lo>last.hi)out.push({...r});
    else if(last.hi<r.hi){last.hi=r.hi;last.end=r.end}
  }
  return out;
}
function ranges({id,n,items}){
  const p=profiles.find(v=>v.id===id),ref=front.reference(p,n);
  const boxes=items.map(({centre:c,mm,index})=>({
    lo:c.map((v,i)=>v-mm[i]/2),hi:c.map((v,i)=>v+mm[i]/2),index,raw:[],inner:[]
  }));
  for(const [pose,q] of [m.standing(),...poses].entries()){
    for(const {pts,indices:f,name} of mesh(p,n,q,ref)){
      for(let i=0;i<f.length;i+=3){
        const a=pts[f[i]],b=pts[f[i+1]],c=pts[f[i+2]];
        const l=Math.min(a[0],b[0],c[0]),r=Math.max(a[0],b[0],c[0]);
        const d=Math.min(a[1],b[1],c[1]),u=Math.max(a[1],b[1],c[1]);
        for(const box of boxes){
          const {lo,hi,index}=box;
          if(l>hi[0]||r<lo[0]||d>hi[1]||u<lo[1])continue;
          for(const margin of [0,.001]){
            let pts=[a,b,c];
            for(let k=0;k<2&&pts.length;k++){
              pts=clip(clip(pts,k,1,lo[k]+margin),k,-1,hi[k]-margin);
            }
            if(!pts.length)break;
            const depths=pts.map(v=>v[2]),tag=[index,pose,name,i/3];
            const set=margin?box.inner:box.raw;
            set.push({lo:Math.min(...depths)-hi[2]+margin,hi:Math.max(...depths)-lo[2]-margin,
              start:tag,end:tag});
          }
        }
      }
    }
  }
  return {id,n,boxes:boxes.map(b=>({index:b.index,raw:merge(b.raw),inner:merge(b.inner)}))};
}
if(require.main===module)process.stdout.write(JSON.stringify(ranges(JSON.parse(require('node:fs').readFileSync(0,'utf8')))));
module.exports={ranges,merge};
