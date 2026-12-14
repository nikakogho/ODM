'use strict';
const rigAudit=(()=>{

// Indexed, zero-thickness surfaces supplied by the caller. No containment,
// motion between frames, inferred caps or physical clearance. As in the fit
// viewer the tolerance applies to distances projected onto unit axes.
const EPS = 1e-7;
const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const sub = (a,b) => [a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm = a => Math.sqrt(dot(a,a));
const unit = (a,length) => [a[0]/length,a[1]/length,a[2]/length];

function bounds(faces) {
  const lo=[Infinity,Infinity,Infinity], hi=[-Infinity,-Infinity,-Infinity];
  for(const f of faces) for(let k=0;k<3;k++){
    lo[k]=Math.min(lo[k],f.lo[k]);
    hi[k]=Math.max(hi[k],f.hi[k]);
  }
  return {lo,hi};
}

function mesh({name,positions,indices}) {
  if(!name || positions.length%3 || indices.length%3 || !positions.every(Number.isFinite))
    throw Error('Invalid indexed mesh '+name);
  const vertices=[], faces=[];
  for(let i=0;i<positions.length;i+=3) vertices.push([positions[i],positions[i+1],positions[i+2]]);
  let degenerate=false;
  for(let i=0;i<indices.length;i+=3){
    const a=vertices[indices[i]], b=vertices[indices[i+1]], c=vertices[indices[i+2]];
    if(!a || !b || !c) throw Error('Invalid triangle index in '+name);
    const ab=sub(b,a), ac=sub(c,a), bc=sub(c,b), n=cross(ab,ac);
    const longest=Math.max(norm(ab),norm(ac),norm(bc)), area2=norm(n);
    if(area2<=EPS*longest){ degenerate=true; continue; }
    const lo=[], hi=[];
    for(let k=0;k<3;k++){
      lo.push(Math.min(a[k],b[k],c[k]));
      hi.push(Math.max(a[k],b[k],c[k]));
    }
    faces.push({lo,hi,id:i/3,p:[a,b,c],normal:unit(n,area2)});
  }
  return {name,faces,degenerate,tree:null,incident:null,...bounds(faces)};
}

function overlap(a,b) {
  for(let k=0;k<3;k++) if(a.hi[k]+EPS<b.lo[k] || b.hi[k]+EPS<a.lo[k]) return false;
  return true;
}

function tree(faces) {
  const box=bounds(faces);
  if(faces.length<=8) return {...box,faces};
  const extent=sub(box.hi,box.lo), axis=extent.indexOf(Math.max(...extent));
  faces.sort((a,b)=>(a.lo[axis]+a.hi[axis])-(b.lo[axis]+b.hi[axis]));
  const mid=faces.length>>1;
  return {...box,left:tree(faces.slice(0,mid)),right:tree(faces.slice(mid))};
}

// A strict interior overlap in the common plane needs both triangles to
// enter the inner half-plane of every edge. Shared boundaries alone fail.
function entersEdges(a,b) {
  for(let i=0;i<3;i++){
    const start=a.p[i], edge=sub(a.p[(i+1)%3],start);
    const inward=cross(a.normal,edge), tol=EPS*norm(edge);
    if(!b.p.some(p=>dot(inward,sub(p,start))>tol)) return false;
  }
  return true;
}

function signed(point,plane) {
  const d=dot(plane.normal,sub(point,plane.p[0]));
  return Math.abs(d)<=EPS ? 0 : d;
}

// If the intersection follows a triangulation edge, require an adjoining
// face on the far side. An open edge or folded-back edge merely touches.
// Connectivity here is by index, never an assumed weld of coincident points.
function spans(part,face,dist,plane) {
  if(Math.min(...dist)<0 && Math.max(...dist)>0) return true;
  const off=dist.findIndex(d=>d!==0);
  if(off<0 || dist[(off+1)%3] || dist[(off+2)%3]) return false;
  const a=face.p[(off+1)%3], b=face.p[(off+2)%3];
  if(!part.incident){
    part.incident=new Map();
    for(const f of part.faces) for(const p of f.p){
      if(!part.incident.has(p)) part.incident.set(p,[]);
      part.incident.get(p).push(f);
    }
  }
  return part.incident.get(a).some(f=>f!==face && f.p.includes(b) &&
    f.p.some(p=>p!==a && p!==b && signed(p,plane)*dist[off]<0));
}

// Project the triangle's plane cut onto the common intersection line.
function interval(face,d,axis,origin) {
  const t=face.p.map(p=>dot(axis,sub(p,origin)));
  const cut=[];
  for(let i=0;i<3;i++){
    const j=(i+1)%3;
    if(d[i]===0) cut.push(t[i]);
    else if(d[i]*d[j]<0) cut.push(t[i]+(t[j]-t[i])*d[i]/(d[i]-d[j]));
  }
  return [Math.min(...cut),Math.max(...cut)];
}

function intersects(a,b,part,target) {
  const da=a.p.map(p=>signed(p,b));
  if(Math.min(...da)>0 || Math.max(...da)<0) return false;
  const db=b.p.map(p=>signed(p,a));
  if(!da.some(Boolean) && !db.some(Boolean)) return entersEdges(a,b) && entersEdges(b,a);
  if(!spans(part,a,da,b) || !spans(target,b,db,a)) return false;
  const line=cross(a.normal,b.normal), length=norm(line);
  if(!length) return false;
  const axis=unit(line,length);
  const [l1,h1]=interval(a,da,axis,a.p[0]), [l2,h2]=interval(b,db,axis,a.p[0]);
  return Math.min(h1,h2)-Math.max(l1,l2)>EPS;
}

function visit(face,node,part,target) {
  if(!overlap(face,node)) return false;
  if(!node.faces) return visit(face,node.left,part,target) || visit(face,node.right,part,target);
  for(const other of node.faces){
    if(!overlap(face,other)) continue;
    if(part===target){
      if(face.id>=other.id) continue;
      let shared=0;
      for(const p of face.p) if(other.p.includes(p)) shared++;
      if(shared>=2) continue; // Exclude edge neighbours in the same surface.
    }
    if(intersects(face,other,part,target)) return true;
  }
  return false;
}

function crosses(part,target) {
  if(!overlap(part,target)) return false;
  target.tree ??= tree(target.faces.slice());
  return part.faces.some(face=>visit(face,target.tree,part,target));
}

function audit(panels,body) {
  const parts=panels.map(mesh), surfaces=body.map(mesh);
  const other=new Set();
  for(let i=0;i<parts.length;i++) for(let j=i+1;j<parts.length;j++){
    if(crosses(parts[i],parts[j])){ other.add(parts[i]); other.add(parts[j]); }
  }
  const names=list=>[...new Set(list.map(p=>p.name))];
  return {
    body:names(parts.filter(p=>surfaces.some(b=>crosses(p,b)))),
    self:names(parts.filter(p=>crosses(p,p))),
    other:names(parts.filter(p=>other.has(p))),
    degenerate:names([...parts,...surfaces].filter(p=>p.degenerate))
  };
}

// Keep the full connectivity when locating a crossing on a mesh.
function crossingFaces(surface,targets){
  const part=mesh(surface),others=targets.map(mesh).filter(t=>overlap(part,t));
  if(part.degenerate||others.some(t=>t.degenerate))throw Error('Degenerate surface');
  for(const t of others)t.tree=tree(t.faces.slice());
  return part.faces.filter(f=>others.some(t=>visit(f,t.tree,part,t))).map(f=>f.id);
}
return {audit,crossingFaces};
})();
if(typeof module!=='undefined')module.exports=rigAudit;
