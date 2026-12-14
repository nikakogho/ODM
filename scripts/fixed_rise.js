// Cross the dashboard waist shifts with both collision-free rear motions.
const fs=require('node:fs');
const m=require('../desk/rig-model'), b=require('../desk/rig-bands'), c=require('../desk/carried'), f=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const rank=a=>a.slice().sort((x,y)=>x-y)[Math.ceil(.95*a.length)-1];
function compare(poses,along,rise){
  const rows=[];
  for(const p of profiles){
    const ref=f.reference(p),edges=b.reference(p),size=f.scale(p);
    for(const q of poses){
      const g=m.shape(p,q),base=b.shoulders(b.simulate(p,q,{},edges),g,-1);
      const axis=along?g.spine.y:m.Y,scene=c.shifted(base,edges,rise,axis);
      const points=f.sample(scene),row={};
      for(const id of ['trunk','pivot']){
        const hits=f.inspect(scene,g,ref,points,id,size,rise,axis);
        row[id]={rms:f.measure(ref,points,hits,size).rms,body:hits.some(x=>x.body.length),
          harness:hits.some(x=>x.harness.length)};
      }
      rows.push(row);
    }
  }
  const result={n:rows.length,rise,axis:along?'torso':'pelvis'};
  for(const id of ['trunk','pivot']){
    const all=rows.map(r=>r[id]);
    result[id]={body:all.filter(x=>x.body).length,harness:all.filter(x=>x.harness).length,
      any:all.filter(x=>x.harness||x.body).length,p95:+rank(all.map(r=>r.rms)).toFixed(4)};
  }
  const delta=rows.map(r=>r.pivot.rms-r.trunk.rms);
  result.better=delta.filter(d=>d< -1e-8).length;
  result.worse=delta.filter(d=>d>1e-8).length;
  return result;
}
function report(){
  return [[false,0],[false,.25],[true,.25],[false,.5],[true,.5]].map(([axis,rise])=>compare(poses,axis,rise));
}
if(require.main===module)fs.writeFileSync('project/fixed-rise.json',JSON.stringify(report(),null,2)+'\n');
module.exports={compare,report};
