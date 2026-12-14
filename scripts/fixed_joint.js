// Each row comes from one original set of dimensions. Return only aggregate counts.
const m=require('../desk/rig-model'), b=require('../desk/rig-bands'), c=require('../desk/carried'), f=require('../desk/fixed');
const {score}=require('./rig_bands');
const fs=require('node:fs');
const step=require('../project/rig-poses').poses.find(q=>q.id==='right-step');
function summary(records){
  const totals={};
  for(const p of records){
    const ref=b.reference(p),size=f.scale(p);
    const draw=q=>{
      const g=m.shape(p,q);
      const scene=b.shoulders(b.simulate(p,q,{},ref),g,-1);
      return {g,scene};
    };
    const start=draw(m.standing()),move=draw(step);
    const origin=f.reference(p,start.scene);
    for(const [name,{g,scene},rise,axis] of [
      ['standing',start,0,m.Y],['step',move,0,m.Y],
      ['quarterPelvis',move,.25,m.Y],['quarterTorso',move,.25,move.g.spine.y],
      ['pelvis',move,.5,m.Y],['torso',move,.5,move.g.spine.y]
    ]){
      const changed=c.shifted(scene,ref,rise,axis);
      const result=score(changed),harness=result.flags.any,points=f.sample(changed);
      for(const id of ['trunk','pivot']){
        const hits=f.inspect(changed,g,origin,points,id,size,rise,axis);
        const gear=hits.some(h=>h.body.length||h.harness.length);
        const row=(totals[name]??={})[id]??={both:0,gearOnly:0,harnessOnly:0,neither:0,
          waistBody:0,gearWaist:0,gearBody:0};
        row.waistBody+=Number(result.hits.includes('Waist'));
        row.gearWaist+=Number(hits.some(h=>h.harness.includes('Waist')));
        row.gearBody+=Number(hits.some(h=>h.body.length));
        row[gear?(harness?'both':'gearOnly'):(harness?'harnessOnly':'neither')]++;
      }
    }
  }
  return totals;
}
if(require.main===module)process.stdout.write(JSON.stringify(summary(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={summary};
