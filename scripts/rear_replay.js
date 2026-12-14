'use strict';
const fs=require('node:fs'),rear=require('./pack_rear');
const {profiles}=require('../project/rig-profiles');
const {id,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(rear.run(profiles.find(p=>p.id===id),frames,n)));
