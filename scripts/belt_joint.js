'use strict';
// Paired full-body replay with identical arms, equipment and hip endpoints.
const source=require('./shoulder_map'),map=require('./belt_map'),motion=require('./panel_motion');
const m=require('../desk/rig-model'),rim=require('./waist_rims'),curve=require('../desk/belt-curve');
const prior=require('../project/shoulder-joint'),screen=require('../project/belt-curve');
const height=4.5;
function replay(p,frames){
  const refs={};
  for(const n of map.resolutions){
    const neutral=map.make(p,m.standing(),n).scene,weights=curve.reference(p,n);
    refs[n]={weights,base:rim.reference(p,neutral),changed:rim.reference(p,curve.change(neutral,weights,height))};
  }
  return frames.map(([clip,group,q])=>{
    const row={profile:p.id,clip,group};
    for(const n of map.resolutions){
      const {scene,g}=map.make(p,q,n);
      row[n]={};
      for(const k of ['base','changed']){
        const next=k==='base'?scene:curve.change(scene,refs[n].weights,height);
        const r=rim.inspect(p,g,next,refs[n][k]);
        row[n][k]={flag:r.harness,gear:r.gear,waist:!!(r.upper.length||r.hip.length),issues:r.issues,peak:r.peak};
      }
      if(row[n].base.peak!==row[n].changed.peak)throw Error('Panel lengths changed');
    }
    return row;
  });
}
function summary(rows){
  const out={n:rows.length};
  for(const n of map.resolutions){
    const e=out[n]={};
    for(const flag of ['flag','gear','waist']){
      const count=f=>rows.filter(row=>f(row[n].base[flag],row[n].changed[flag])).length;
      e[flag]={base:count(x=>x),changed:count((x,y)=>y),added:count((x,y)=>!x&&y),cleared:count((x,y)=>x&&!y)};
    }
    e.remaining=source.count(rows.map(r=>r[n].changed.issues));
    e.newIssues=rows.filter(r=>r[n].changed.issues.some(v=>!r[n].base.issues.includes(v))).length;
    e.groups=source.count(rows.filter(r=>r[n].changed.flag).map(r=>[r.group]));
  }
  return out;
}
function verify(row,previous){
  if(row.n!==previous.n)throw Error('Schedule changed');
  for(const n of map.resolutions)for(const key of ['flag','gear','waist'])
    if(row[n][key].base!==previous[n][key].medium)throw Error('Control changed '+key);
}
function beltCheck(row,expected){
  for(const n of map.resolutions)if((row[n].remaining.Waist||0)!==expected[n][height].body.total)
    throw Error('Belt comparison changed');
}
function combine(parts){
  const out=motion.combine(parts,summary,verify,prior);
  beltCheck(out.sampled,screen.sampled);
  for(const k of ['byClip','byBuild'])for(const [id,row] of Object.entries(out[k]))beltCheck(row,screen[k][id]);
  return {height,...out};
}
function viewer(){
  const rows=source.profiles.flatMap(p=>replay(p,[m.standing(),...source.poses].map(q=>['viewer',q.id,q])));
  const standing=summary(rows.filter(r=>r.group==='stand')),moving=summary(rows.filter(r=>r.group!=='stand'));
  for(const [id,row] of Object.entries({standing,moving})){
    verify(row,prior.viewer[id]);beltCheck(row,screen.viewer[id]);
  }
  return {standing,moving};
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={height,replay,summary,verify,viewer,combine};
