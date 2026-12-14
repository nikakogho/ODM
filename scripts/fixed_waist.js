// Attribute each waist crossing to the mannequin surfaces it actually crosses.
const m=require('../desk/rig-model'),b=require('../desk/rig-bands'),c=require('../desk/carried');
const {audit}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const fs=require('node:fs');
function classify(scene){
  const waist=scene.zones.filter(z=>z.name==='Waist');
  if(waist.length!==1)throw Error('One primary waist required');
  const crossed=scene.body.filter(p=>audit(waist,[p]).body.length>0);
  return crossed.map(p=>p.name).sort().join(' + ')||'none';
}
function compare(resolution){
  const groups=['none','quarterPelvis','quarterTorso','pelvis','torso'];
  const counts=Object.fromEntries(groups.map(key=>[key,{}]));
  for(const p of profiles){
    const ref=b.reference(p);
    for(const pose of poses){
      const g=m.shape(p,pose);
      const scene=b.shoulders(b.simulate(p,pose,{resolution},ref),g,-1);
      if(scene.zones.find(z=>z.name==='Waist').positions.length!==12*resolution)
        throw Error('Changed surface sampling');
      const cases=[[0,m.Y],[.25,m.Y],[.25,g.spine.y],[.5,m.Y],[.5,g.spine.y]];
      for(const [i,[rise,axis]] of cases.entries()){
        const hit=classify(c.shifted(scene,ref,rise,axis)),row=counts[groups[i]];
        row[hit]=(row[hit]||0)+1;
      }
    }
  }
  return counts;
}
function report(){
  return Object.fromEntries([28,56].map(res=>[res,compare(res)]));
}
if(require.main===module)fs.writeFileSync('project/fixed-waist.json',JSON.stringify(report(),null,2)+'\n');
module.exports={classify,compare,report};
