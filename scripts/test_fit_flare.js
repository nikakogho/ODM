const assert=require('node:assert/strict');
const test=require('node:test');
const {variants,sharedAudit,sweep,bands}=require('./fit_flare');
const {audit}=require('./fit_intersections');
const {budget}=require('../work/fit-profile-v1/summary.json');
const base={waistWidth:300,waistDepth:210,hipWidth:390,chestHeight:215,shoulderHeight:370,
            chestWidth:300,chestDepth:265,shoulderWidth:410,waistCircumference:900,backLength:440};
const sample=[base,{...base,hipWidth:360},{...base,hipWidth:275},{...base,chestDepth:380}];

test('shared checks exactly match three independent full drawings',()=>{
  const sort=hits=>hits.slice().sort((a,b)=>(a.part+a.torso).localeCompare(b.part+b.torso));
  for(const row of sample){
    const hits=sharedAudit(row);
    for(const [mode,parts] of Object.entries(variants(row)))
      assert.deepEqual(sort(hits[mode]),sort(audit(parts).contacts));
  }
  assert.ok(sharedAudit(base).straight.some(c=>c.part==='Inner liner'));
});

test('only selected bands change, preserving every original point above the waist',()=>{
  const {straight,fixed,hip}=variants(base);
  assert.equal(bands.size,6);
  for(const [parts,delta] of [[fixed,5],[hip,90*budget.k]]){
    for(let i=0;i<straight.length;i++){
      const original=straight[i],modified=parts[i];
      if(!bands.has(original.name) || original.name==='Upper binding'){
        assert.equal(modified,original);
        continue;
      }
      const p=original.positions,q=modified.positions;
      const ring=3*80;
      for(let j=0;j<p.length;j+=ring){
        const y=p[j+1];
        const target=q.findIndex((_,k)=>k%ring===0 && q[k+1]===y && q[k+2]===p[j+2]);
        assert.ok(target>=0);
        for(let k=0;k<80;k++){
          const a=j+k*3,b=target+k*3;
          assert.equal(q[b+1],p[a+1]);
          assert.equal(q[b+2],p[a+2]);
          const expected=delta*Math.max(0,-y/44)*Math.sin(k/80*2*Math.PI);
          assert.ok(Math.abs(q[b]-p[a]-expected)<1e-10);
        }
      }
    }
  }
  const narrow=variants(sample[2]);
  assert.equal(narrow.hip,narrow.straight);
});

test('distinguishes waist gains, remaining other contacts, reversals and errors',()=>{
  const waist={group:'Waist surround',part:'Inner liner',count:2,crossing:2};
  const shoulder={group:'Shoulder yoke',part:'Left shoulder',count:1,touching:1};
  const run=r=>{
    if(r===sample[0]) return {straight:[waist],fixed:[waist],hip:[]};
    if(r===sample[1]) return {straight:[],fixed:[],hip:[waist]};
    if(r===sample[2]) return {straight:[waist,shoulder],fixed:[shoulder],hip:[shoulder]};
    throw Error('Synthetic failure');
  };
  const result=sweep([...sample,{...base,waistDepth:0},{...base,shoulderHeight:240}],run);
  assert.equal(result.valid,3);
  assert.equal(result.errorCases,1);
  assert.deepEqual(result.invalid,{order:1,dimensions:1});
  assert.deepEqual(result.paired.hipVsStraight.any,{both:1,cleared:1,newContact:1,neither:0});
  assert.deepEqual(result.paired.hipVsStraight.waist,{both:0,cleared:2,newContact:1,neither:0});
  assert.deepEqual(result.paired.hipVsFixed.waist,{both:0,cleared:1,newContact:1,neither:1});
});
