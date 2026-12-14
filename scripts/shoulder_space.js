'use strict';
// Separate tests for adjacent panels and for the head and neck surfaces in the torso frame.
const source=require('./shoulder_map'),shape=require('../desk/shoulder-shape'),motion=require('./panel_motion');
const m=require('../desk/rig-model'),j=require('../desk/rig-joins'),{crossingFaces}=require('./rig_audit');
const keys=Object.keys(shape.levels),{dot,sub,add,mul,len}=m;
function edges(part){
  const ids=part.indices,seen=new Set(),out=[];
  for(let i=0;i<ids.length;i++){
    const a=ids[i],b=ids[i%3===2?i-2:i+1],tag=Math.min(a,b)+':'+Math.max(a,b);
    if(seen.has(tag))continue;
    seen.add(tag);
    const p=j.vertex(part,a),d=sub(j.vertex(part,b),p);
    out.push({p,d,size:dot(d,d)});
  }
  return out;
}
// Edge endpoints are already covered by the bidirectional vertex-to-face checks.
function interior(a,b){
  const w=sub(a.p,b.p),u=dot(a.d,w),v=dot(b.d,w),c=dot(a.d,b.d);
  const det=a.size*b.size-c*c;
  if(det<=1e-14*a.size*b.size)return Infinity;
  const t=(c*v-b.size*u)/det,r=(a.size*v-c*u)/det;
  if(t<=0||t>=1||r<=0||r>=1)return Infinity;
  return len(sub(add(w,mul(a.d,t)),mul(b.d,r)));
}
function separation(a,b){
  if(crossingFaces(a,[b]).length)return 0;
  let best=Infinity;
  for(const [part,target] of [[a,b],[b,a]]){
    const faces=j.triangles(target);
    for(let i=0;i<part.positions.length/3;i++)
      best=Math.min(best,j.nearest(j.vertex(part,i),faces).distance);
  }
  const other=edges(b);
  for(const e of edges(a))for(const f of other)best=Math.min(best,interior(e,f));
  if(!Number.isFinite(best))throw Error('Invalid separation');
  return best;
}
function path(strip){
  const points=Array.from({length:11},(_,i)=>j.vertex(strip,i*3+1));
  return points.slice(1).reduce((d,p,i)=>d+len(sub(p,points[i])),0);
}
function geometry(p,resolution){
  const {scene,g}=source.make(p,m.standing(),resolution),strips=source.yokes(scene),out={};
  const find=name=>scene.body.find(b=>b.name===name);
  for(const key of keys){
    const next=strips.map(z=>shape.move(z,g,key));
    const gap=name=>Math.min(...next.map(z=>separation(z,find(name))));
    out[key]={head:gap('Head'),neck:gap('Neck'),
      pathChange:Math.max(...next.map((z,i)=>100*(path(z)/path(strips[i])-1)))};
  }
  return out;
}
function replay(p,frames){
  return frames.map(([clip,group,q])=>{
    const {scene,g}=source.make(p,q),targets=source.targets(scene.panels);
    const row={profile:p.id,clip,group};
    for(const key of keys){
      row[key]=source.yokes(scene).flatMap(z=>Object.keys(source.trace(shape.move(z,g,key),targets))
        .map(name=>z.name+' / '+name));
    }
    return row;
  });
}
function summary(rows){
  const out={n:rows.length};
  for(const key of keys){
    const pairs=rows.map(row=>row[key]);
    const added=rows.map(row=>row[key].filter(pair=>!row.base.includes(pair)));
    out[key]={total:pairs.filter(v=>v.length).length,pairs:source.count(pairs),
      added:added.filter(v=>v.length).length,addedNames:source.count(added)};
  }
  return out;
}
function viewer(){
  const {profiles,poses}=source,body={};
  for(const n of [28,56])body[n]=Object.fromEntries(profiles.map(p=>[p.id,geometry(p,n)]));
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q])));
  return {body,standing:summary(rows.filter(r=>r.group==='stand')),moving:summary(rows.filter(r=>r.group!=='stand'))};
}
function combine(parts){
  return motion.combine(parts,summary,(a,b)=>{if(a.n!==b.n)throw Error('Mismatched samples')},
    require('../project/shoulder-map'));
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={edges,interior,separation,path,geometry,replay,summary,viewer,combine};
