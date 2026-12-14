'use strict';
// Reapply the implicated pose to every survey build using the three torso estimates.
const fs=require('node:fs'),{run}=require('./share_grid');
const modes=['shoulders','chest','adjusted'];
function check(p,sample){
  const poses=modes.map(k=>sample[k]);
  return Object.fromEntries([28,56].map(n=>{
    const rows=run(p,poses,n);
    return [n,Object.fromEntries(modes.map((k,i)=>[k,rows[i]]))];
  }));
}
if(require.main===module){
  const {tasks,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(p=>check(p,frames))));
}
module.exports={check};
