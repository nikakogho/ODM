'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const view=require('../desk/balance-view');
const starts=require('../project/spatial-start').rows;
const sweep=require('../project/spatial-sweep').rows.map(r=>({...r,mm:-r.uniformBodyShiftMm[2]}));
const data={
  'spatial-start':starts,'spatial-sweep':sweep,
  'carried-balance':{rows:[]},'carried-split':{rows:[]}
};
test('the start panel compares the same person and both origins at each mass',()=>{
  for(const kg of [60,110,120]){
    const html=view.start(data,kg);
    assert.equal((html.match(/Still moving/g)||[]).length,2);
    assert.equal((html.match(/Settled/g)||[]).length,1);
    const shifts=Array.from(html.matchAll(/<td>([.\d]+) cm/g),m=>m[1]);
    assert.deepEqual(shifts,['0.0',...sweep.filter(r=>r.kg===kg).map(r=>(r.mm/10).toFixed(1))]);
    assert.match(html,/original wall contact restored/);
  }
});
test('a missing step cannot borrow a result from the original wall model',()=>{
  const html=view.start({...data,'spatial-start':starts.filter(r=>!(r.mode==='fixedGeometry'&&r.origin==='hip'&&r.dt===.001))},120);
  assert.match(html,/Unverified/);
  assert.doesNotMatch(html,/Both rear positions failed/);
});
