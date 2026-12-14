'use strict';
const source=require('./shoulder_map'),shape=require('../desk/shoulder-shape'),motion=require('./panel_motion');
const m=require('../desk/rig-model'),{audit,crossingFaces}=require('./rig_audit'),carried=require('../desk/carried');
const {profiles,poses,fixed}=source,keys=Object.keys(shape.levels);
const archive=require('../project/shoulder-map');
const names=Object.keys(archive.sampled).filter(k=>k!=='n');
function evaluate(scene,g,boxes,models,key){
  const strips=source.yokes(scene).map(z=>shape.move(z,g,key));
  const check=audit(strips,[]),result={};
  if(check.degenerate.length)throw Error('Collapsed strip');
  const chest=scene.zones.find(z=>z.name==='Chest');
  result.fixed=[];
  if(check.self.length)result.fixed.push('fold');
  if(check.other.length)result.fixed.push('other strip');
  for(const strip of strips){
    if(boxes.some(box=>carried.crosses(box,strip)))result.fixed.push(strip.name+' / gear');
    if(crossingFaces(strip,[chest]).length)result.fixed.push(strip.name+' / Chest');
  }
  const caches=strips.map(()=>new Map());
  for(const [id,parts] of Object.entries(models)){
    result[id]=strips.flatMap((z,k)=>Object.keys(source.trace(z,parts,caches[k])).map(name=>z.name+' / '+name));
  }
  return result;
}
function replay(p,frames,resolution=28){
  const ref=fixed.reference(p,source.make(p,m.standing(),resolution).scene);
  return frames.map(([clip,group,q,arms])=>{
    const {scene,g}=source.make(p,q,resolution);
    const boxes=fixed.follow(ref,fixed.sample(scene),fixed.scale(p),true);
    const models={},cache=new Map();
    for(const [id,body] of Object.entries(source.models(scene,g,p,q,arms,resolution)))
      models[id]=source.targets(body,cache);
    const row={profile:p.id,clip,group};
    for(const key of keys)row[key]=evaluate(scene,g,boxes,models,key);
    return row;
  });
}
function compare(rows,key,id){
  const old=rows.map(row=>row.base[id]),next=rows.map(row=>row[key][id]);
  const more=next.map((list,i)=>list.filter(v=>!old[i].includes(v)));
  const less=old.map((list,i)=>list.filter(v=>!next[i].includes(v)));
  const count=lists=>lists.filter(r=>r.length).length;
  return {total:count(next),added:next.filter((a,i)=>a.length&&!old[i].length).length,
    cleared:old.filter((a,i)=>a.length&&!next[i].length).length,
    addedPair:count(more),clearedPair:count(less),pairs:source.count(next),addedNames:source.count(more)};
}
function summary(rows){
  const out={n:rows.length};
  for(const key of keys){
    out[key]={};
    for(const id of Object.keys(rows[0].base))out[key][id]=compare(rows,key,id);
  }
  return out;
}
function verify(check,prior){
  if(check.n!==prior.n)throw Error('Wrong sample size');
  for(const [id,row] of Object.entries(check.base)){
    if(id==='fixed')continue;
    if(row.total!==prior[id].any)throw Error('Wrong control '+id);
    const pairs={};
    for(const side of source.sides)for(const [name,total] of Object.entries(prior[id][side].targets))
      pairs[side+' yoke / '+name]=total;
    const all=new Set([...Object.keys(pairs),...Object.keys(row.pairs)]);
    for(const pair of all)if(pairs[pair]!==row.pairs[pair])throw Error('Changed contact '+pair);
  }
}
function viewer(resolution=28){
  const arms=require('../project/wrist-replay').arms;
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q,arms[q.id]]),resolution));
  const standing=summary(rows.filter(r=>r.group==='stand')),moving=summary(rows.filter(r=>r.group!=='stand'));
  if(resolution===28){verify(standing,archive.viewer.standing);verify(moving,archive.viewer.moving)}
  return {standing,moving};
}
function combine(parts){return motion.combine(parts,summary,verify,archive)}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={keys,names,evaluate,replay,compare,summary,verify,viewer,combine};
