// This page has no storage, telemetry or submission path. Discard responses on exit.
const targets = ['C4','C6','F7','B5','E6','D4'];
const letters = [...'ABCDEFGHI'];
const numbers = [...'123456789'];
const names = {separate:'Separate',hybrid:'With shortcuts',presets:'Presets',linked:'Linked'};
const direct = ['D5','C5','D6'];
const pool = other=>other==='hybrid'?[...direct,'C6','B5','D4']:targets;
const quantity=(n,word,plural=word+'s')=>n+' '+(n===1?word:plural);

function layouts(grid) {
  const toPair=([i,j])=>letters[i]+numbers[j];
  const presetLabels=grid.presets.map(toPair);
  const linkedLabels=grid.linked_path.map(toPair);
  const pairs=letters.flatMap(l=>numbers.map(n=>l+n));
  for(const list of [presetLabels,linkedLabels]){
    if(new Set(list).size!==17 || list.some(v=>!pairs.includes(v)))throw Error('Invalid labels');
  }
  if(targets.some(t=>!presetLabels.includes(t)) || targets.filter(t=>linkedLabels.includes(t)).length!==3)
    throw Error('Recheck the target comparison');
  if(!direct.every(v=>presetLabels.slice(0,3).includes(v)))throw Error('Recheck shortcuts');
  return {separate:pairs,hybrid:pairs,presets:presetLabels,linked:linkedLabels};
}

function order(other, random=Math.random){
  if(!['linked','presets','hybrid'].includes(other))throw Error('Unknown comparison');
  const modes=random()<.5?['separate',other]:[other,'separate'];
  const trials=[];
  for(const [block,mode] of [...modes,...modes.reverse()].entries()){
    const items=[...pool(other)];
    for(let i=items.length-1;i>0;i--){
      const j=Math.floor(random()*(i+1));
      [items[i],items[j]]=[items[j],items[i]];
    }
    if(items[0]===trials.at(-1)?.target)items.push(items.shift());
    items.forEach(target=>trials.push({round:1+Math.floor(block/2),mode,target}));
  }
  return trials;
}

function start(grid,other,random){
  const steps=order(other,random);
  return {options:layouts(grid),other,steps,answers:[],picked:['',''],
    counts:steps.map(()=>({marks:0,edits:0,shortcuts:0}))};
}

function choose(run,axis,value){
  const step=run.steps[run.answers.length];
  if(!step)throw Error('Trial complete');
  const before=run.picked.slice();
  if(step.mode==='hybrid'&&axis===2){
    if(!direct.includes(value))throw Error('Invalid shortcut');
    run.picked=[...value];
  }else if(step.mode==='separate'||step.mode==='hybrid'){
    if(![letters,numbers][axis]?.includes(value))throw Error('Invalid mark');
    run.picked[axis]=value;
  }else{
    if(!run.options[step.mode].includes(value))throw Error('Invalid pair');
    run.picked=[...value];
  }
  const c=run.counts[run.answers.length];
  c.marks++;
  if(step.mode==='hybrid'&&axis===2)c.shortcuts++;
  if(before.some((v,i)=>v&&v!==run.picked[i]))c.edits++;
}

function advance(run,action){
  const step=run.steps[run.answers.length];
  if(!step)throw Error('Trial complete');
  const answer=action==='record'?run.picked.join(''):action;
  if(!['unavailable','skip'].includes(answer)&&!run.options[step.mode].includes(answer))
    throw Error('Incomplete selection');
  run.answers.push(answer);
  run.picked=['',''];
}

function score(run){
  if(run.answers.length!==run.steps.length)throw Error('Finish both rounds first');
  const shared=pool(run.other).filter(t=>run.options[run.other].includes(t));
  return ['separate',run.other].map(mode=>{
    const rows=pool(run.other).map(target=>{
      const [first,second]=run.steps.flatMap((s,i)=>s.mode===mode&&s.target===target?[run.answers[i]]:[]);
      const present=run.options[mode].includes(target);
      const comparable=shared.includes(target);
      const skipped=first==='skip'||second==='skip';
      return {target,first,second,present,comparable,skipped};
    });
    const eligible=rows.filter(r=>r.comparable);
    const completed=eligible.filter(r=>!r.skipped);
    const firstCorrect=completed.filter(r=>r.first===r.target);
    const missing=rows.filter(r=>!r.present);
    const actions=run.steps.flatMap((step,i)=>step.mode===mode&&shared.includes(step.target)?
      [{...run.counts[i],target:step.target,answer:run.answers[i]}]:[]);
    const onePress=actions.filter(a=>a.shortcuts===1&&a.marks===1&&a.answer===a.target).length;
    return {mode,rows,shared:eligible.length,completed:completed.length,
      marks:actions.reduce((n,a)=>n+a.marks,0),edits:actions.reduce((n,a)=>n+a.edits,0),
      used:actions.filter(a=>a.shortcuts).length,onePress,
      opportunities:actions.filter(a=>direct.includes(a.target)).length,
      both:firstCorrect.filter(r=>r.second===r.target).length,
      correctFirst:firstCorrect.length,lost:firstCorrect.filter(r=>r.second!==r.target).length,
      sameWrong:completed.filter(r=>r.first===r.second&&r.first!==r.target).length,
      skipped:eligible.length-completed.length,missing:missing.length,
      recognised:missing.filter(r=>r.first==='unavailable'&&r.second==='unavailable').length};
  });
}

function summary(run){
  const text=score(run).map(s=>`${names[s.mode]} ${s.both}/${s.shared} twice, ${s.skipped} incomplete, ${s.correctFirst?'missed returns '+s.lost+'/'+s.correctFirst:'no correct starts on completed pairs'}, ${quantity(s.marks,'press','presses')}, ${quantity(s.edits,'change')}`+
    (s.mode==='hybrid'?`, shortcut used on ${quantity(s.used,'attempt')}, ${s.onePress}/${s.opportunities} exact one-press hits`:'')+
    (s.missing?`, ${s.recognised}/${s.missing} missing pairs recognised twice`:''));
  return `ODM labels v1 · ${names[run.steps[0].mode]} first · ${text.join(' · ')}`;
}
if(typeof module!=='undefined')module.exports={targets,direct,pool,layouts,order,start,choose,advance,score,summary};
else launch();

async function launch(){
  const main=document.querySelector('main');
  const get=s=>main.querySelector(s);
  let grid,run;
  try{
    const response=await fetch('/api/labels');
    if(!response.ok)throw Error();
    grid=await response.json();
    layouts(grid);
  }catch{
    main.innerHTML='<h1>Labels unavailable</h1><p>Reopen the local desk and check the nine-level study.</p>';
    return;
  }
  function intro(){
    run=null;
    main.innerHTML=`<div class="trial-intro">
      <div class="eyebrow">Interface study · 24 attempts</div>
      <h1>Can you return to the same setting?</h1>
      <p>Match six letter and number pairs twice on two layouts. You’ll see the target throughout. Earlier answers and scores stay hidden until the end.</p>
      <fieldset><legend>Compare separate controls with</legend>
      <label><input type="radio" name="compare" value="hybrid" checked><span><b>Shortcuts</b>Three optional pairs</span></label>
      <label><input type="radio" name="compare" value="presets"><span><b>Presets</b>17 common pairs</span></label>
      <label><input type="radio" name="compare" value="linked"><span><b>Linked</b>17 stops on one scale</span></label></fieldset>
      <p>If you can’t make a pair, choose <b>Not available</b>. Use <b>Skip</b> to leave an attempt unanswered.</p>
      <button class="primary" id="start">Start trial →</button>
      <p class="fine">Abstract labels only. No body measurements. Answers and button counts stay in this tab and disappear when you leave or reload.</p>
    </div>`;
    get('#start').onclick=()=>{run=start(grid,get('input:checked').value);draw()};
  }
  function draw(){
    const i=run.answers.length;
    if(i===run.steps.length)return finish();
    const {mode,target,round}=run.steps[i];
    const group=(label,items,index)=>`<div role="group" aria-label="${label}" class="strip">
      <div>${label}</div><div class="marks">${items.map(v=>`<button data-axis="${index}" data-mark="${v}" aria-pressed="false">${v}</button>`).join('')}</div></div>`;
    main.innerHTML=`<div class="trial-header">
      <div class="line"><span>Round ${round} of 2 · ${names[mode]}</span><span>${i+1} / ${run.steps.length}</span></div>
      <progress max="${run.steps.length}" value="${i}" aria-label="Completed attempts"></progress>
      <div class="trial-pair"><h1 tabindex="-1">Target<strong>${target}</strong></h1><span aria-hidden="true">→</span>
        <div>Your setting<strong aria-live="polite" id="choice">··</strong></div></div>
    </div>
    <section class="trial-panel">
      ${mode==='hybrid'?group('Optional shortcuts',direct,2):''}
      ${mode==='separate'||mode==='hybrid'?group('Waist label',letters,0)+group('Back length label',numbers,1):group(names[mode]+' pairs',run.options[mode],2)}
      <div class="trial-actions"><button id="skip">Skip</button><button id="unavailable">Not available</button>
        <button id="record" disabled class="primary">${i===run.steps.length-1?'Finish':'Record'} →</button></div>
    </section>`;
    get('h1').focus({preventScroll:true});
    main.querySelectorAll('[data-mark]').forEach(btn=>btn.onclick=()=>{
      choose(run,+btn.dataset.axis,btn.dataset.mark);
      const selected=run.picked.map(v=>v||'·').join('');
      get('#choice').textContent=selected;
      get('#record').disabled=run.picked.includes('');
      main.querySelectorAll('[data-mark]').forEach(el=>{
        const active=+(el.dataset.axis)===2?selected:run.picked[+el.dataset.axis];
        el.setAttribute('aria-pressed',el.dataset.mark===active);
      });
    });
    for(const action of ['skip','unavailable','record']){
      get('#'+action).onclick=e=>{if(e.detail>1)return;advance(run,action);draw()};
    }
  }
  function finish(){
    const summaries=score(run);
    main.innerHTML=`<div class="trial-intro">
      <div class="eyebrow">Two rounds complete</div><h1 tabindex="-1">Settings you repeated</h1>
      <p>Only targets available on both layouts count here. A skipped round leaves a target incomplete.</p>
      <div class="score-grid">${summaries.map(s=>`<section><b>${names[s.mode]}</b>
        <strong>${s.both} / ${s.shared}</strong>exact in both rounds
        <p>${s.skipped} incomplete · ${quantity(s.sameWrong,'repeated error')}<br>
        ${quantity(s.lost,'missed return')} after ${quantity(s.correctFirst,'correct start')} on completed pairs</p>
        <p>${quantity(s.marks,'label press','label presses')} · ${quantity(s.edits,'change')}</p>
        ${s.mode==='hybrid'?`<p>Shortcut used on ${quantity(s.used,'attempt')}. ${s.onePress} of ${s.opportunities} shortcut targets matched in one press.</p>`:''}
        ${s.missing?`<p>${s.recognised} of ${s.missing} unavailable targets identified both times</p>`:''}
      </section>`).join('')}</div>
      <label>Session summary<textarea readonly rows="4" id="trial-summary">${summary(run)}</textarea></label>
      <details><summary>Review each attempt</summary>
      ${summaries.map(s=>`<table><caption>${names[s.mode]}</caption><thead><tr><th>Target</th><th>First</th><th>Second</th></tr></thead>
        <tbody>${s.rows.map(r=>`<tr><th>${r.target}${r.comparable?'':r.present?' †':' ‡'}</th><td>${r.first}</td><td>${r.second}</td></tr>`).join('')}</tbody></table>`).join('')}
      ${run.other==='linked'?'<p>† Available only on this layout. ‡ Absent from this layout. Both are outside the comparison.</p>':''}</details>
      <p class="fine">This session tests label selection only. It cannot establish physical fit or ease of use when worn.</p>
      <button id="clear" class="primary">Clear results</button>
    </div>`;
    get('h1').focus({preventScroll:true});
    get('#trial-summary').onclick=e=>e.target.select();
    get('#clear').onclick=intro;
  }
  window.addEventListener('pagehide',intro);
  intro();
}
