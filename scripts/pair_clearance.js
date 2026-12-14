'use strict';
// Each translation cell covers a continuum of settings. The inner box
// is common to all of them. The midpoint is one ordinary full-sized box.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {enters}=require('../desk/carried'),{region}=require('./pair_triangles');
function load(folder){
  const meta=JSON.parse(fs.readFileSync(path.join(folder,'metadata.json')));
  const batches=meta.batches.map(v=>{
    const raw=fs.readFileSync(path.join(folder,v.n+'-'+v.offset+'.bin'));
    if(crypto.createHash('sha256').update(raw).digest('hex')!==v.sha||raw.length!==v.count*96||
       JSON.stringify(v.region)!==JSON.stringify(region))throw Error('Changed triangles');
    return {v,data:new Float64Array(raw.buffer,raw.byteOffset,raw.length/8)};
  });
  if(meta.keys.length!==7927)throw Error('Frame count');
  for(const n of [28,56]){
    let offset=0;
    for(const row of meta.batches.filter(v=>v.n===n)){
      if(row.offset!==offset)throw Error('Missing batch');
      offset+=row.frames;
    }
    if(offset!==meta.keys.length)throw Error('Incomplete replay');
  }
  return {batches:batches.reverse(),keys:meta.keys};
}
function cells(group){
  const result=[];
  for(const {mm,cells} of group.orientations)for(const low of cells){
    const high=low.map((v,k)=>Math.min(v+1,[310,420,350][k]-mm[k]));
    if(!group.pair)high[0]=0;
    if(high.some((v,k)=>v<low[k])||low[2]+mm[2]/2< -85)throw Error('Corner outside search');
    result.push({mm,low,high,pair:group.pair});
  }
  if(result.length!==group.count)throw Error('Incomplete cells');
  return result;
}
function shapes(cell,mode){
  const {low,high,pair,mm}=cell;
  const centre=mm.map((w,k)=>(w+low[k]+high[k])/2);
  if(!pair)centre[0]=0;
  const half=mm.map((w,k)=>(w+(mode==='inner'?low[k]-high[k]:0))/2);
  const list=[centre];
  if(pair)list.push([-centre[0],centre[1],centre[2]]);
  return list.map(c=>{
    const a=c.map((v,k)=>v-half[k]),b=c.map((v,k)=>v+half[k]);
    if(!region.some(([lo,hi])=>c.every((_,k)=>a[k]>=lo[k]&&b[k]<=hi[k])))throw Error('Uncached box');
    return {centre:c,half,a,b};
  });
}
function hit(t,o,box){
  const {a,b,centre,half}=box;
  for(let k=2;k>=0;k--){
    const u=t[o+k],v=t[o+3+k],w=t[o+6+k];
    if(u<a[k]&&v<a[k]&&w<a[k]||u>b[k]&&v>b[k]&&w>b[k])return false;
  }
  const point=i=>[t[i]-centre[0],t[i+1]-centre[1],t[i+2]-centre[2]];
  return enters([point(o),point(o+3),point(o+6)],half);
}
function query(cache,cell,mode,known){
  const boxes=shapes(cell,mode);
  for(const prior of known){
    if(boxes.some(box=>hit(prior.vertices,0,box)))return prior;
  }
  for(const {v,data:t} of cache.batches){
    for(let i=0;i<t.length;i+=12){
      if(hit(t,i+3,boxes[0])||boxes.length>1&&hit(t,i+3,boxes[1])){
        const row={n:v.n,pose:t[i],part:v.labels[t[i+1]],triangle:t[i+2],vertices:Array.from(t.subarray(i+3,i+12))};
        known.unshift(row);
        return row;
      }
    }
  }
  return null;
}
function study(cache,group){
  const initial=cells(group),known=[],remainder=[];
  for(const cell of initial){
    if(!query(cache,cell,'inner',known))remainder.push(cell);
  }
  const first=remainder.find(cell=>!query(cache,cell,'mid',known));
  return {group:group.group,scale:group.scale,total:initial.length,unresolved:remainder.length,
    first:first||null,known,remainder};
}
if(require.main===module){
  const [folder,input,output]=process.argv.slice(2),cache=load(folder);
  const {cases}=JSON.parse(fs.readFileSync(input));
  const rows=cases.map(v=>{
    const r=study(cache,v);
    console.log(v.group,v.scale,r.total,r.unresolved,r.known.length,r.first);
    return r;
  });
  fs.writeFileSync(output,JSON.stringify(rows),{flag:'wx'});
}
module.exports={load,cells,shapes,hit,query,study};
