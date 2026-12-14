// Paired comparison of five imposed directions at each of two fixed rises.
const fs=require('node:fs'),path=require('node:path');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),c=require('../desk/carried');
const {classify}=require('./fixed_waist');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const weights=[0,.25,.5,.75,1], rises=[.25,.5], resolution=28;

function axis(torso,w){
  return m.unit(m.mix(m.Y,torso,w));
}
function summary(rows){
  const flags=rows.map(row=>row.map(v=>v!=='none'));
  const count=predicate=>flags.filter(predicate).length;
  const byWeight=weights.map((weight,i)=>{
    const against=j=>({added:count(a=>a[i]&&!a[j]),removed:count(a=>!a[i]&&a[j])});
    const surfaces={};
    for(const row of rows)surfaces[row[i]]=(surfaces[row[i]]||0)+1;
    return {weight,crossings:count(a=>a[i]),vsPelvis:against(0),vsTorso:against(4),surfaces};
  });
  const bothEndpoints=count(a=>a[0]&&a[4]);
  const allFive=count(a=>a.every(Boolean));
  return {n:rows.length,byWeight,bothEndpoints,allFive,
    clearedOnlyByInterior:bothEndpoints-allFive,
    crossedOnlyByInterior:count(a=>!a[0]&&!a[4]&&a.some(Boolean)),
    bestSingle:Math.min(...byWeight.map(r=>r.crossings))};
}
function report(){
  const runs=rises.map(()=>({pooled:[],rightStep:[]}));
  for(const p of profiles){
    const ref=b.reference(p);
    for(const q of poses){
      const g=m.shape(p,q),scene=b.shoulders(b.simulate(p,q,{resolution},ref),g,-1);
      const directions=weights.map(w=>axis(g.spine.y,w));
      for(const [i,rise] of rises.entries()){
        const row=directions.map(d=>classify(c.shifted(scene,ref,rise,d)));
        runs[i].pooled.push(row);
        if(q.id==='right-step')runs[i].rightStep.push(row);
      }
    }
  }
  return {resolution,results:runs.map((r,i)=>({rise:rises[i],pooled:summary(r.pooled),
    rightStep:summary(r.rightStep)}))};
}
if(require.main===module){
  fs.writeFileSync(path.join(__dirname,'../project/waist-axis.json'),JSON.stringify(report(),null,2)+'\n');
}
module.exports={axis,summary,report};
