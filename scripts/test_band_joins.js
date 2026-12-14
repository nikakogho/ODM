'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
const m=require('../desk/rig-model'),j=require('../desk/rig-joins');
const audit=require('./band_joins'),study=require('./waist_ring');
const data=require('../project/band-joins'),result=require('../project/waist-ring');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,a+' vs '+b);

test('project onto the interior, edge and corners and reject singular triangles',()=>{
  const f=[[0,0,0],[1,0,0],[0,1,0]];
  assert.deepEqual(j.project([.25,.5,-10],f),[.25,.25,.5]);
  assert.deepEqual(j.project([1,1,3],f),[0,.5,.5]);
  assert.deepEqual(j.project([-4,-5,1],f),[1,0,0]);
  assert.throws(()=>j.project([0,0,0],[...f.slice(0,2),[3,0,0]]),/Collapsed/);
});
test('all six panels on both sides have matched ends and follow their local frames',()=>{
  const p=profiles[3],ref=audit.start(p,28),{scene,g}=audit.draw(p,poses[2],28);
  for(const side of ['L','R'])for(const [i,k] of j.groups.entries()){
    const links=ref.links.filter(a=>a.side===side&&a.group===k);
    assert.equal(links.length,i<2?10:5);
    for(const l of links){
      close(l.weights.reduce((a,b)=>a+b),1);
      const faces=j.triangles(scene.zones.find(z=>z.name===l.band));
      const point=j.vertex(scene.panels.find(z=>z.name===l.name),l.index);
      const brute=Math.min(...faces.map(({points:f})=>m.len(m.sub(point,j.apply(f,j.project(point,f))))));
      close(j.nearest(point,faces).distance,brute);
    }
  }
  const rows=j.measure(scene,g,ref);
  for(const r of rows)if(r.group!=='upperWaist')close(r.drift,0);
  assert.ok(rows.some(r=>r.drift>1));
  assert.throws(()=>j.measure(scene,g,audit.start(p,56)),/Changed band/);
});
test('each ring has two open rims and shared edges with opposite winding',()=>{
  for(const p of profiles){
    const {base,middle,shared}=study.stages(p,poses[2]);
    for(const s of [middle,shared]){
      const part=s.zones.find(z=>z.name==='Waist'),edges=new Map();
      const index=part.indices;
      for(let i=0;i<index.length;i++){
        const a=index[i],b=index[i%3===2?i-2:i+1],key=[Math.min(a,b),Math.max(a,b)].join();
        const list=edges.get(key)||[];
        list.push(Math.sign(b-a));edges.set(key,list);
      }
      assert.equal([...edges.values()].filter(v=>v.length===1).length,56);
      for(const [key,v] of edges){
        if(v.length===1)assert.ok(key.split(',').map(Number).every(x=>x<28||x>=84&&x<112));
        else {assert.equal(v.length,2);assert.equal(v[0],-v[1])}
      }
      assert.deepEqual(s.panels,base.panels);
      if(s===shared)for(const panel of s.panels.filter(q=>q.family==='upper')){
        const ids=Array.from({length:5},(_,i)=>{
          const p=j.vertex(panel,i);
          return Array.from({length:part.positions.length/3},(_,k)=>k).find(k=>m.len(m.sub(j.vertex(part,k),p))<1e-9);
        });
        for(let i=1;i<ids.length;i++)assert.equal(edges.get(ids.slice(i-1,i+1).sort((a,b)=>a-b).join()).length,2);
      }
    }
  }
});
test('recompute all grouped poses and preserve the standing counterexample',()=>{
  assert.deepEqual(audit.viewer(),data.viewer);
  assert.deepEqual(study.viewer(),result.viewer);
  assert.ok(result.viewer.standing.shared.beyond.total>0);
  assert.equal(result.viewer.standing.shared.drift.nonzero,0);
});
test('aggregate checks by recording and build, archived controls and source fingerprints',()=>{
  for(const report of [data,result])for(const [file,hash] of Object.entries(report.sources)){
    assert.equal(createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',file))).digest('hex'),hash);
  }
  study.verify(result.sampled,data.sampled);
  assert.equal(result.sampled.n,8606);
  assert.equal(result.sampled.shared.midpoint.nonzero,0);
  assert.equal(result.sampled.raw.drift.nonzero,0);
  for(const group of ['byBuild','byClip']){
    const groups=Object.values(data[group]),parts=Object.values(result[group]);
    for(const [key,r] of Object.entries(result[group]))study.verify(r,data[group][key]);
    for(const n of audit.counts)for(const k of j.groups)for(const name of audit.metrics){
      const src=groups.map(g=>g[n][k][name]),target=data.sampled[n][k][name];
      assert.equal(Math.max(...src.map(g=>g.worst)),target.worst);
      assert.equal(src.reduce((acc,g)=>acc+g.changed,0),target.changed);
      if(name==='drift'&&k!=='upperWaist')assert.equal(target.changed,0);
    }
    for(const k of ['base','middle','shared'])for(const name of ['gear','harness','upper','hip','beyond','issues']){
      for(const field of ['added','cleared','total'])
        assert.equal(parts.reduce((n,g)=>n+g[k][name][field],0),result.sampled[k][name][field]);
    }
  }
});
