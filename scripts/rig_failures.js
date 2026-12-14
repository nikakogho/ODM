'use strict';

const fs=require('node:fs');
const {simulate}=require('../desk/rig-panels');
const {audit}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles.json');

function evaluate(profile,pose,options,iterations){
  const scene=simulate(profile,pose,'wrap',{...options,iterations});
  const panels=iterations===48?scene.panels:scene.panels.filter(p=>p.family==='lower');
  if(panels.length!==(iterations===48?6:2))throw Error('Panel mismatch');
  const hits=audit(panels,scene.body);
  const targets={};
  for(const name of hits.body){
    const panel=panels.find(p=>p.name===name);
    const parts=scene.body.filter(part=>audit([panel],[part]).body.length).map(part=>part.name);
    if(!parts.length||new Set(parts).size!==parts.length)throw Error('Missing or ambiguous target');
    targets[name]=parts;
  }
  const hips=panels.filter(p=>p.family==='lower');
  const max=key=>Math.max(...hips.map(p=>p.score[key]));
  const result={...hits,targets,elongation:max('elongation'),shortening:max('shortening')};
  if(!Number.isFinite(result.elongation+result.shortening))throw Error('Invalid score');
  return result;
}

if(require.main===module){
  const {frames,options,sweeps}=JSON.parse(fs.readFileSync(0,'utf8'));
  const records=Object.fromEntries(profiles.map(p=>[p.id,frames.map(pose=>
    sweeps.map(n=>evaluate(p,pose,options,n)))]));
  process.stdout.write(JSON.stringify(records));
}
