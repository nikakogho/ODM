'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const proof=require('../project/pair-witnesses'),result=require('../project/pair-clearance');
const {gather}=require('./pair_triangles'),{cells,shapes,hit}=require('./pair_clearance');
const view=require('../desk/divided-view'),replay=require('./divided_replay');
const {profiles}=require('../project/rig-profiles');
const p=profiles.find(v=>v.id==='short');
test('all proof triangles regenerate from their recorded poses',()=>{
  const faces=new Map();
  for(const [index,v] of Object.entries(proof.poses)){
    for(const n of [28,56]){
      const triangles=[];
      const labels=gather(n,[v.pose],Number(index),(i,j,k,a,b,c)=>triangles.push([i,j,k,[...a,...b,...c]]));
      for(const [i,j,k,xyz] of triangles)faces.set([n,i,labels[j],k].join('/'),xyz);
    }
  }
  for(const row of proof.cases)for(const t of row.triangles){
    const tri=faces.get([t.n,t.pose,t.part,t.triangle].join('/'));
    assert.ok(tri&&tri.every((x,i)=>Math.abs(x-t.vertices[i])<1e-7));
  }
});
test('every rejected translation has a triangle inside the common interior',()=>{
  for(const [index,row] of proof.cases.entries()){
    const orientations=row.orientations.map(t=>({mm:t.mm,cells:t.runs.flatMap(([x,y,a,b])=>
      Array.from({length:b-a+1},(_,i)=>[x,y,a+i]))}));
    const candidates=cells({...row,count:row.total,orientations});
    let unresolved=0;
    for(const c of candidates){
      const boxes=shapes(c,'inner');
      if(!row.triangles.some(t=>boxes.some(b=>hit(t.vertices,0,b))))unresolved++;
    }
    assert.equal(unresolved,result.groups[index].unresolved);
  }
});
test('battery example clears archived drawings in both coordinate systems',()=>{
  const frames=Object.values(proof.poses).map(v=>v.pose);
  for(const n of [28,56]){
    const rows=replay.run(p,frames,n,[[result.battery.example]],true);
    assert.ok(rows.every(v=>v[0].length===0));
  }
});
test('the dashboard distinguishes individual space from overall balance',()=>{
  const html=view.pair({'pair-clearance':{count:18,frames:7910}});
  for(const v of ['18','7,910','60 kg','battery','10%'])assert.ok(html.includes(v));
});
