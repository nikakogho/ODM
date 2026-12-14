'use strict';
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),r=require('../desk/rig-panels');
const j=require('../desk/rig-joins'),ring=require('../desk/waist-ring'),{crossingFaces}=require('./rig_audit');
const motion=require('./panel_motion'),spacing=require('./panel_spacing'),{distribution}=require('./rig_adjust');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const saved=require('../project/band-joins'),keys=['base','middle','shared'];
function stages(p,q){
  const g=m.shape(p,q),raw=r.simulate(p,q,'wrap',{iterations:12,...b.combined});
  const finish=scene=>b.shoulders(b.deform(scene,g,b.combined.taper),g,-1);
  return {raw,base:finish(raw),middle:finish(ring.insert(raw,false)),shared:finish(ring.insert(raw,true)),g};
}
const waist=s=>s.zones.find(p=>p.name==='Waist');
function distance(scene,links){
  const band=waist(scene),faces=j.triangles(band);
  let drift=0,gap=0,midpoint=0;
  for(const l of links){
    const panel=scene.panels.find(p=>p.name===l.name),p=j.vertex(panel,l.index);
    drift=Math.max(drift,m.len(m.sub(m.sub(p,j.target(band,l)),l.offset)));
    gap=Math.max(gap,j.nearest(p,faces).distance);
    if(l.index%5!==4){
      const q=m.mix(p,j.vertex(panel,l.index+1),.5);
      midpoint=Math.max(midpoint,j.nearest(q,faces).distance);
    }
  }
  if(!Number.isFinite(drift+gap+midpoint))throw Error('Invalid distance');
  return {drift,gap,midpoint};
}
function replay(p,frames){
  const {ref,boxes}=motion.controls(p),rest=stages(p,m.standing()),links={};
  for(const key of ['raw',...keys]){
    links[key]=j.match(rest[key],rest.g).links.filter(l=>l.group==='upperWaist');
    if(links[key].length!==20)throw Error('Missing points');
  }
  return frames.map(([clip,group,q])=>{
    const scenes=stages(p,q),row={clip,group,profile:p.id,raw:distance(scenes.raw,links.raw)};
    for(const key of keys){
      const scene=scenes[key];
      const upper=[],hip=[],beyond=[];
      for(const part of scene.panels){
        const faces=crossingFaces(part,[waist(scene)]),top=part.family==='upper';
        if(faces.length)(top?upper:hip).push(part.name);
        // Eight triangles per strip. Upper panels start at the waist and hip panels end there.
        if(faces.some(i=>top?i>=8:i<56))beyond.push(part.name);
      }
      const scores=spacing.observe(scene,scenes.g,p,ref,boxes);
      row[key]={...scores,...distance(scene,links[key]),upper,hip,beyond};
      if(row[key].peak!==row.base.peak)throw Error('Panel lengths changed');
    }
    if(row.raw.drift>1e-7||Math.max(row.shared.drift,row.shared.gap,row.shared.midpoint)>1e-7)
      throw Error('Mismatched boundary');
    return row;
  });
}
function summary(rows){
  const out={n:rows.length};
  for(const key of ['raw',...keys]){
    const entry=out[key]={};
    for(const name of ['drift','gap','midpoint']){
      const values=rows.map(r=>r[key][name]);
      entry[name]={...distribution(values),nonzero:values.filter(v=>v>1e-7).length};
    }
    if(key==='raw')continue;
    entry.peak=distribution(rows.map(r=>r[key].peak));
    for(const name of ['gear','harness','upper','hip','beyond','issues']){
      const flags=(r,k)=>Array.isArray(r[k][name])?r[k][name]:r[k][name]?[name]:[];
      const count=(a,b)=>rows.filter(r=>flags(r,a).some(z=>!flags(r,b).includes(z))).length;
      entry[name]={total:rows.filter(r=>flags(r,key).length).length,
        added:count(key,'base'),cleared:count('base',key)};
    }
  }
  return out;
}
function verify(curr,expected){
  const base=curr.base,prior=expected[28].upperWaist;
  if(curr.n!==expected.n||base.gear.total!==expected.gear||base.harness.total!==expected.harness||
    base.drift.nonzero!==prior.drift.changed)throw Error('Control count mismatch');
  for(const k of ['median','p95','worst']){
    for(const [actual,want] of [[base.peak,expected.peak],[base.drift,prior.drift],[base.gap,prior.closest]])
      if(!(Math.abs(actual[k]-want[k])<1e-7))throw Error('Control score mismatch');
  }
}
function viewer(){
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q])));
  const standing=summary(rows.filter(r=>r.group==='stand')),moving=summary(rows.filter(r=>r.group!=='stand'));
  verify(standing,saved.viewer.standing);verify(moving,saved.viewer.moving);
  return {standing,moving};
}
function combine(parts){return motion.combine(parts,summary,verify,saved)}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={stages,replay,summary,verify,viewer,combine};
