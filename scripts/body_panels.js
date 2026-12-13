// Follow-up to the rigid-panel comparison. Compare the same pose samples.
const {writeFileSync}=require('node:fs');
const m=require('../desk/body-motion');
const {plan,challenge,frames,ratios}=require('../project/body-motion.json');
const {profiles}=require('../project/body-sizes.json');
const {checkScene,probe,count}=require('./body_crossings');
function lengths(part){
  // Same azimuth on consecutive rings, excluding cap centres and diagonals.
  const p=part.positions,spans=[];
  for(let k=0;k<p.length-126;k+=3)
    spans.push(Math.hypot(...[0,1,2].map(i=>p[k+i]-p[k+i+120])));
  return spans;
}
function generate(){
  const poses=[...plan.poses_deg,challenge];
  const straight={};
  for(const layout of Object.keys(m.layouts)){
    const samples=profiles.flatMap(p=>{
      const size=m.proportions(p,profiles[0]);
      return poses.map(pose=>checkScene(m.scene(pose,size,m.evaluate(pose,size,layout,ratios),'straight')));
    });
    straight[layout]=count(samples);
  }
  const rows=profiles.map(p=>{
    const size=m.proportions(p,profiles[0]),extremes={};
    const rest=new Map(),hits=[];
    let thighs=0,bands=0,opposite=0;
    for(let frame=0;frame<=frames;frame++){
      const pose=frame===frames?challenge:m.pose(plan,frame);
      const scene=m.scene(pose,size,m.evaluate(pose,size,'free',ratios),'blend');
      const parts=new Map(scene.map(part=>[part.name,part]));
      hits.push(checkScene(scene));
      const hit=(a,b)=>probe(parts,[a,b]).some(Boolean);
      thighs+=+hit('L upper leg','R upper leg');
      bands+=+hit('L thigh zone','R thigh zone');
      opposite+=+(hit('L thigh zone','R upper leg')||hit('R thigh zone','L upper leg'));
      for(const part of scene.filter(p=>/shoulder zone|pelvis zone/.test(p.name))){
        const spans=lengths(part);
        if(!frame)rest.set(part.name,spans);
        const key=part.name.slice(2),baseline=rest.get(part.name);
        const record=extremes[key]??={min:1,max:1};
        for(const [i,d] of spans.entries()){
          const ratio=d/baseline[i];
          if(!Number.isFinite(ratio))throw Error('Bad span');
          for(const side of ['min','max']){
            if(side==='min'?ratio>=record.min:ratio<=record.max)continue;
            record[side]=ratio;
            record[side+'At']={frame,pose:pose.label,part:part.name,index:i};
          }
        }
      }
    }
    for(const x of Object.values(extremes))for(const k of ['min','max'])x[k]=+x[k].toFixed(6);
    return {profile:p.id,targets:count(hits),thighs,bands,opposite,extremes};
  });
  const sum=k=>rows.reduce((s,r)=>s+r[k],0);
  return {scope:'Illustration only. Counts of sampled scenes. Length ratios compare drawn spans to standing, with no constitutive law.',
    straight,blend:{samples:profiles.length*(frames+1),challengeFrame:frames,thighs:sum('thighs'),bands:sum('bands'),
      opposite:sum('opposite'),targetCrossings:rows.reduce((s,r)=>s+r.targets.any,0),rows}};
}
if(require.main===module){
  const report=generate();
  writeFileSync(__dirname+'/../project/body-panels.json',JSON.stringify(report,null,2)+'\n');
  console.log(report.straight,report.blend);
}
module.exports={lengths,generate};
