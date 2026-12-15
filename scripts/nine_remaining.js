'use strict';
// Replay the candidate without modifying the positions or connectivity of any surface.
const fs=require('node:fs'), m=require('../desk/rig-model'), curve=require('../desk/belt-curve');
const boxes=require('./nine_boxes'), dip=require('./nine_chest_dip');
const {slab}=require('./nine_chest_arm'), {crossingFaces}=require('./rig_audit');
const {poses}=require('../project/rig-poses'), step=poses.find(p=>p.id==='right-step');
const flat=boxes.layout('flat'), vertical={o:[0,0,0],y:m.Y};

// A shared arm triangle and a shared range of heights are diagnostics, not
// evidence that two intersection segments meet at a point.
function nearby(limb,part,targets){
  const crossed=crossingFaces(part,[limb]);
  const limbFaces=new Set(crossingFaces(limb,[part]));
  if(!crossed.length||!limbFaces.size)throw Error('Missing named crossing');
  const ys=crossed.flatMap(i=>part.indices.slice(3*i,3*i+3).map(k=>part.positions[3*k+1]));
  const lo=Math.min(...ys), hi=Math.max(...ys);
  const whole=[], local=[], shared=[];
  for(const target of targets){
    const faces=crossingFaces(limb,[target]);
    if(!faces.length)continue;
    whole.push(target.name);
    const near=crossingFaces(limb,[slab(target,vertical,lo,hi)]);
    if(near.length)local.push(target.name);
    if(near.some(f=>limbFaces.has(f)))shared.push(target.name);
  }
  return {whole,local,shared};
}

function inspect(p,q,scene,items){
  const after=dip.measure(p,q,scene,items);
  if(after.equipment.length||after.fold.length||after.degenerate.length)
    throw Error('Changed candidate control');
  const find=name=>scene.body.find(v=>v.name===name);
  const thighs=!!crossingFaces(find('L thigh'),[find('R thigh')]).length;
  const context={};
  for(const pair of after.harness){
    const [label,name]=pair.split(' / ');
    if(!/^(Waist|[LR] hip)$/.test(label))continue;
    const part=[...scene.zones,...scene.panels].find(v=>v.name===label);
    const targets=['Trunk','Pelvis','L thigh','R thigh'].filter(k=>k!==name).map(find);
    context[pair]=nearby(find(name),part,targets);
  }
  return {after,thighs,context};
}
function run(p,turns){
  const depth=boxes.setting(p)+10, items=boxes.place(flat,depth);
  const out={depth};
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    out[n]=[m.standing(),step,...turns].map(q=>{
      const base=boxes.drawing(p,q,n,w,.5);
      const {scene}=dip.change(base,m.shape(p,q),10.5);
      return inspect(p,q,scene,items);
    });
  }
  return out;
}
if(require.main===module){
  const {tasks,turns}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,turns))));
}
module.exports={run,nearby};
