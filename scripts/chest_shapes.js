'use strict';
const fs=require('node:fs');
const m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const {profiles}=require('../project/rig-profiles');
const {audit}=require('./rig_audit'),{compare}=require('./chest_motion');
const variants={tapered:true,dip:'dip',trim:'trim'};

function area(mesh){
  const {indices:ix,positions:p}=mesh,point=i=>p.slice(3*ix[i],3*ix[i]+3);
  let sum=0;
  for(let i=0;i<ix.length;i+=3){
    const a=point(i);
    sum+=m.len(m.cross(m.sub(point(i+1),a),m.sub(point(i+2),a)))/2;
  }
  return sum;
}

function survey(p){
  const g=m.shape(p,m.standing()),raw={...m.figure(g),panels:[]};
  const row={};
  const arms=raw.body.filter(v=>v.name.endsWith(' arm'));
  const others=raw.body.filter(v=>!v.name.endsWith(' arm'));
  for(const [name,taper] of Object.entries(variants)){
    const chest=b.deform(raw,g,taper).zones.find(v=>v.name==='Chest');
    const result=audit([chest],others);
    const hit=audit(arms,[chest]).body;
    if(hit.length===1)throw Error('Asymmetric arm check');
    row[name]={chest:!!hit.length,other:!!result.body.length,fold:!!result.self.length,
               degenerate:!!result.degenerate.length,area:area(chest)};
  }
  return row;
}

if(require.main===module){
  const req=JSON.parse(fs.readFileSync(0,'utf8'));
  const result=Array.isArray(req)?profiles.map(p=>compare(p,req,variants)):req.survey.map(survey);
  process.stdout.write(JSON.stringify(result));
}
module.exports={variants,survey,area};
