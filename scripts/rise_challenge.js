'use strict';
// Reuse the same calculations for individual recorded poses and survey builds.
const fs=require('node:fs'),rise=require('./rise_windows');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
if(require.main===module){
  const {tasks,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  const input=frames.map(q=>typeof q==='string'?poses.find(p=>p.id===q):q);
  const rows=tasks.map(t=>rise.run(typeof t==='string'?profiles.find(p=>p.id===t):t,input,n));
  process.stdout.write(JSON.stringify(rows));
}
