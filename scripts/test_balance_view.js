'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const view=require('../desk/balance-view');
const data=Object.fromEntries(['balance','split','reverse','light','middle'].map(name=>
  ['carried-'+name,require('../project/carried-'+name)]));

data['segment-identity']=require('../project/segment-identity');

test('nine cells per mass show only the fine run with the requested allocation and direction',()=>{
  for(const kg of [60,110,120]){
    const html=view.chart(data,kg);
    assert.equal((html.match(/class="balance-scale"/g)||[]).length,9);
    assert.doesNotMatch(html,/style=/);
    const widths=Array.from(html.matchAll(/<rect width="([.\d]+)%"/g),m=>m[1]);
    const displayed=Array.from(html.matchAll(/<b>([.\d]+)%<\/b>/g),m=>m[1]);
    let index=0,low=0;
    for(const fraction of [.4,.45,.5])for(const sign of [0,1,-1]){
      const row=view.lookup(data,kg,fraction,sign);
      if(kg!==120||sign!==1||fraction!==.45){
        assert.equal(row.lower,fraction);
        assert.equal(row.sign,sign);
        assert.equal(row.dt_s,.00025);
        assert.equal(row.kg,kg);
      }
      const v=row.support.minimum_share;
      assert.equal(widths[index],(v*200).toFixed(2));
      assert.equal(displayed[index++],(v*100).toFixed(2));
      if(v<.1)low++;
    }
    assert.equal((html.match(/>Low</g)||[]).length,low);
  }
  const middle=view.chart(data,110);
  assert.match(middle,/1 of 9 cases fell below/);
  assert.match(middle,/9.25%/);
  assert.match(middle,/57.82%/);
  assert.match(middle,/91.57 kg/);
  assert.match(view.panel(data),/data-balance="110"/);
  const heavy=view.chart(data,120);
  assert.equal((heavy.match(/>Low</g)||[]).length,2);
  assert.match(heavy,/8.60%/);
  assert.match(heavy,/32.34%/);
  assert.match(heavy,/30.46%/);
});

test('the person mass buttons change the result and preserve radio state',()=>{
  const buttons=['60','110','120'].map(balance=>({dataset:{balance},setAttribute(k,v){this[k]=v}}));
  const chart={};
  view.mount({querySelectorAll:()=>buttons,querySelector:()=>chart},data);
  for(const button of buttons){
    button.onclick();
    for(const b of buttons)assert.equal(b['aria-pressed'],b===button);
    assert.equal(chart.innerHTML,view.chart(data,+button.dataset.balance));
  }
});

test('missing or rejected runs are visible and never replaced by the other direction',()=>{
  const changed=structuredClone(data);
  assert.equal(view.lookup(changed,100,.45,-1),undefined);
  view.lookup(changed,110,.45,1).kg=60;
  assert.equal(view.lookup(changed,110,.45,1),undefined);
  const row=view.lookup(changed,120,.45,-1);
  row.audit.signed_exposure=false;
  assert.match(view.chart(changed,120),/Unverified/);
  assert.doesNotMatch(view.chart(changed,120),/32.34%/);
  const other=view.lookup(changed,60,.45,-1);
  other.execution_completed=false;
  assert.match(view.chart(changed,60),/Unverified/);
  changed['carried-light'].rows=[];
  assert.equal((view.chart(changed,60).match(/Unverified/g)||[]).length,9);
});
