'use strict';
const motion=require('./panel_motion'),joins=require('../desk/rig-joins');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),r=require('../desk/rig-panels');
const {distribution}=require('./rig_adjust'),archive=require('../project/panel-motion');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const counts=[28,56],metrics=['tracked','drift','closest'];
function draw(p,q,count){
  const g=m.shape(p,q),raw=r.simulate(p,q,'wrap',{iterations:12,resolution:count,...b.combined});
  const scene=b.shoulders(b.deform(raw,g,b.combined.taper),g,-1);
  return {scene,g};
}
function start(p,count){
  const {scene,g}=draw(p,m.standing(),count);
  return joins.match(scene,g);
}
function reduce(readings){
  const output={};
  for(const k of joins.groups){
    const subset=readings.filter(row=>row.group===k);
    output[k]={};
    for(const metric of metrics){
      const worst=subset.reduce((a,b)=>a[metric]>b[metric]?a:b);
      output[k][metric]={value:worst[metric],panel:worst.panel,column:worst.column};
    }
  }
  return output;
}
function replay(p,frames){
  const refs=counts.map(n=>start(p,n)),base=motion.controls(p);
  return frames.map(([clip,group,q])=>{
    const result={profile:p.id,group,clip};
    for(const [i,n] of counts.entries()){
      const {scene,g}=draw(p,q,n);
      if(!i)Object.assign(result,motion.inspect(scene,g,p,base.ref,base.boxes));
      result[n]=reduce(joins.measure(scene,g,refs[i]));
    }
    return result;
  });
}
function summarize(rows){
  const out={n:rows.length,harness:rows.filter(r=>r.harness).length,gear:rows.filter(r=>r.gear).length,
    peak:distribution(rows.map(r=>r.peak))};
  for(const n of counts){
    out[n]={};
    for(const k of joins.groups){
      const group=out[n][k]={};
      for(const metric of metrics){
        const values=rows.map(r=>r[n][k][metric].value);
        const row=rows[values.indexOf(Math.max(...values))];
        const {profile,clip,group:pose}=row,{panel,column}=row[n][k][metric];
        group[metric]={...distribution(values),changed:values.filter(v=>v>1e-7).length,
          worstCase:{profile,clip,pose,panel,column}};
      }
    }
  }
  return out;
}
function viewer(){
  const rows=profiles.flatMap(p=>replay(p,[m.standing(),...poses].map(q=>['viewer',q.id,q])));
  const standing=summarize(rows.filter(r=>r.group==='stand'));
  const moving=summarize(rows.filter(r=>r.group!=='stand'));
  if(standing.n!==13||moving.n!==208||moving.harness!==13||moving.gear!==0)throw Error('Viewer mismatch');
  return {standing,moving};
}
function combine(parts){
  const out=motion.combine(parts,summarize,(check,base)=>{
    if(['n','gear','harness'].some(k=>check[k]!==base[k])||
       Object.keys(base.peak).some(k=>Math.abs(check.peak[k]-base.peak[k])>1e-7))
      throw Error('Changed control');
  },archive);
  return out;
}
if(require.main===module){
  if(process.argv[2]==='viewer')process.stdout.write(JSON.stringify(viewer()));
  else motion.main(replay,combine);
}
module.exports={counts,metrics,draw,start,reduce,replay,summarize,viewer,combine};
