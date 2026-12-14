'use strict';
const fs=require('node:fs'),{run}=require('./front_motion');
const {poses}=require('../project/rig-poses');
if(require.main===module){
  const {tasks,n,frames,variants}=JSON.parse(fs.readFileSync(0,'utf8'));
  const chosen=frames.map(id=>poses.find(q=>q.id===id));
  if(chosen.some(q=>!q))throw Error('Missing pose');
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,chosen,n,variants))));
}
