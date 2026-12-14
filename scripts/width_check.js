'use strict';
// Higher-resolution drawing and a comparison that does not divide by rest lengths.
const m=require('../desk/rig-model'),rims=require('../desk/waist-rims'),width=require('../desk/waist-width');
const study=require('./waist_width'),rim=require('./waist_rims'),motion=require('./panel_motion');
const {distribution}=require('./rig_adjust'),{crossingFaces}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const grid=require('../project/rim-grid'),levels=[36,27,18];
function absolute(scene,ref){
  let winner;
  for(const [k,part] of scene.panels.entries()){
    const v=part.positions;
    for(const {i,j,distance} of ref[k]){
      const length=Math.hypot(v[i]-v[j],v[i+1]-v[j+1],v[i+2]-v[j+2]);
      const diff=Math.abs(length-distance);
      if(!Number.isFinite(diff))throw Error('Invalid length');
      if(!winner||diff>winner.diff)winner={panel:part.name,i:i/3,j:j/3,diff,length,distance};
    }
  }
  return winner;
}
function bodyPairs(scene,scores){
  const pairs=[];
  for(const part of [...scene.panels,rims.waist(scene)]){
    if(!scores.issues.includes(part.name))continue;
    for(const target of scene.body)if(crossingFaces(part,[target]).length)
      pairs.push(part.name+' / '+target.name);
  }
  return pairs;
}
function replay(p,frames){
  const neutral=study.scenes(p,m.standing(),56);
  const ref=Object.fromEntries(levels.map(w=>[w,{...rim.reference(p,neutral[w]),columns:width.columns(neutral[w])}]));
  return frames.map(([clip,group,q])=>{
    const fine=study.scenes(p,q,56),base=study.scenes(p,q,28),row={profile:p.id,group,clip};
    for(const w of levels){
      const scene=fine[w],stats=rim.inspect(p,fine.g,scene,ref[w]);
      for(const [k,panel] of scene.panels.entries()){
        const other=base[w].panels[k];
        if(panel.name!==other.name||panel.positions.some((x,i)=>!(Math.abs(x-other.positions[i])<1e-8)))
          throw Error('Resolution moved panel');
      }
      const bound=width.bound(ref[w].columns,width.columns(scene));
      row[w]={...stats,bound,floor:bound.floor,abs:absolute(scene,ref[w].ref),pairs:bodyPairs(scene,stats)};
    }
    return row;
  });
}
function summarize(rows){
  const result=study.summarize(rows);
  for(const w of levels){
    const values=rows.map(r=>r[w].abs.diff),deltas=rows.map(r=>r[w].abs.diff-r[36].abs.diff);
    const lower=deltas.filter(v=>v< -1e-7).length,higher=deltas.filter(v=>v>1e-7).length;
    const worst=rows[values.indexOf(Math.max(...values))];
    const {profile,clip,group}=worst;
    result[w].absolute={...distribution(values),lower,higher,same:rows.length-lower-higher,
      worstEdge:{profile,clip,group,...worst[w].abs}};
    const pairs={};
    let added=0,cleared=0;
    for(const row of rows){
      const a=row[36].pairs,b=row[w].pairs;
      if(b.some(name=>!a.includes(name)))added++;
      if(a.some(name=>!b.includes(name)))cleared++;
      for(const name of new Set([...a,...b])){
        const hit=pairs[name]??={total:0,added:0,cleared:0};
        hit.total+=Number(b.includes(name));
        hit.added+=Number(!a.includes(name)&&b.includes(name));
        hit.cleared+=Number(a.includes(name)&&!b.includes(name));
      }
    }
    result[w].contacts={added,cleared,pairs};
  }
  return result;
}
function verify(result,original,previous){
  if(result.n!==original.n)throw Error('Mismatched cases');
  for(const w of levels)for(const score of ['peak','floor','growth','shortening'])
    for(const key of ['median','p95','worst'])
      if(!(Math.abs(result[w][score][key]-original[w][score][key])<1e-7))throw Error('Changed panel metrics');
  if(!previous)return;
  const saved=previous.comparison[56];
  if((result[36].issues.names.Waist||0)!==saved.next)throw Error('Waist mismatch');
  const hits=result[36].contacts.pairs;
  for(const [name,count] of Object.entries(saved.nextHits))
    if(hits['Waist / '+name]?.total!==count)throw Error('Waist pair mismatch');
}
function combine(parts){
  const original=require('../project/waist-width');
  const out=motion.combine(parts,summarize,()=>{},original);
  verify(out.sampled,original.sampled,grid.sampled);
  for(const category of ['byClip','byBuild'])for(const [id,row] of Object.entries(out[category]))
    verify(row,original[category][id],grid[category][id]);
  return out;
}
function viewer(){
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q])));
  const out={standing:summarize(rows.filter(r=>r.group==='stand')),moving:summarize(rows.filter(r=>r.group!=='stand'))};
  const original=require('../project/waist-width').viewer;
  for(const key of ['standing','moving'])verify(out[key],original[key]);
  return out;
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={absolute,bodyPairs,replay,summarize,verify,combine,viewer};
