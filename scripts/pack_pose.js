'use strict';
const fs=require('node:fs'),{run}=require('./pack_motion');
const {poses}=require('../project/rig-poses'),{profiles}=require('../project/rig-profiles');
if(require.main===module){
  const {tasks,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  const actions=frames.map(k=>poses.find(q=>q.id===k));
  if(actions.some(q=>!q))throw Error('Invalid pose');
  process.stdout.write(JSON.stringify(tasks.map(t=>run(typeof t==='string'?profiles.find(p=>p.id===t):t,actions,n))));
}
