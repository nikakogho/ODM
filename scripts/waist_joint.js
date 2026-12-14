'use strict';
const {Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const fs=require('node:fs'),path=require('node:path');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),c=require('../desk/carried'),f=require('../desk/fixed');
const {score}=require('./rig_bands'),{axis}=require('./waist_axis'),{tilt}=require('./waist_tilt');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const weights=[0,.25,.5,.75,1],angles=[0,.5,1];
const fields=['waist','harness','gear','any'];
function evaluate(scene,g,start,size){
  const {hits,flags}=score(scene);
  const gear=f.inspect(scene,g,start,f.sample(scene),'pivot',size).some(r=>r.body.length||r.harness.length);
  return {waist:hits.includes('Waist'),harness:flags.any,gear,any:flags.any||gear,hits};
}
function compare(p,q){
  const ref=b.reference(p),base=f.reference(p),size=f.scale(p);
  const g=m.shape(p,q),scene=b.shoulders(b.simulate(p,q,{},ref),g,-1);
  const check=v=>evaluate(v,g,base,size);
  function grid(rise){
    return weights.flatMap(w=>{
      const moved=c.shifted(scene,ref,rise,axis(g.spine.y,w));
      return angles.map(t=>check(tilt(moved,g,ref,t)));
    });
  }
  return {build:p.id,pose:q.id,start:check(scene),quarter:grid(.25),half:grid(.5)};
}
function summarize(rows,key){
  const n=rows.length,results={n};
  for(const flag of fields){
    const persistent=rows.filter(r=>r[key].every(v=>v[flag]));
    const baseline=rows.filter(r=>r.start[flag]);
    const inherited=persistent.filter(r=>r.start[flag]).length;
    const counts=weights.map((w,i)=>angles.map((a,j)=>rows.filter(r=>r[key][3*i+j][flag]).length));
    results[flag]={counts,bestSingle:Math.min(...counts.flat()),all:persistent.length,
      original:baseline.length,alsoOriginal:inherited,newPersistent:persistent.length-inherited};
  }
  results.cases=rows.filter(r=>r[key].every(v=>v.any)).map(r=>({
    build:r.build,pose:r.pose,original:r.start.any,waistAlways:r[key].every(v=>v.waist),
    commonBodyHits:r[key][0].hits.filter(h=>r[key].every(v=>v.hits.includes(h)))
  }));
  return results;
}
function worker(group){
  return new Promise((resolve,reject)=>{
    const worker=new Worker(__filename,{workerData:group});
    worker.once('error',reject);
    worker.once('message',resolve);
    worker.once('exit',code=>{if(code!==0)reject(Error('Worker failed '+code))});
  });
}
async function report(){
  const jobs=profiles.flatMap(p=>poses.map(q=>[p,q]));
  const rows=(await Promise.all([0,1,2,3].map(i=>worker(jobs.filter((_,j)=>j%4===i))))).flat();
  if(rows.length!==208||new Set(rows.map(r=>r.build+'/'+r.pose)).size!==208)throw Error('Missing pairs');
  const summarizeBoth=r=>({quarter:summarize(r,'quarter'),half:summarize(r,'half')});
  return {weights,angles,pooled:summarizeBoth(rows),rightStep:summarizeBoth(rows.filter(r=>r.pose==='right-step'))};
}
if(!isMainThread&&require.main===module)parentPort.postMessage(workerData.map(([p,q])=>compare(p,q)));
else if(require.main===module)report().then(result=>fs.writeFileSync(path.join(__dirname,'../project/waist-joint.json'),JSON.stringify(result,null,2)+'\n'));
module.exports={compare,summarize,report};
