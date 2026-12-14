'use strict';
const motion=require('./panel_motion'),spacing=require('../desk/panel-spacing');
const model=require('../desk/rig-model'),panels=require('../desk/rig-panels');
const {observe}=require('./panel_spacing'),prior=require('../project/panel-spacing');
const {distribution}=require('./rig_adjust');
const methods=['shoulders','chest','adjusted'],faces=['front','back'];
function replay(p,frames){
  const {ref,boxes,final:neutral}=motion.controls(p);
  const rest=spacing.reference(motion.stages(p,model.standing()).final);
  return frames.map(([clip,group,methodsByPose])=>{
    const row={clip,group,profile:p.id};
    for(const method of methods){
      const q=methodsByPose[method];
      const {g,final}=motion.stages(p,q);
      const result=row[method]=observe(final,g,p,ref,boxes);
      const moved=spacing.shift(final,rest,1);
      result.respaced=Math.max(...moved.panels.flatMap((part,i)=>
        Object.values(panels.stats(part.positions,ref[i]))));
      const lengths=motion.columns(final);
      for(const face of faces){
        const ratios=lengths.flatMap((c,i)=>c.panel.endsWith(face)?[c.chord/neutral[i].chord]:[]);
        if(ratios.length!==10||ratios.some(x=>!(x>0&&Number.isFinite(x))))throw Error('Invalid endpoints');
        result[face]=ratios;
      }
    }
    return row;
  });
}
function endpoints(group,face){
  const limits=Array.from({length:10},(_,i)=>{
    const ratios=group.map(r=>r[face][i]);
    const low=Math.min(...ratios),high=Math.max(...ratios);
    return {side:i<5?'L':'R',column:i%5,low,high,ratio:high/low};
  });
  return {min:Math.min(...limits.map(r=>r.low)),max:Math.max(...limits.map(r=>r.high)),
    widest:limits.reduce((a,b)=>a.ratio>b.ratio?a:b)};
}
function compare(rows,method,flag){
  const result={total:0,added:0,cleared:0};
  for(const row of rows){
    const a=row.shoulders[flag],b=row[method][flag];
    result.total+=Number(b);
    result.added+=Number(!a&&b);
    result.cleared+=Number(a&&!b);
  }
  return result;
}
function summary(rows){
  const out={n:rows.length};
  const builds=new Set(rows.map(r=>r.profile));
  for(const method of methods){
    const values=rows.map(row=>row[method]);
    const current=out[method]={peak:distribution(values.map(r=>r.peak)),
      respaced:distribution(values.map(r=>r.respaced)),
      harness:compare(rows,method,'harness'),gear:compare(rows,method,'gear')};
    const added=rows.filter(r=>r[method].harness&&!r.shoulders.harness);
    current.newParts={};
    for(const row of added)for(const part of row[method].issues){
      const counter=current.newParts;
      counter[part]=(counter[part]||0)+1;
    }
    for(const face of faces){
      // Find each range within a single build and column before comparing across builds.
      const groups=[...builds].map(profile=>({profile,
        ...endpoints(rows.filter(r=>r.profile===profile).map(r=>r[method]),face)}));
      current[face]=groups.reduce((a,b)=>a.widest.ratio>b.widest.ratio?a:b);
    }
  }
  return out;
}
function verify(group,archive){
  if(group.n!==archive.n)throw Error('Sample count changed');
  for(const metric of ['median','p95','worst']){
    for(const [key,name] of [['base','peak'],['full','respaced']])
      if(!(Math.abs(archive[key].peak[metric]-group.shoulders[name][metric])<1e-7))
        throw Error('Panel peak changed');
  }
  for(const k of ['harness','gear'])if(group.shoulders[k].total!==archive.base[k].total)
    throw Error('Overlap controls changed');
}
function combine(parts){
  const out=motion.combine(parts,summary,verify,prior);
  const rows=parts.flat();
  out.byPose=Object.fromEntries([...new Set(rows.map(r=>r.group))].map(group=>
    [group,summary(rows.filter(r=>r.group===group))]));
  return out;
}
if(require.main===module)motion.main(replay,combine);
module.exports={methods,replay,endpoints,compare,summary,verify,combine};
