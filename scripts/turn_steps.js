'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),step=require('../desk/thigh-step');
const rims=require('../desk/waist-rims'),curve=require('../desk/belt-curve'),{height}=require('../project/belt-joint');
const {crossingFaces,audit}=require('./rig_audit'),source=require('./shoulder_map'),screen=require('./turn_panel');
const {inspect}=require('../desk/leg-audit');
const grids=[28,56,112];
function choices(p,n){
  const input=step.endpoints(m.shape(p,m.standing()),n);
  const blocked=step.steps.map(t=>{
    const v=inspect({body:input.figure.body,zones:step.bands(input,t)});
    return v.thighs||v.bands||!!v.left.length||!!v.right.length;
  });
  if(!blocked[0]||blocked[4])throw Error('Expected the switch group');
  return {blocked,two:4,three:step.pick(blocked,[0,2,4]),five:step.pick(blocked,[0,1,2,3,4])};
}
function scene(p,q,n,t,weights){
  const g=m.shape(p,q),raw=step.rawScene(p,q,n,t);
  return curve.change(rims.build(raw,g,true),weights,height);
}
function score(s){
  const parts=screen.parts(s),[left,right,a,b]=parts;
  const hits=screen.test(parts,source.targets(s.body));
  if(crossingFaces(a,[b]).length)hits.push('Both bands');
  const belt=rims.waist(s);
  for(const panel of [left,right])if(crossingFaces(panel,[belt]).length)hits.push(panel.name+' / Waist');
  const checks=audit(s.panels,[]);
  if(checks.degenerate.length)throw Error('Degenerate panel');
  for(const name of checks.self)hits.push(name+' fold');
  for(const name of checks.other)hits.push(name+' overlap');
  return hits;
}
function run(p,q){
  const out={};
  for(const n of grids){
    const settings=choices(p,n),weights=curve.reference(p,n);
    const scenes=step.steps.map(t=>scene(p,q,n,t,weights));
    const [l,r]=scenes[0].body.filter(z=>z.name.endsWith(' thigh'));
    out[n]={settings,thighs:!!crossingFaces(l,[r]).length,cases:scenes.map(score)};
  }
  return out;
}
if(require.main===module){
  const {tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,frames[0].pose))));
}
module.exports={choices,scene,score,run};
