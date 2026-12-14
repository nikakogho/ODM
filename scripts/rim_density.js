'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const rims=require('../desk/waist-rims'),chest=require('../desk/chest-rim'),curve=require('../desk/belt-curve');
const {poses}=require('../project/rig-poses'),{height}=require('../project/belt-joint');
const {audit,crossingFaces}=require('./rig_audit');
const step=poses.find(p=>p.id==='right-step');
function surface(panel,g,count,flip){
  const rows=Array.from({length:count+1},(_,j)=>Array.from({length:5},(_,i)=>{
    const a=rims.vertex(panel,i),z=rims.vertex(panel,i+40);
    return j===0?a:j===count?z:m.mix(a,z,j/count);
  }));
  const part=m.surface(panel.name,panel.group,panel.color,rows);
  const mesh=b.deform({zones:[],panels:[part]},g).panels[0];
  for(let i=0;i<15;i++){
    mesh.positions[i]=part.positions[i];
    mesh.positions[count*15+i]=part.positions[count*15+i];
  }
  if(count===8&&mesh.positions.some((v,i)=>v!==panel.positions[i]))throw Error('Changed control');
  if(flip)for(let i=0;i<mesh.indices.length;i+=6){
    const a=mesh.indices[i];
    mesh.indices.splice(i,6,a,a+1,a+6,a,a+6,a+5);
  }
  return mesh;
}
function test(scene,g,count,flip){
  const parts=scene.panels.filter(p=>p.family==='upper').map(p=>surface(p,g,count,flip));
  const report=audit(parts,[]);
  if(report.degenerate.length)throw Error('Collapsed panel');
  const waist=[],band=[],away=[];
  for(const p of parts){
    if(crossingFaces(p,[rims.waist(scene)]).length)waist.push(p.name);
    const hits=crossingFaces(p,[chest.chest(scene)]);
    if(hits.length)band.push(p.name);
    if(hits.some(i=>i<8*(count-1)))away.push(p.name);
  }
  return {waist,band,away,fold:report.self,other:report.other};
}
function run(p,n){
  const g=m.shape(p,step),raw=curve.build(p,step,curve.reference(p,n),height,n);
  const direct=chest.join(chest.build(raw,g),g,'direct');
  return Object.fromEntries([8,16,32].flatMap(rows=>[false,true].map(flip=>[
    rows+(flip?'b':'a'),test(direct,g,rows,flip)])));
}
if(require.main===module){
  const {tasks,n}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,n))));
}
module.exports={surface,test,run};
