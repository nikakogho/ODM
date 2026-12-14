'use strict';
// Test whether remeshing hides a change in the identity of an intersecting surface.
const motion=require('./panel_motion'),spacing=require('../desk/panel-spacing'),model=require('../desk/rig-model');
const panels=require('../desk/rig-panels'),{audit,crossingFaces}=require('./rig_audit');
const {distribution}=require('./rig_adjust'),{variants}=require('./panel_spacing');
const archive=require('../project/panel-spacing');
function pairs(parts,body){
  const hits=audit(parts,body),result=hits.self.map(s=>'fold / '+s);
  if(hits.degenerate.length)throw Error('Invalid surface');
  for(const p of parts.filter(p=>hits.body.includes(p.name))){
    for(const other of body)if(crossingFaces(p,[other]).length)result.push(p.name+' / '+other.name);
  }
  const candidates=parts.filter(p=>hits.other.includes(p.name));
  for(const [i,p] of candidates.entries())for(const q of candidates.slice(i+1))
    if(crossingFaces(p,[q]).length)result.push(p.name+' / '+q.name);
  if(Boolean(result.length)!==!!(hits.self.length||hits.body.length||hits.other.length))
    throw Error('Pair identification failed');
  return result;
}
function replay(p,frames){
  const ref=motion.controls(p).ref,rest=spacing.reference(motion.stages(p,model.standing()).final);
  return frames.map(([clip,group,q])=>{
    const {g,final}=motion.stages(p,q),fine=model.figure(g,56,.25,true).body;
    const row={profile:p.id,clip,group};
    for(const [name,f] of Object.entries(variants)){
      const updated=spacing.shift(final,rest,f);
      row[name]={peak:Math.max(...updated.panels.flatMap((part,i)=>
        Object.values(panels.stats(part.positions,ref[i])))),
        original:pairs(updated.panels,final.body),fine:pairs(updated.panels,fine)};
    }
    return row;
  });
}
function summary(rows){
  const out={n:rows.length};
  for(const key of Object.keys(variants)){
    const differences=rows.map(row=>row[key].peak-row.base.peak);
    const stat=out[key]={peak:distribution(rows.map(row=>row[key].peak)),
      aboveOne:differences.filter(x=>x>1).length,belowMinusOne:differences.filter(x=>x< -1).length,
      maxIncrease:Math.max(...differences),maxDecrease:-Math.min(...differences)};
    for(const mode of ['original','fine']){
      const counts={any:0,added:0,cleared:0,changed:0,pairs:{}};
      for(const row of rows){
        const a=row.base[mode],b=row[key][mode];
        counts.any+=Number(b.length>0);
        counts.added+=Number(b.some(pair=>!a.includes(pair)));
        counts.cleared+=Number(a.some(pair=>!b.includes(pair)));
        counts.changed+=Number(b.some(pair=>!a.includes(pair))||a.some(pair=>!b.includes(pair)));
        for(const pair of new Set([...a,...b])){
          const v=counts.pairs[pair]??={total:0,added:0,cleared:0};
          v.total+=Number(b.includes(pair));
          v.added+=Number(!a.includes(pair)&&b.includes(pair));
          v.cleared+=Number(a.includes(pair)&&!b.includes(pair));
        }
      }
      stat[mode]=counts;
    }
  }
  return out;
}
function verify(result,prior){
  if(result.n!==prior.n)throw Error('Changed sample count');
  for(const key of Object.keys(variants)){
    const a=result[key].peak,b=prior[key].peak;
    for(const k of ['median','p95','worst'])if(!(Math.abs(a[k]-b[k])<1e-7))throw Error('Peak changed');
  }
}
if(require.main===module)motion.main(replay,parts=>motion.combine(parts,summary,verify,archive));
module.exports={pairs,summary,verify};
