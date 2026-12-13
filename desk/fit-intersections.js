'use strict';

// Surface audit of the default fit drawings in mm. No rendering or packages.
// Counts are triangle pairs, not distinct collision sites or penetration depths.
// Includes shared edges, point touches and coplanar overlap. A fully enclosed
// mesh can miss every surface. This does not test solid containment, self-contact,
// part-to-part interference, motion, the exported file or physical clearance.
function assert(ok,message){ if(!ok) throw Error(message); }
const EPS = 1e-7; // tolerance per normalized projection axis, in model mm
const axes = [0, 1, 2];
const dot = (a,b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const sub = (a,b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];

function triangle(points, index) {
  assert(points.length === 3 && points.every(p => p.length === 3 && p.every(Number.isFinite)),
    'Expected three finite 3D vertices');
  const edges = points.map((p,i) => sub(points[(i+1)%3], p));
  const normal = cross(edges[0],edges[1]);
  const longest = Math.max(...edges.map(e => Math.hypot(...e)));
  assert(Math.hypot(...normal) > EPS*longest, 'Degenerate or unresolved triangle '+index);
  const lo = axes.map(k => Math.min(points[0][k],points[1][k],points[2][k]));
  const hi = axes.map(k => Math.max(points[0][k],points[1][k],points[2][k]));
  return {points, index, edges, normal, lo, hi};
}

function triangles(part) {
  const {positions,indices} = part;
  assert(part.name && part.group && positions.length && indices.length &&
    positions.length%3 === 0 && indices.length%3 === 0 && positions.every(Number.isFinite),
    'Expected named indexed triangles');
  const vertices = [];
  for (let i=0; i<positions.length; i+=3) vertices.push(positions.slice(i,i+3));
  const faces = [];
  for (let i=0; i<indices.length; i+=3) {
    const points = axes.map(k => {
      const id = indices[i+k];
      assert(Number.isInteger(id) && id >= 0 && id < vertices.length, 'Bad mesh index');
      return vertices[id];
    });
    faces.push(triangle(points, i/3));
  }
  return faces;
}

function boxesOverlap(a,b) {
  for (let k=0; k<3; ++k) {
    if (a.hi[k]+EPS < b.lo[k] || b.hi[k]+EPS < a.lo[k]) return false;
  }
  return true;
}

// Separating-axis test for two closed convex triangles. A negative result
// below -EPS means a separating gap. Zero-length cross products add no axis.
function margin(a,b,axis) {
  const norm = Math.hypot(...axis);
  if (!norm) return Infinity;
  const a0=dot(a.points[0],axis), a1=dot(a.points[1],axis), a2=dot(a.points[2],axis);
  const b0=dot(b.points[0],axis), b1=dot(b.points[1],axis), b2=dot(b.points[2],axis);
  return Math.min(Math.max(a0,a1,a2)-Math.min(b0,b1,b2),
                  Math.max(b0,b1,b2)-Math.min(a0,a1,a2))/norm;
}

function inPlane(a,b) {
  const limit = EPS*Math.hypot(...a.normal);
  return b.points.every(p => Math.abs(dot(a.normal,sub(p,a.points[0]))) <= limit);
}

function contact(a,b) {
  if (!boxesOverlap(a,b)) return null;
  let bound = Math.min(margin(a,b,a.normal),margin(a,b,b.normal));
  if (bound < -EPS) return null;
  for (const u of a.edges) {
    for (const v of b.edges) {
      bound = Math.min(bound,margin(a,b,cross(u,v)));
      if (bound < -EPS) return null;
    }
  }
  // For coplanar triangles the axes above are all normal to the common
  // plane. Include both sets of in-plane edge normals, also near parallelism.
  for (const tri of [a,b]) {
    for (const edge of tri.edges) {
      bound = Math.min(bound,margin(a,b,cross(tri.normal,edge)));
      if (bound < -EPS) return null;
    }
  }
  if (inPlane(a,b) && inPlane(b,a)) return 'coplanar';
  return bound <= EPS ? 'touching' : 'crossing';
}

function triangleContact(a,b) {
  return contact(triangle(a,0),triangle(b,0));
}

// Median split along the longest box dimension. Leaves partition the original
// triangles, so each candidate is tested at most once per opposing triangle.
function tree(faces) {
  const lo = axes.map(k => faces.reduce((n,f) => Math.min(n,f.lo[k]),Infinity));
  const hi = axes.map(k => faces.reduce((n,f) => Math.max(n,f.hi[k]),-Infinity));
  if (faces.length <= 8) return {lo,hi,faces};
  const extent = sub(hi,lo);
  const k = extent.indexOf(Math.max(...extent));
  faces.sort((a,b) => (a.lo[k]+a.hi[k])-(b.lo[k]+b.hi[k]) || a.index-b.index);
  const mid = Math.floor(faces.length/2);
  return {lo,hi,left:tree(faces.slice(0,mid)),right:tree(faces.slice(mid))};
}

function visit(face,node,tally) {
  if (!boxesOverlap(face,node)) return;
  if (!node.faces) {
    visit(face,node.left,tally);
    visit(face,node.right,tally);
    return;
  }
  for (const target of node.faces) {
    const kind = contact(face,target);
    if (!kind) continue;
    tally.count++;
    tally[kind]++;
    if (!tally.first[kind]) {
      tally.first[kind] = {partTriangle:face.index, torsoTriangle:target.index};
    }
  }
}

function audit(parts) {
  const torso = parts.filter(p => p.group === 'Torso');
  const other = parts.filter(p => p.group !== 'Torso');
  assert(torso.length && other.length, 'Expected both Torso and non-Torso groups');
  const targets = torso.map(part => ({name:part.name,index:tree(triangles(part))}));
  const contacts = [];
  let testedTriangles = 0;
  for (const part of other) {
    const faces = triangles(part);
    testedTriangles += faces.length;
    for (const target of targets) {
      const tally = {group:part.group,part:part.name,torso:target.name,count:0,
        crossing:0,touching:0,coplanar:0,first:{}};
      for (const face of faces) visit(face,target.index,tally);
      if (tally.count) contacts.push(tally);
    }
  }
  return {
    torsoParts:torso.map(p => p.name), testedParts:other.length, testedTriangles,
    contactPairs:contacts.reduce((n,c) => n+c.count,0), contacts
  };
}

if(typeof module!=='undefined')module.exports={triangleContact,audit,EPS};
else self.onmessage=({data})=>{
  const {id,meshes}=data;
  self.postMessage({id,contacts:audit(meshes).contacts});
};
