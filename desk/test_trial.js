const test=require('node:test');
const assert=require('node:assert/strict');
const {start,choose,advance,score,summary,pool,direct,order,layouts}=require('./trial.js');
const grid=require('../project/adjustment.json').comparisons.find(row=>row.levels===9);
const alternatives=['presets','hybrid','linked'];
const pick=(run,pair)=>{
  const {mode}=run.steps[run.answers.length];
  if(mode==='separate'||mode==='hybrid'){
    choose(run,0,pair[0]);choose(run,1,pair[1]);
  }else choose(run,2,pair);
};

test('81 possible targets and the limits of single selectors',()=>{
  const all=layouts(grid);
  assert.equal(new Set(all.separate).size,81);
  for(const target of all.separate){
    for(const mode of ['separate',...alternatives]){
      const run=start(grid,mode==='separate'?'presets':mode,()=>mode==='separate'?0:1-1e-8);
      assert.equal(run.steps[0].mode,mode);
      if(all[mode].includes(target)){
        pick(run,target);
        advance(run,'record');
        assert.equal(run.answers[0],target);
        assert.deepEqual(run.picked,['','']);
      }else assert.throws(()=>pick(run,target));
    }
  }
});

test('same six targets in each of four blocks, reversed layout order in round two',()=>{
  for(const mode of alternatives){
    for(let i=0;i<100;i++){
      let seed=i+1;
      const steps=order(mode,()=>((seed=seed*16807%2147483647)/2147483647));
      assert.equal(steps.length,24);
      assert.notEqual(steps[0].mode,steps[6].mode);
      assert.equal(steps[0].mode,steps[18].mode);
      assert.equal(steps[6].mode,steps[12].mode);
      for(let j=0;j<24;j+=6){
        const block=steps.slice(j,j+6);
        assert.deepEqual(new Set(block.map(t=>t.target)),new Set(pool(mode)));
        assert.ok(block.every(s=>s.mode===block[0].mode&&s.round===1+Math.floor(j/12)));
        assert.notEqual(steps[j-1]?.target,steps[j].target);
      }
    }
  }
});

test('shortcut selects both labels and still permits manual overrides',()=>{
  const run=start(grid,'hybrid',()=>.7);
  assert.throws(()=>advance(run,'record'));
  choose(run,0,'D');
  assert.throws(()=>advance(run,'record'));
  assert.throws(()=>choose(run,2,'I9'));
  for(const d of direct){
    choose(run,2,d);
    assert.equal(run.picked.join(''),d);
  }
  choose(run,1,'9');
  advance(run,'record');
  assert.equal(run.answers[0],'D9');
  assert.deepEqual(run.picked,['','']);
});

test('all shared choices correct and missing targets correctly identified',()=>{
  for(const mode of alternatives){
    const run=start(grid,mode);
    for(const t of run.steps){
      assert.throws(()=>score(run));
      if(!run.options[t.mode].includes(t.target))advance(run,'unavailable');
      else{pick(run,t.target);advance(run,'record')}
      assert.deepEqual(run.picked,['','']);
    }
    for(const result of score(run)){
      assert.equal(result.both,mode==='linked'?3:6);
      assert.equal(result.recognised,result.mode==='linked'?3:0);
      assert.equal(result.lost+result.skipped+result.sameWrong,0);
    }
    assert.throws(()=>advance(run,'skip'));
  }
});

test('skips, false unavailability, wrong returns and consistent errors stay separate',()=>{
  const run=start(grid,'linked');
  for(const t of run.steps){
    if(!run.options.linked.includes(t.target)){advance(run,'skip');continue}
    if(t.target==='C4'&&t.round===2){advance(run,'skip');continue}
    if(t.target==='E6'){advance(run,'unavailable');continue}
    pick(run,t.round===1?t.target:'B1');advance(run,'record');
  }
  for(const r of score(run)){
    assert.deepEqual([r.both,r.shared,r.completed,r.correctFirst,r.lost,r.skipped,r.sameWrong,r.recognised],
                     [0,3,2,1,1,1,1,0]);
  }
});

test('identical accuracy distinguishes shortcuts from manual selections',()=>{
  for(const use of [true,false]){
    const run=start(grid,'hybrid',()=>.7);
    assert.throws(()=>summary(run));
    for(const t of run.steps){
      if(use&&t.mode==='hybrid'&&direct.includes(t.target))choose(run,2,t.target);
      else pick(run,t.target);
      advance(run,'record');
    }
    const [base,hybrid]=score(run);
    assert.equal(base.both,hybrid.both);
    assert.equal(base.marks,24);
    assert.equal(hybrid.marks,use?18:24);
    assert.equal(hybrid.edits,0);
    assert.equal(hybrid.onePress,use?6:0);
    assert.equal(hybrid.used,use?6:0);
    assert.equal(hybrid.opportunities,6);
    assert.doesNotMatch(summary(run),/\b[A-I][1-9]\b/);
  }
});

test('changes, repeated presses and skipped attempts count separately',()=>{
  const run=start(grid,'hybrid',()=>.7);
  for(const pair of ['D5','D5','C5'])choose(run,2,pair);
  choose(run,0,'B');
  for(const t of run.steps)advance(run,'skip');
  const s=score(run)[1];
  assert.deepEqual([s.marks,s.edits,s.used,s.onePress,s.skipped],[4,2,1,0,6]);
});

test('trial code uses a single label read and no answer transport or storage',()=>{
  const code=require('node:fs').readFileSync(require.resolve('./trial.js'),'utf8');
  assert.equal(code.match(/fetch\(/g).length,1);
  assert.ok(code.includes("fetch('/api/labels')"));
  assert.doesNotMatch(code,/localStorage|sessionStorage|indexedDB|sendBeacon|XMLHttpRequest|WebSocket|cookie|postMessage/i);
});
