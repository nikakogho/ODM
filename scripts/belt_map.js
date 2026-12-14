'use strict';
const m=require('../desk/rig-model'),rims=require('../desk/waist-rims'),shape=require('../desk/shoulder-shape');
const source=require('./shoulder_map'),motion=require('./panel_motion'),{crossingFaces}=require('./rig_audit');
const prior=require('../project/shoulder-joint'),control=require('../project/rim-grid');
const resolutions=[28,56];
function make(p,q,n){
  const {scene,g}=source.make(p,q,n);
  return {g,scene:shape.apply(scene,g,'medium')};
}
function angles(scene,g){
  const belt=rims.waist(scene),n=belt.positions.length/12;
  const w=Math.max(g.W,g.P)+6.1,d=Math.max(g.D,g.Q)+5.1;
  return Array.from({length:n},(_,i)=>{
    const [x,y,z]=rims.vertex(belt,i);
    if(Math.abs(Math.hypot(x/w,z/d)-1)>1e-8||Math.abs(y-g.h+28)>1e-8)
      throw Error('Expected neutral lower rim');
    return Math.atan2(x/w,z/d);
  });
}
function trace(belt,targets){
  const bounds=source.bounds(belt),out={};
  for(const obj of targets){
    if(bounds.hi.some((x,i)=>x<obj.lo[i]-1e-7||bounds.lo[i]>obj.hi[i]+1e-7))continue;
    const faces=crossingFaces(belt,[obj.mesh]);
    if(faces.length)out[obj.mesh.name]=faces;
  }
  return out;
}
function locate(scene,hits){
  const belt=rims.waist(scene),n=belt.positions.length/12;
  const pinned=new Set(scene.matches.flat().filter(i=>i<n)),sections={};
  for(const [name,faces] of Object.entries(hits)){
    const rows=new Set(),columns=new Set(),fixed=new Set();
    for(const id of faces){
      rows.add(Math.floor(id/(2*n)));
      for(const i of belt.indices.slice(3*id,3*id+3)){
        columns.add(i%n);
        if(pinned.has(i))fixed.add(i);
      }
    }
    sections[name]={rows:[...rows],columns:[...columns],fixed:[...fixed]};
  }
  return sections;
}
function replay(p,frames){
  return frames.map(([clip,group,q])=>{
    const row={profile:p.id,clip,group};
    for(const n of resolutions){
      const {scene}=make(p,q,n);
      row[n]=locate(scene,trace(rims.waist(scene),source.targets(scene.body)));
    }
    return row;
  });
}
function summary(rows){
  const out={n:rows.length};
  for(const n of resolutions){
    const names=source.count(rows.map(r=>Object.keys(r[n])));
    const stats=out[n]={total:rows.filter(r=>Object.keys(r[n]).length).length,parts:{}};
    for(const [name,count] of Object.entries(names)){
      const subset=rows.filter(r=>r[n][name]);
      const values=key=>source.count(subset.map(r=>r[n][name][key]));
      stats.parts[name]={count,rows:values('rows'),columns:values('columns'),
        atHip:subset.filter(r=>r[n][name].fixed.length).length,
        groups:source.count(subset.map(r=>[r.group]))};
    }
  }
  return out;
}
function verify(row,expected){
  if(row.n!==expected.n)throw Error('Wrong sample size');
  for(const n of resolutions)if(row[n].total!==(expected[n].remaining.Waist||0))throw Error('Control mismatch');
}
function viewer(){
  const rows=source.profiles.flatMap(p=>replay(p,[m.standing(),...source.poses].map(q=>['viewer',q.id,q])));
  const standing=summary(rows.filter(r=>r.group==='stand')),moving=summary(rows.filter(r=>r.group!=='stand'));
  verify(standing,prior.viewer.standing);verify(moving,prior.viewer.moving);
  const columns={};
  for(const n of resolutions){
    for(const p of source.profiles){
      const {scene,g}=make(p,m.standing(),n),a=angles(scene,g);
      if(columns[n]&&a.some((x,i)=>Math.abs(x-columns[n][i])>1e-8))throw Error('Moving angular grid');
      columns[n]=a;
    }
  }
  return {standing,moving,columns};
}
function combine(parts){
  const out=motion.combine(parts,summary,verify,prior);
  for(const n of resolutions){
    const expected=control.sampled.comparison[n].nextHits;
    for(const [name,total] of Object.entries(expected))
      if(out.sampled[n].parts[name]?.count!==total)throw Error('Changed crossing pair');
  }
  return out;
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={make,angles,trace,locate,replay,summary,verify,viewer,combine,resolutions};
