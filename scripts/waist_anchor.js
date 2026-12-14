'use strict';
const m=require('../desk/rig-model'),panels=require('../desk/rig-panels'),bands=require('../desk/rig-bands');
const width=require('../desk/waist-width'),anchor=require('../desk/waist-anchor');
const rim=require('./waist_rims'),motion=require('./panel_motion'),check=require('./width_check');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const archive=require('../project/waist-rims'),{widths}=width;
function scenes(p,q,resolution){
  const g=m.shape(p,q);
  const raw=panels.simulate(p,q,'wrap',{iterations:12,resolution,...bands.combined});
  const out={g};
  for(const w of widths){
    out[w]=anchor.build(raw,g,w);
    for(const [i,panel] of out[w].panels.entries()){
      if(panel.family==='lower'&&panel.positions.some((x,j)=>x!==out[36].panels[i].positions[j]))
        throw Error('Changed hip panel');
    }
  }
  return out;
}
function replay(p,frames,resolution=28){
  const neutral=scenes(p,m.standing(),resolution);
  const refs=Object.fromEntries(widths.map(w=>[w,{...rim.reference(p,neutral[w]),columns:width.columns(neutral[w])}]));
  return frames.map(([clip,group,q])=>{
    const models=scenes(p,q,resolution),row={profile:p.id,clip,group};
    for(const w of widths){
      const scene=models[w],stats=rim.inspect(p,models.g,scene,refs[w]);
      const bound=width.bound(refs[w].columns,width.columns(scene));
      if(!(bound.floor<=stats.growth+1e-7))throw Error('Invalid extension bound');
      row[w]={...stats,bound,floor:bound.floor,abs:check.absolute(scene,refs[w].ref),pairs:check.bodyPairs(scene,stats)};
    }
    return row;
  });
}
function viewer(resolution=28){
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q]),resolution));
  const result={standing:check.summarize(rows.filter(r=>r.group==='stand')),
    moving:check.summarize(rows.filter(r=>r.group!=='stand'))};
  if(resolution===28)for(const key of ['standing','moving'])
    require('./waist_width').verify(result[key],archive.viewer[key]);
  return result;
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,parts=>motion.combine(parts,check.summarize,require('./waist_width').verify,archive));
}
module.exports={scenes,replay,viewer};
