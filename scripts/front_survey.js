'use strict';
// Only the two shoulder strips are varied, with the same mannequin as the full survey.
const fs=require('node:fs'),front=require('../desk/shoulder-front');
const {controls}=require('./current_survey'),{inspect,grids}=require('./shoulder_front');
function check(p){
  const row={};
  for(const n of grids){
    const results=row[n]={};
    for(const [name,q] of Object.entries(controls)){
      const scores=inspect(p,q,n,null,true),pose=results[name]={};
      for(const k of front.keys){
        if(scores[k].folds.length)throw Error('Fold or intersection between strips');
        pose[k]=scores[k].original;
      }
    }
  }
  return row;
}
if(require.main===module){
  const records=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(records.map(check)));
}
module.exports={check};
