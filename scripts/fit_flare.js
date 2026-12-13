'use strict';
// One torso tree per drawing. Only the six altered surfaces need extra checks.
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {invalid}=require('./fit_sweep');
const {audit}=require('./fit_intersections');
const model=require('../desk/fit-model');
const flare=require('../desk/fit-flare');
const {budget}=require('../work/fit-profile-v1/summary.json');
const {ratio}=require('../work/fit-sweep-v1/protocol.json');
const bands=new Set(flare.names);
const modes=['straight','fixed','hip'];
const contrasts={fixedVsStraight:['straight','fixed'],hipVsStraight:['straight','hip'],hipVsFixed:['fixed','hip']};

function variants(row){
  const base=model.build(row,model.select(row,'independent',ratio));
  return {straight:base,fixed:flare.apply(base,5),
          hip:flare.apply(base,budget.k*Math.max(0,row.hipWidth-row.waistWidth))};
}

function sharedAudit(row){
  const parts=variants(row);
  const all=parts.straight.filter(p=>!bands.has(p.name));
  for(const mode of modes){
    const changed=parts[mode].filter(p=>bands.has(p.name));
    assert.equal(changed.length,bands.size);
    for(const p of changed) all.push({...p,name:mode+'|'+p.name});
  }
  // The pinned checker compares every part only to the torso, never to another band.
  const result={straight:[],fixed:[],hip:[]};
  for(const hit of audit(all).contacts){
    const [mode,name]=hit.part.split('|');
    if(name) result[mode].push({...hit,part:name});
    else for(const key of modes) result[key].push(hit);
  }
  return result;
}

function counts(){
  return {contact:0,clear:0,waist:0,pairs:0,byGroup:{},byPart:{},
          byKind:{crossing:0,touching:0,coplanar:0}};
}

function record(out,contacts){
  const waist=contacts.some(r=>r.group==='Waist surround');
  const any=contacts.length>0;
  out[any?'contact':'clear']++;
  if(waist) out.waist++;
  for(const hit of contacts) out.pairs+=hit.count;
  for(const [key,table] of [['group',out.byGroup],['part',out.byPart]]){
    for(const name of new Set(contacts.map(r=>r[key]))) table[name]=(table[name]||0)+1;
  }
  for(const kind of Object.keys(out.byKind)){
    if(contacts.some(r=>r[kind]>0)) out.byKind[kind]++;
  }
  return {any,waist};
}

function sweep(rows,run=sharedAudit){
  const pair=()=>({both:0,cleared:0,newContact:0,neither:0});
  const result={n:rows.length,invalid:{dimensions:0,order:0},valid:0,errorCases:0,
                straight:counts(),fixed:counts(),hip:counts(),paired:{}};
  for(const key of Object.keys(contrasts)) result.paired[key]={any:pair(),waist:pair()};
  for(const row of rows){
    const reason=invalid(row);
    if(reason){result.invalid[reason]++;continue;}
    let hits;
    try {hits=run(row);}
    catch {result.errorCases++;continue;}
    result.valid++;
    const flags={};
    for(const mode of modes) flags[mode]=record(result[mode],hits[mode]);
    for(const [name,[a,b]] of Object.entries(contrasts)){
      for(const key of ['any','waist']){
        const from=flags[a][key],to=flags[b][key];
        result.paired[name][key][from?(to?'both':'cleared'):(to?'newContact':'neither')]++;
      }
    }
  }
  return result;
}

module.exports={variants,sharedAudit,sweep,bands};
if(require.main===module) process.stdout.write(JSON.stringify(sweep(JSON.parse(readFileSync(0,'utf8'))))+'\n');
