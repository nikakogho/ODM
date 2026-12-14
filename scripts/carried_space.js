const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),c=require('../desk/carried');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const layouts=['pelvis','trunk','sides'];
const scenarios={primary:[1,10],small:[.75,10],large:[1.25,10],offset:[1,18]};
function score(s,g,l,scale,gap){
  const hits=c.inspect(s,g,l,scale,gap);
  const body=[...new Set(hits.flatMap(h=>h.body))],harness=[...new Set(hits.flatMap(h=>h.harness))];
  return {body,harness,any:!!(body.length||harness.length)};
}
function divergence(g,size,gap){
  const a=c.boxes(g,'pelvis',size,gap),d=c.boxes(g,'trunk',size,gap);
  let max=0;
  for(let j=0;j<2;j++)for(let i=0;i<8;i++){
    const v=a[j].half.map((x,k)=>((i>>k)&1)?x:-x);
    max=Math.max(max,m.len(m.sub(c.world(a[j],v),c.world(d[j],v))));
  }
  return max/(2*a[0].half[1])*100;
}
function assess(p,q,settings,reference){
  const g=m.shape(p,q),scene=b.shoulders(b.simulate(p,q,{},reference),g,-1);
  const result={};
  for(const [name,[size,gap]] of Object.entries(settings)){
    const row={divergence:divergence(g,size,gap)};
    for(const l of layouts)row[l]=score(scene,g,l,size,gap);
    result[name]=row;
  }
  return result;
}
function report(rows){
  const out={n:rows.length};
  const values=rows.map(row=>row.divergence).sort((a,b)=>a-b);
  const round=v=>+v.toFixed(4);
  out.divergence={median:round((values[(values.length-1)>>1]+values[values.length>>1])/2),
    p95:round(values[Math.ceil(.95*values.length)-1]),max:round(values.at(-1))};
  for(const l of layouts){
    const samples=rows.map(row=>row[l]);
    const byPart={};
    for(const r of samples)for(const k of [...r.body,...r.harness])byPart[k]=(byPart[k]||0)+1;
    out[l]={body:samples.filter(r=>r.body.length).length,harness:samples.filter(r=>r.harness.length).length,
      any:samples.filter(r=>r.any).length,byPart};
  }
  return out;
}
function pooled(group){
  const rows=profiles.flatMap(p=>{
    const ref=b.reference(p);
    return group.map(q=>assess(p,q,scenarios,ref));
  });
  return Object.fromEntries(Object.keys(scenarios).map(k=>[k,report(rows.map(row=>row[k]))]));
}
if(require.main===module){
  const input=JSON.parse(fs.readFileSync(0,'utf8'));
  if(input.summary){
    process.stdout.write(JSON.stringify({scenarios,standing:pooled([m.standing()]),pooled:pooled(poses)}));
  }else{
    const data=Object.fromEntries(profiles.map(p=>{
      const ref=b.reference(p);
      const rows=input.frames.map(q=>assess(p,q,{primary:scenarios.primary},ref).primary);
      return [p.id,rows];
    }));
    process.stdout.write(JSON.stringify(data));
  }
}
module.exports={assess,divergence,pooled,report,scenarios};
