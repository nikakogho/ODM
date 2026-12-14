'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const view=require('../desk/balance-view');
const previous=Object.fromEntries(['balance','split','reverse','light','middle'].map(name=>
  ['carried-'+name,require('../project/carried-'+name)]));
previous['segment-identity']=require('../project/segment-identity');
const pairs=require('../project/segment-results').pairs,depth=require('../project/segment-depth');
const data={...previous,'segment-results':pairs,'segment-inventory':require('../project/segment-inventory').scenarios,
  'segment-depth':{minimum:depth.minimumMidpointMm,cases:depth.cases}};

test('only paired results with verified values display percentages',()=>{
  for(const kg of [60,110,120]){
    const html=view.limits(data,kg).split('<details>')[0];
    const displayed=Array.from(html.matchAll(/<b>([.\d]+)%<\/b>/g),m=>m[1]);
    const selected=pairs.filter(p=>p.kg===kg&&['met','contact'].includes(p.status));
    assert.deepEqual(displayed,selected.map(p=>(p.minimum[1]*100).toFixed(2)));
    assert.equal(html.includes('Tilt stop'),kg!==60);
    assert.equal(html.includes('Unverified'),kg!==60);
    assert.equal(html.includes('5.67%'),kg===120);
    assert.ok(html.includes('272.8 mm'));
    assert.ok(html.includes(depth.cases.find(p=>p.personKg===kg&&p.assignment==='linked')
      .gaps[11].bestShortfallMm.toFixed(1)+' mm'));
    assert.equal(view.limits(previous,kg),view.chart(previous,kg));
  }
});

test('missing case and invalid paired data do not turn into bars',()=>{
  const html=view.limits({...data,'segment-results':pairs.filter(p=>p.sign!==0)
    .map(p=>p.sign===1?{...p,minimum:[null,.45]}:p)},60).split('<details>')[0];
  assert.equal((html.match(/Unverified/g)||[]).length,4);
  assert.equal((html.match(/class="balance-scale"/g)||[]).length,2);
});
