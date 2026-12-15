'use strict';
// Virtual primary surfaces only. Hold the direct joins, lower bands and standing gear choice fixed.
const fs=require('node:fs'), boxes=require('./nine_boxes'), trial=require('./chest_turn');
const m=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const rim=require('../desk/chest-rim'), waist=require('../desk/waist-rims'), bands=require('../desk/rig-bands');
const {audit,crossingFaces}=require('./rig_audit'),{poses}=require('../project/rig-poses');
const step=poses.find(p=>p.id==='right-step'), flat=boxes.layout('flat');
if(!step||flat.length!==9||boxes.collisionPairs(flat).length)throw Error('Changed inputs');

function change(scene,g,dip){
  if(![5.25,10.5].includes(dip))throw Error('Unexpected side dip');
  const base=rim.chest(scene);
  const grids=[28,56].map(n=>rim.columns(scene.panels,n)).filter(v=>v.length*12===base.positions.length);
  if(grids.length!==1)throw Error('Ambiguous chest columns');
  const grid=grids[0];
  // Use the actual nonuniform angles, including all 20 shared panel columns.
  const weights=grid.map(({angle,name})=>{
    const q=m.clamp((Math.abs(Math.sin(angle))-.8)/.2);
    if(name&&q!==0)throw Error('Moved shared column');
    return q*q*(3-2*q);
  });
  function build(extra){
    const rows=[-10.5,-9.5,9.5,10.5].map((h,j)=>grid.map(({angle:a},i)=>{
      const inset=(j===0||j===3)?.9:0;
      const p=g.spine.point((g.A+7-inset)*Math.sin(a),g.H+h,(g.B+5-inset)*Math.cos(a));
      const v=bands.chestSide(p,g,'dip',a);
      return m.sub(v,m.mul(g.spine.y,extra*weights[i]));
    }));
    const raw=m.surface('Chest',base.group,base.color,rows,true);
    if(raw.indices.length!==base.indices.length||raw.indices.some((v,i)=>v!==base.indices[i]))
      throw Error('Changed connectivity');
    return bands.deform({zones:[raw],panels:[]},g).zones[0];
  }
  const control=build(0), next=dip===5.25?control:build(dip-5.25);
  let controlError=0,shift=0;
  for(let i=0;i<4*grid.length;i++){
    const a=waist.vertex(base,i),d=m.sub(a,waist.vertex(next,i)),s=m.dot(d,g.spine.y);
    const weight=weights[i%grid.length];
    controlError=Math.max(controlError,m.len(m.sub(a,waist.vertex(control,i))));
    if((!weight&&m.len(d)>1e-9)||Math.abs(s-weight*(dip-5.25))>1e-9)
      throw Error('Unexpected movement');
    shift=Math.max(shift,s);
  }
  if(!(controlError<1e-9&&Math.abs(shift-(dip-5.25))<1e-9))throw Error('Control mismatch');
  const out={...scene,zones:scene.zones.map(v=>v===base?next:v)};
  return {scene:out,controlError,joinError:rim.check(out),shift};
}

function measure(p,q,scene,items){
  const chest=rim.chest(scene),check=audit([chest],[]);
  if(check.degenerate.length)throw Error('Degenerate chest band, crossing test undefined');
  const {flags,pairs}=trial.inspect(scene), parts=scene.panels, hits=[...pairs];
  if(flags.thighBands)hits.push('L thigh band / R thigh band');
  if(flags.hipBelt||flags.belt){
    for(const v of parts)if(crossingFaces(v,[waist.waist(scene)]).length)hits.push(v.name+' / Waist');
  }
  if(flags.fold)for(const v of audit(parts,[]).self)hits.push(v+' / fold');
  if(flags.panels)for(const [i,v] of parts.entries())for(const z of parts.slice(i+1)){
    if(crossingFaces(v,[z]).length)hits.push(v.name+' / '+z.name);
  }
  // Count even a crossing at the last strip row, and test all other primary zones.
  for(const v of parts)if((flags.chest||v.family==='lower')&&crossingFaces(v,[chest]).length)
    hits.push(v.name+' / Chest');
  for(const v of scene.zones.filter(bands.primary))if(v!==chest&&crossingFaces(v,[chest]).length)
    hits.push('Chest / '+v.name);
  if(flags.any&&!hits.length)throw Error('Unattributed crossing');
  const fold=check.self.map(v=>v+' / fold'), equipment=[];
  for(const [kind,pairs] of Object.entries(boxes.check(p,q,scene,items))){
    for(const [idx,name] of pairs)equipment.push('Box '+idx+' / '+kind+' / '+name);
  }
  return {harness:hits.concat(fold),equipment,fold,degenerate:check.degenerate};
}

function screen(p,turns){
  const depth=boxes.setting(p)+10, items=boxes.place(flat,depth);
  const out={depth,controlError:0,joinError:0,shift:0};
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    out[n]=[m.standing(),step,...turns].map(q=>{
      const base=boxes.drawing(p,q,n,w,.5), result=change(base,m.shape(p,q),10.5);
      for(const k of ['controlError','joinError','shift'])out[k]=Math.max(out[k],result[k]);
      return {before:measure(p,q,base,items),after:measure(p,q,result.scene,items)};
    });
  }
  return out;
}
if(require.main===module){
  const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>screen(p,turns))));
}
module.exports={screen,change,measure};
