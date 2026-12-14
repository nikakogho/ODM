'use strict';
// Intersect a triangle against the common interior of all placements in a cell.
// A tree of union boxes skips whole groups. Only a hit at a leaf removes a cell.
const fs=require('node:fs'),m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const {profiles}=require('../project/rig-profiles'),front=require('./belt_front');
const {enters}=require('../desk/carried');
function bounds(lo,hi){
  return {lo,hi,centre:lo.map((x,k)=>(hi[k]+x)/2),half:lo.map((x,k)=>(hi[k]-x)/2)};
}
function leaf(low,mm,pair,index){
  const lo=low.map((x,k)=>Math.min(x+1,[310,420,350][k]-mm[k])),hi=low.map((x,k)=>x+mm[k]);
  if(!pair){lo[0]=-mm[0]/2;hi[0]=mm[0]/2}
  if(lo.some((x,k)=>x>=hi[k]))throw Error('Empty common interior');
  return {...bounds(lo,hi),index};
}
function tree(nodes){
  if(nodes.length===1)return nodes[0];
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(v=>-v);
  for(const node of nodes)for(let j=0;j<3;j++){
    lo[j]=Math.min(lo[j],node.lo[j]);hi[j]=Math.max(hi[j],node.hi[j]);
  }
  const extent=hi.map((v,k)=>v-lo[k]-(nodes[0].hi[k]-nodes[0].lo[k]));
  const k=extent.indexOf(Math.max(...extent));
  nodes.sort((a,b)=>a.lo[k]-b.lo[k]);
  const mid=nodes.length>>>1;
  return {...bounds(lo,hi),left:tree(nodes.slice(0,mid)),right:tree(nodes.slice(mid))};
}
function visit(node,a,b,c,x0,y0,z0,x1,y1,z1){
  if(node.dead||x1<=node.lo[0]||y1<=node.lo[1]||z1<=node.lo[2]||
     x0>=node.hi[0]||y0>=node.hi[1]||z0>=node.hi[2])return 0;
  const centre=node.centre;
  if(!enters([m.sub(a,centre),m.sub(b,centre),m.sub(c,centre)],node.half))return 0;
  if(!node.left){node.dead=true;return 1}
  const count=visit(node.left,a,b,c,x0,y0,z0,x1,y1,z1)+visit(node.right,a,b,c,x0,y0,z0,x1,y1,z1);
  node.dead=node.left.dead&&node.right.dead;
  return count;
}
function make(groups){
  return groups.map(g=>{
    const all=[],roots=[];
    for(const {mm,cells} of g.orientations){
      const leaves=cells.map(p=>leaf(p,mm,g.pair,all.length));
      for(const v of leaves)all.push(v);
      if(leaves.length)roots.push(tree(leaves));
    }
    return {roots,all,pair:g.pair};
  });
}
function mark(groups,a,b,c){
  const x0=Math.min(a[0],b[0],c[0]),x1=Math.max(a[0],b[0],c[0]);
  const y0=Math.min(a[1],b[1],c[1]),y1=Math.max(a[1],b[1],c[1]);
  const z0=Math.min(a[2],b[2],c[2]),z1=Math.max(a[2],b[2],c[2]);
  let count=0;
  for(const g of groups)for(const root of g.roots){
    if(root.dead)continue;
    count+=visit(root,a,b,c,x0,y0,z0,x1,y1,z1);
    if(g.pair&&x0<0&&-x0>root.lo[0]&&-x1<root.hi[0]&&y1>root.lo[1]&&y0<root.hi[1]&&z1>root.lo[2]&&z0<root.hi[2]){
      const mirror=v=>[-v[0],v[1],v[2]];
      count+=visit(root,mirror(a),mirror(b),mirror(c),-x1,y0,z0,-x0,y1,z1);
    }
  }
  return count;
}
function mesh(p,n,q,ref){
  const scene=front.scenes(p,q,n,ref,[13.5])['13.5'],s=m.shape(p,q).spine,scale=p.stature/640;
  return [...scene.body,...scene.panels,...scene.zones.filter(bands.primary)].map(part=>{
    const v=part.positions,pts=[];
    for(let i=0;i<v.length;i+=3){
      const d=m.sub([v[i],v[i+1],v[i+2]],s.o);
      pts.push([scale*m.dot(d,s.x),scale*m.dot(d,s.y),scale*m.dot(d,s.z)]);
    }
    return {pts,indices:part.indices,name:part.name};
  });
}
function simulate(rows,id,n,frames){
  const p=profiles.find(v=>v.id===id),ref=front.reference(p,n),groups=make(rows),hits=[];
  const poses=frames||[m.standing(),...require('../project/rig-poses').poses];
  for(let i=0;i<poses.length;i++){
    for(const {pts,indices:f,name} of mesh(p,n,poses[i],ref)){
      for(let j=0;j<f.length;j+=3){
        const a=pts[f[j]],b=pts[f[j+1]],c=pts[f[j+2]];
        if(mark(groups,a,b,c))hits.push({i,name,t:j/3,vertices:[...a,...b,...c]});
      }
    }
  }
  return {hits,counts:groups.map(g=>g.all.reduce((a,v)=>a+Number(!v.dead),0)),frames:poses.length};
}
if(require.main===module){
  const {file,id,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(simulate(JSON.parse(fs.readFileSync(file)),id,n,frames)));
}
module.exports={make,mark,mesh,simulate};
