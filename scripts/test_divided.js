'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const space=require('./divided_space'),replay=require('./divided_replay');
const study=require('../project/divided-report'),volume=require('../project/divided-cases');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const m=require('../desk/rig-model'),view=require('../desk/divided-view');
const layouts=volume.runs.filter(r=>r.layout).map(r=>r.layout.items);
test('triangle clipping sees central crossings even with all corners outside the cell',()=>{
  const grid=Array.from({length:62},()=>Array(84).fill(500));
  space.mark(grid,[[-300,-30,-20],[300,-30,-20],[0,20,20]]);
  assert.equal(grid[14][41],0);
  assert.equal(grid[2][2],500);
});
test('all chosen poses clear and the replay witness is visible in world coordinates',()=>{
  const p=profiles.find(r=>r.id===study.example.profile);
  const result=replay.run(p,[m.standing(),...poses,study.example.pose],28,layouts,true);
  assert.ok(result.slice(0,-1).every(row=>row.every(hits=>!hits.length)));
  const ordered=v=>v.map(q=>q.join(':')).sort();
  assert.deepEqual(ordered(result.at(-1)[1]),ordered(study.example.hits));
  assert.equal(new Set(result.at(-1)[1].map(v=>v[0])).size,4);
});
test('panel distinguishes the selection set from the motion sample',()=>{
  const k=study.chosen;
  const html=view.panel({'divided-report':{selection:study.selection[k].both,sample:study.sample[k].both,
    balanced:study.static[k].balanced,gap:study.static[k].minGapMm}});
  for(const value of ['702 of 8,606','5.6 mm','221 drawings','182'])assert.ok(html.includes(value));
});
