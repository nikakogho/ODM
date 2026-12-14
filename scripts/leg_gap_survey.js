'use strict';
const {compare}=require('./leg_drop');
const {controls}=require('./leg_conflicts');
const fs=require('node:fs');

function pair(p){
  if(!Object.values(p).every(v=>Number.isFinite(v)&&v>0))throw Error('Expected positive dimensions');
  const [standing,rightStep]=compare(p,[controls.standing,controls.rightStep]);
  return {standing,rightStep};
}

if(require.main===module){
  const rows=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(rows.map(pair)));
}
module.exports={pair};
