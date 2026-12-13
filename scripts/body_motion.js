// Run with node scripts/body_motion.js. All model quantities are dimensionless.
const {writeFileSync}=require('node:fs');
const m=require('../desk/body-motion');
const protocol=require('../work/body-motion-v1/protocol.json');
const {profiles}=require('../project/body-sizes.json');
const ref=profiles.find(p=>p.id==='middle');
const plan={poses_deg:protocol.poses_deg,samples_per_interval:protocol.samples_per_interval};
const challenge={label:'Asymmetric bend',torso:41,hip:[21,85],knee:[40,94],reach:[82,50],elbow:[35,22]};
const round=x=>Number(x.toFixed(5));
function tune(){
  // One shared thigh ratio, one torso ratio. Use only the middle profile at Bend,
  // on the training landmarks, before evaluating other poses and proportions.
  const size=m.proportions(ref,ref),pose=plan.poses_deg.find(p=>p.label==='Bend');
  const ratios=m.panels(pose,size).map(p=>{
    const scores=Array.from({length:101},(_,i)=>{
      const t=m.turn(i/100*p.angle,...p.axis);
      return Math.max(m.error(p.body,t,p.target),m.error(p.edge,t,m.turn(0)));
    });
    return scores.indexOf(Math.min(...scores))/100;
  });
  if(ratios[1]!==ratios[2])throw Error('asymmetry in calibration');
  return ratios;
}
function compare(profile,poses,ratios){
  const size=m.proportions(profile,ref);
  const variants=Object.keys(m.layouts).filter(k=>k!=='fit').map(k=>[k,k,1]);
  for(const w of protocol.boundary_weights)variants.push([w===1?'fit':'fit'+w,'fit',w]);
  const results={};
  for(const [id,layout,weight] of variants){
    const peaks={body:0,edge:0},zones=[0,0,0];
    let worst;
    poses.forEach((p,frame)=>{
      m.evaluate(p,size,layout,ratios,weight).forEach(({name,body,edge},i)=>{
        const score=Math.max(body,edge);
        if(!worst||score>worst.score)worst={score,frame,zone:name,pose:p.label};
        peaks.body=Math.max(body,peaks.body);
        peaks.edge=Math.max(edge,peaks.edge);
        zones[i]=Math.max(zones[i],score);
      });
    });
    results[id]={...worst,score:round(worst.score),body:round(peaks.body),edge:round(peaks.edge),zones:zones.map(round)};
  }
  return results;
}
function generate(){
  const ratios=tune(),frames=(plan.poses_deg.length-1)*plan.samples_per_interval+1;
  const poses=Array.from({length:frames},(_,i)=>m.pose(plan,i));
  const cases=profiles.map(p=>({id:p.id,sequence:compare(p,poses,ratios),challenge:compare(p,[challenge],ratios)}));
  const summary={};
  for(const key of ['sequence','challenge']){
    const scores={};
    for(const layout of Object.keys(cases[0][key])){
      const rows=cases.map(c=>c[key][layout]);
      const peak=k=>Math.max(...rows.map(r=>r[k]));
      scores[layout]={body:peak('body'),edge:peak('edge'),worst:peak('score'),
        beatsBoth:cases.filter(c=>c[key][layout].score<Math.min(c[key].fixed.score,c[key].free.score)).length};
    }
    const sensitivity=protocol.priority_ratios.map(weight=>{
      const rank=Object.entries(scores).map(([k,v])=>[k,round(Math.max(v.body,v.edge*weight))]).sort((a,b)=>a[1]-b[1]);
      return {weight,rank};
    });
    summary[key]={scores,sensitivity};
  }
  return {plan,challenge,ratios,frames,unit:'percent of normalized mannequin height',summary,cases};
}
if(require.main===module)writeFileSync(__dirname+'/../project/body-motion.json',JSON.stringify(generate(),null,2)+'\n');
module.exports={generate,compare};
