'use strict';
const m=require('../desk/rig-model'),panels=require('../desk/rig-panels'),bands=require('../desk/rig-bands');
const width=require('../desk/waist-width'),rim=require('./waist_rims'),motion=require('./panel_motion');
const {distribution}=require('./rig_adjust'),{profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {widths}=width,archive=require('../project/waist-rims'),eps=1e-7;
function scenes(p,q,resolution){
  const g=m.shape(p,q);
  const raw=panels.simulate(p,q,'wrap',{iterations:12,resolution,...bands.combined});
  return {g,...Object.fromEntries(widths.map(w=>[w,width.build(raw,g,w)]))};
}
function replay(p,frames,resolution=28){
  const neutral=scenes(p,m.standing(),resolution);
  const refs=Object.fromEntries(widths.map(w=>[w,{
    ...rim.reference(p,neutral[w]),columns:width.columns(neutral[w])}]));
  return frames.map(([clip,group,q])=>{
    const models=scenes(p,q,resolution),row={profile:p.id,clip,group};
    for(const w of widths){
      const scene=models[w],stats=rim.inspect(p,models.g,scene,refs[w]);
      const bound=width.bound(refs[w].columns,width.columns(scene));
      if(!(bound.floor<=stats.growth+eps))throw Error('Invalid extension bound');
      row[w]={...stats,bound,floor:bound.floor};
    }
    return row;
  });
}
function summarize(rows){
  const out={n:rows.length};
  for(const w of widths){
    const item=out[w]={};
    for(const name of ['floor','peak','growth','shortening']){
      const values=rows.map(r=>r[w][name]);
      const change=rows.map(r=>r[w][name]-r[36][name]);
      const lower=change.filter(v=>v< -eps).length,higher=change.filter(v=>v>eps).length;
      item[name]={...distribution(values),lower,higher,same:rows.length-lower-higher};
      if(name==='floor'||name==='peak'){
        const row=rows[values.indexOf(item[name].worst)];
        const {profile,clip,group}=row;
        item[name].example={profile,clip,group,bound:row[w].bound,peak:row[w].peak};
      }
    }
    for(const flag of [...rim.flags,'detail']){
      const names={},addedNames={};
      const hits=(row,k)=>Array.isArray(row[k][flag])?row[k][flag]:row[k][flag]?[flag]:[];
      const count=(a,b)=>rows.filter(row=>hits(row,a).some(name=>!hits(row,b).includes(name))).length;
      for(const row of rows)for(const name of hits(row,w)){
        names[name]=(names[name]||0)+1;
        if(!hits(row,36).includes(name))addedNames[name]=(addedNames[name]||0)+1;
      }
      item[flag]={total:rows.filter(row=>hits(row,w).length).length,added:count(w,36),
        cleared:count(36,w),names,addedNames};
    }
  }
  return out;
}
function verify(current,expected){
  if(current.n!==expected.n)throw Error('Incorrect sample count');
  const c=current[36],prior=expected.direct;
  for(const k of [...rim.flags,'detail']){
    if(c[k].total!==prior[k].total||JSON.stringify(c[k].names)!==JSON.stringify(prior[k].names))
      throw Error('Control changed '+k);
  }
  for(const k of ['peak','growth','shortening'])for(const f of ['median','p95','worst'])
    if(!(Math.abs(c[k][f]-prior[k][f])<eps))throw Error('Control changed '+k+' '+f);
}
function viewer(resolution=28){
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q]),resolution));
  const standing=summarize(rows.filter(r=>r.group==='stand')),moving=summarize(rows.filter(r=>r.group!=='stand'));
  if(resolution===28){
    verify(standing,archive.viewer.standing);verify(moving,archive.viewer.moving);
  }
  return {standing,moving};
}
function combine(parts){return motion.combine(parts,summarize,verify,archive)}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={scenes,replay,summarize,verify,viewer,combine};
