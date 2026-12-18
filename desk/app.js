const $ = s => document.querySelector(s);
const main = $('main'), modal = $('dialog');
const esc = v => String(v).replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money = v => v == null ? 'Unknown' : v.toLocaleString('en-US',{style:'currency',currency:'USD',minimumFractionDigits: v%1?2:0});
const date = d => new Date(d+'T12:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const paths = {
  Overview:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  Work:'M9 5h12M9 12h12M9 19h12M2 4l2 2 2-3M2 11l2 2 2-3M2 18l2 2 2-3',
  Evidence:'M5 3v18h16M9 16l4-5 3 2 5-7',
  Budget:'M3 7v12a2 2 0 0 0 2 2h16V7H5a2 2 0 0 1 0-4h13v4M21 11h-6v6h6',
  Team:'M15 20v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M12 7a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0M16 4q6 3 0 6M17 13q5 1 5 7',
  history:'M3 4v6h6M3 10a9 9 0 1 1 2 8M12 7v6l3 2',
  right:'M9 5l7 7-7 7',arrow:'M4 12h16M13 5l7 7-7 7', out:'M6 18 18 6M7 6h11v11',
  plus:'M5 12h14M12 5v14',close:'M5 5l14 14M19 5 5 19',
  check:'M5 12l4 4L19 6',info:'M12 11v6M12 7v.2M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
  calendar:'M3 6h18v15H3zM7 3v6M17 3v6M3 11h18',
  Fit:'M2 7h20v10H2zM6 7v5M10 7v3M14 7v5M18 7v3',
  file:'M5 2h9l5 5v15H5zM14 2v6h5M9 12h6M9 16h5'
};
const icon = name => `<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="${paths[name]}"/></svg>`;
const pages = ['Overview','Work','Fit','Evidence','Budget','Team'];
const short = ['PL','FD','EV','CS','MO','SI'];
const avatar = i=>`<span class="avatar a${i}">${short[i]}</span>`;
const link = (url, label) => `<a class="link" href="${esc(url)}" target="_blank" rel="noopener">${esc(label)} ${icon('out')}</a>`;
const source = (file,label='Read source')=>link('/docs/'+file,label);
const state = s=>`<span class="tag ${s}">${s}</span>`;
const button = `<button class="primary" data-new>${icon('plus')} New task</button>`;
let data,b,c,f,page,filter='All',owner='All',split='waistbacklength',toastTimer;
const sorted = () => [...b.tasks].sort((a,z)=>data.states.indexOf(a.state)-data.states.indexOf(z.state));
function rows(tasks) {
  return tasks.map(t=>`<button class="task" data-id="${t.id}"><span class="tt">${esc(t.title)}${t.ask?' <small>Decision needed</small>':''}</span>
    <span class="owner">${avatar(t.owner)}${esc(b.roles[t.owner].name)}</span>${state(t.state)}${icon('right')}</button>`).join('') || '<p class="inset">No tasks here.</p>';
}
function activity(list) {
  return `<div class="timeline">${list.map(e=>`<button data-id="${e.id}"><time>${date(e.date)}</time>${esc(e.text)}</button>`).join('')}</div>`;
}
function spend(){
  const {preferredTotal,stretchTotal}=data['budget-preferences'];
  const plan=data.priceComparison;
  const total=plan.base;
  const extra=total-c.paid;
  return `<div class="spend"><div class="line"><h2>Budget</h2><a href="#budget" aria-label="Open budget">${icon('out')}</a></div>
    <div class="amount">${money(c.paid)} <span>spent</span></div>
    <progress max="${preferredTotal}" value="${c.paid}" aria-label="Spent compared with preferred total"></progress>
    <div class="line fine"><span>Preferred total</span><b>${money(preferredTotal)} USD</b></div>
    <div class="line fine"><span>Stretch for planning</span><b>About ${money(stretchTotal)}</b></div>
    <div class="basket-note"><b>Earlier price comparison &middot; two harness sizes</b>
      <div class="line fine"><span>Additional priced items</span><b>${money(extra)}</b></div>
      <div class="line fine"><span>Including past spending</span><b>${money(total)}</b></div>
      <p>With the 5 Ah battery estimate, ${money(stretchTotal-total)} remains before the stretch figure. Several costs are still missing.</p>
      <p>With a 9 Ah battery, the lowest of the two subtotals is <strong>${money(plan.larger)}</strong>. Neither 9 Ah example fits the earlier battery space. R2 has no validated power model.</p>
      ${source('nine-trim-cost.md','Compare batteries')} ${source('nine-package-room.md','What the estimate covers')}
    </div></div>`;
}
function surveyChart(grid){
  const rows=data['current-survey'][grid],all=rows.either,n=x=>x.toLocaleString('en-GB');
  return `<p><strong>${n(all.current.harness)} of ${n(all.n)} builds</strong> had a harness issue standing or raising the right knee. The earlier design flagged ${n(all.lower.harness)} builds. The revision added ${all.harness.added} and cleared ${all.harness.cleared}.</p>
    <table><thead><tr><th>Wearer kg</th><th>Flagged builds</th><th>Share</th></tr></thead>
    <tbody>${rows.byMass.map(v=>{
      const k=v.current.harness,pct=100*k/v.n;
      return `<tr><th scope="row">${v.minKg}–${v.maxKgInclusive}</th>
       <td><div class="survey-bar"><svg aria-hidden="true" viewBox="0 0 100 8" preserveAspectRatio="none"><rect width="${pct}" height="8"/></svg>${n(k)} / ${n(v.n)}</div></td><td>${pct.toFixed(1)}%</td></tr>`;
    }).join('')}</tbody></table>
    <p>Shoulder strips crossed the model’s head or neck on more builds. The thigh bands crossed each other on ${n(all.issues.opposite.total)} builds. The counts overlap.</p>
    <p>These are two simulated poses per survey record. The model uses body dimensions. Weight groups are for comparison only. Real fit remains unverified. ${source('current-survey.md','Study')}</p>`;
}
function joinResult(key){
  const group=data['chest-rim'][key],fmt=v=>v.toLocaleString('en-GB');
  function drawing(id,label){
    const earlier=id==='original',y=earlier?28:43,v=group[id];
    return `<div><strong>${label}</strong>
      <svg viewBox="0 0 170 118" aria-hidden="true">
        <path fill="#dbe4e9" d="M20 4Q48 11 60 3H110Q122 11 150 4L137 42Q128 71 131 115H39Q42 71 33 42Z"/>
        <rect x="27" y="17" width="116" height="26" rx="4" fill="#224460"/>
        <path fill="#208678" d="M44 ${y}h24l4 ${94-y}H52ZM126 ${y}h-24l-4 ${94-y}h20Z"/>
        <path d="M44 ${y}h24M102 ${y}h24" stroke="${earlier?'#ffac70':'#8ff0db'}" stroke-width="4"/>
        <rect x="34" y="94" width="102" height="20" rx="4" fill="#224460"/>
      </svg>
      <span>Chest crossings</span><b>${fmt(v.crossing)}</b>
      <span>Worst length error</span><b>${v.edge.toFixed(1)}%</b></div>`;
  }
  return `<div class="join-pair">${drawing('original','Overlap')}${drawing('direct','Edge to edge')}</div>
    <p class="fine">Front view, simplified. Counts cover all four upper panels in ${fmt(group.n)} drawings. We count each drawing once when a panel cuts through the chest band beyond the last row of triangles. Changing only how we draw the curved band gives ${fmt(group.remesh.crossing)}.</p>
    <p>${key==='step'?`The new panels also cut through the waist belt on <strong>${group.direct.hits} models</strong>, up from ${group.original.hits}. One model has crossings at both ends.`:key==='standing'?'Both use standing as the starting length. The chest band still crosses the arms on '+fmt(group.direct.chest)+' models.':'The recordings cover 13 example builds and 662 moments from one climber. In every drawing, the largest percentage change in a small section was higher with the new join.'}</p>`;
}
function joinPanel(){
  return `<section class="card wide inset" id="chestjoin">
    <div class="line"><h2>Where should the panels meet the chest band?</h2>${source('chest-rim.md','Study')}</div>
    <p>We shortened the green panels to meet the bottom of the blue band. They crossed it less often, but smaller sections changed length more as the torso bent.</p>
    <div class="filters" role="group" aria-label="Compare poses">
      <button data-join-case="step" aria-pressed="true">Right step</button>
      <button data-join-case="standing" aria-pressed="false">Standing</button>
      <button data-join-case="recorded" aria-pressed="false">Climbs</button>
    </div>
    <div class="join-result" aria-live="polite">${joinResult('step')}</div>
    <p class="fine">Error compares each small section with its own standing length. These drawings cannot establish physical fit or load capacity.</p>
    <a class="link" href="#sharing">How sharing length works ${icon('arrow')}</a>
  </section>`;
}
function shareResult(key){
  const group=data['share-grid'][key];
  const freq=v=>v.toLocaleString('en-GB');
  const labels={fixed:'Fixed',partial:'Half change',diagonal:'Full change'};
  const max=Math.max(...Object.keys(labels).map(k=>group[k].edge.worst));
  return `<div class="length-bars">${Object.entries(labels).map(([id,label])=>{
    const score=group[id].edge.worst;
    return `<div><span>${label}</span><svg viewBox="0 0 100 10" aria-hidden="true" preserveAspectRatio="none"><rect width="${100*score/max}" height="10" fill="${id==='partial'?'#206054':'#688298'}"/></svg><b>${score.toFixed(1)}%</b></div>`;
  }).join('')}</div>
  <p>With half the change, errors fell for both whole panels and small sections in <b>${group.partial.bothBetter===group.n?'all '+freq(group.n):freq(group.partial.bothBetter)+' of '+freq(group.n)}</b> drawings. ${key==='survey'?'These combine 5,428 builds with 16 typical poses.':'These combine 13 example builds with 662 moments from two climbs by one performer.'}</p>`;
}
function sharePanel(){
  const n=data['share-exception'].byModel.shoulders.both;
  return `<section class="card wide inset" id="sharing">
    <div class="line"><h2>Can the front and back share length?</h2>${source('panel-share.md','Study')}</div>
    <p>As the model bends, we let the front left panel give up length to the back right, or the reverse. The other two panels form a second pair. We estimated the change from the panel ends, then compared using none, half or all of it.</p>
    <div class="filters" role="group" aria-label="Motion samples">
      <button data-share="survey" aria-pressed="true">Typical poses</button>
      <button data-share="recorded" aria-pressed="false">Recorded climbs</button>
    </div>
    <h3>Worst length error in a small section of an upper panel</h3>
    <p class="fine">Lower is better. A 100% error can mean a section is twice its target length.</p>
    <div class="share-counts" aria-live="polite">${shareResult('survey')}</div>
    <p class="mass-note warn">In one recorded turn, the half change made at least one error worse on ${n.toLocaleString('en-GB')} of 5,428 models. Using chest markers instead of shoulders changed that count to ${data['share-exception'].byModel.chest.both}.</p>
    <p>We then required all five paths on each panel to agree on which side shortened. That avoided every increase in this turn by leaving both pairs unchanged on ${data['panel-opposition'].toLocaleString('en-GB')} models and limiting the change on the other ten. ${source('panel-opposition.md','Results')}</p>
    <p class="fine">Only the target lengths in the simulation changed. No physical mechanism has been tested.</p>
    <a class="link" href="#sizes">Compare sizes chosen while standing ${icon('arrow')}</a>
  </section>`;
}
function sizeResult(key){
  const row=data['path-clips'][key==='both'?'combined':key];
  const fmt=v=>v.toLocaleString('en-GB');
  return `<p><b>${fmt(row.n)}</b> models improved on both checks while standing. With the setting fixed, ${fmt(row.library)} still improved when we compared the worst errors across 16 typical poses. Here’s what happened when we checked each recorded climb separately.</p>
    <div class="size-results">
      <div><b>${fmt(row.recorded)}</b>Improved in both climbs</div>
      <div><b>${fmt(row.loss)}</b>Worse on at least one check</div>
    </div>
    <svg role="img" aria-label="Results during motion" viewBox="0 0 100 3" preserveAspectRatio="none">
      <rect width="100" height="3" fill="#b34818"/>
      <rect width="${100*row.recorded/row.n}" height="3" fill="#206054"/>
    </svg>
    <p class="fine">With just a quarter of the size change, ${fmt(row.quarter)} models improved on both checks in both climbs.</p>`;
}
function sizePanel(){
  return `<section class="card wide inset" id="sizes">
    <div class="line"><h2>Does a better standing size help in motion?</h2>${source('path-clips.md','Recorded climbs')}</div>
    <p>We tested two extra sizes on 5,428 virtual builds. The upper panels change length more than the hip panels. We switched only when the new size matched both the overall panel lengths and the smaller sections more closely.</p>
    <div class="filters" role="group" aria-label="Show models by new setting">
      <button data-size-case="both" aria-pressed="true">All changes</button>
      <button data-size-case="shorter" aria-pressed="false">Shorter</button>
      <button data-size-case="longer" aria-pressed="false">Longer</button>
    </div>
    <div class="size-counts" aria-live="polite">${sizeResult('both')}</div>
    <p class="mass-note">Both recordings show the same climber. These results measure length errors in the drawing. Physical fit remains unknown.</p>
    <a class="link" href="#sizing">See how a panel changes length ${icon('arrow')}</a>
  </section>`;
}
function landingRun(key){
  return String(key).startsWith('base-')?data['landing-check'][key.slice(5)]:data['stance-return'][key];
}
function landingRows(key){
  return landingRun(key).trace;
}
function climbReading(kg,i){
  const rows=landingRows(kg),r=rows[i],x=100*r.s/24;
  const plot=(label,read,colour,scale,labels,short)=>{
    const y=p=>Math.min(100,100-100*read(p)/scale);
    return `<strong class="landing-label">${label}</strong>
      <div class="height-plot${short?' load-plot':''}">
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          <rect width="12.5" height="100" fill="#e1e9ef"/>
          <rect x="83.333" width="16.667" height="100" fill="#e1e9ef"/>
          ${labels.map(([v])=>`<path d="M0 ${100-100*v/scale}H100" stroke="#9cb1bd" stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>`).join('')}
          <polyline points="${rows.map(p=>`${p.s*100/24},${y(p)}`).join(' ')}" stroke="${colour}" stroke-width="3" vector-effect="non-scaling-stroke" fill="none"/>
          <path d="M${x} 0V100" stroke="#172e44" stroke-width="1.5" vector-effect="non-scaling-stroke"/>
          <path d="M${x} ${y(r)}h.001" stroke="white" stroke-width="13" stroke-linecap="round" vector-effect="non-scaling-stroke"/>
          <path class="climb-marker" d="M${x} ${y(r)}h.001" stroke="${colour}" stroke-width="9" stroke-linecap="round" vector-effect="non-scaling-stroke"/>
        </svg>
        ${labels.map(([,label])=>`<span>${label}</span>`).join('')}
      </div>`;
  };
  return `<div class="climb-reading"><span>Body rise <strong>${Math.abs(r.riseMm)<.5?'0.0':(r.riseMm/10).toFixed(1)} cm</strong></span>
    <span>Feet above floor <strong>${(Math.max(0,r.gapMm)/10).toFixed(1)} cm</strong></span>
    <span>Floor force <strong>${Math.max(r.loadN,0).toFixed(0)} N</strong></span></div>
    ${plot('Body rise',p=>p.riseMm,'#167568',540,[[500,'50 cm'],[250,'25 cm'],[0,'0 cm']],false)}
    ${plot('Floor force compared with the start',p=>100*p.loadN/rows[0].loadN,'#ae6024',120,[[100,'100%'],[0,'0%']],true)}
    <div class="timed-row"><span>0 s</span><span>12 s</span><span>24 s</span></div>`;
}
function landingNote(kg){
  const run=landingRun(kg),first=run.trace[0],end=run.trace.at(-1);
  if(!run.stop && run.end===24 && run.pause?.count===4001){
    const p=run.pause,one=data['stance-return'][run.kg].pause;
    const comparison=run.method==='second'?` One reading gave a ${one.maxLoadErrorN.toFixed(1)} N difference.`:
      run.method==='hindsight'?' This uses a previous landing position.':'';
    const lost=run.airMs>0?` The feet briefly lost contact earlier (${run.airMs.toFixed(0)} ms).`:'';
    return `<strong>Finished 24 s.</strong> During the last second, floor force differed from the start by up to ${p.maxLoadErrorN.toFixed(1)} N.${comparison} Each line carried ${p.minPullN.toFixed(1)}–${p.maxPullN.toFixed(1)} N (start 40 N).${lost} The model still pressed on the wall with ${run.wallN.toFixed(0)} N.`;
  }
  return `The floor carried <strong>${first.loadN.toFixed(0)} N</strong> at the start and <strong>${end.loadN.toFixed(0)} N</strong> at the last sample. ${run.stop?'The run stopped at '+run.end.toFixed(2)+' s when line tension fell below the model minimum. The last pause was never reached.':'The motors stayed active throughout.'}`;
}
function pickupStudy(){
  const {trips,...methods}=data.pickup;
  const names={shared:'Pause midway',smooth:'One motion',pause:'Pause first'};
  const range=(rows,k,n)=>[Math.min,Math.max].map(fn=>fn(...rows.map(r=>r[k])).toFixed(n)).join('–');
  const results=[120,60].map(kg=>`<table><thead><tr><th>${kg} kg</th><th>Feet unload</th><th>Battery</th></tr></thead>
    <tbody>${Object.entries(methods).map(([key,runs])=>{
      const rows=runs.filter(r=>r.kg===kg);
      return `<tr><th scope="row">${names[key]}</th><td>${range(rows,'release',2)} s</td><td>${range(rows,'packJ',0)} J</td></tr>`;
    }).join('')}</tbody></table>`).join('');
  return `<details id="pickup-study" class="source-list system-screen"><summary>Compare three ways to start the climb</summary>
    <p>Each model starts balanced with tension in the lines. All three motions take in the same amount of line. These ranges cover the first three seconds on three drawings at two time steps.</p>
    ${results}
    <p>One motion brought the release times closer together but drew more energy. We kept the original pause midway for the full trip to isolate the effect of changing the starting request.</p>
    <h3>What changed at landing?</h3>
    <p>Floor impulse adds up the force on the feet over the first 50 ms of contact. The table compares one shared setting, a setting by wearer mass and a setting for each drawing. Values are in N·s on the finer time step.</p>
    <table><thead><tr><th>Drawing</th><th>Shared</th><th>Mass</th><th>Individual</th></tr></thead>
    <tbody>${trips.map(r=>`<tr><th scope="row">${r.kg} kg · ${r.profile==='short'?'Shorter':'Taller'}</th><td>${r.impulseNs.toFixed(2)}</td><td>${r.massNs.toFixed(2)}</td><td>${r.individualNs.toFixed(2)}</td></tr>`).join('')}</tbody></table>
    <p>The mass setting lowered impulse at 120 kg and raised it at 60 kg. All cases still assume a balanced start with taut lines.</p>
    ${source('mass-trip.md','Compare all three returns')}
    ${source('shared-pickup.md','How we tested one starting request')}
  </details>`;
}
function shapeResults(){
  const names={short:'Shorter',middle:'Middle',tall:'Taller'};
  const profiles=Object.keys(names);
  const rows=[...data['shape-climb']].sort((a,b)=>b.kg-a.kg||profiles.indexOf(a.profile)-profiles.indexOf(b.profile));
  const table=(a,b,values)=>`<table><thead><tr><th>Drawing</th><th>${a}</th><th>${b}</th></tr></thead>
    <tbody>${rows.map(r=>`<tr><th scope="row">${r.kg} kg · ${names[r.profile]}</th>${values(r).map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  const error=r=>r.errorN===null?'Ended at '+r.end.toFixed(2)+' s':r.errorN.toFixed(1)+' N';
  return `<details id="shape-study" class="source-list system-screen"><summary>Compare the individually adjusted trips</summary>
    <p>How close did the feet get to their starting load? The first table shows the largest difference over the final second. Smaller is closer.</p>
    ${table('One reading','Two readings',r=>[error(r.one),error(r.two)])}
    <p>The second reading helped most at 120 kg. On the shorter 60 kg drawing it added less than 0.09 N of error. All six still pressed against the wall.</p>
    ${source('stance-return.md','Landing and wall contact')}
    <p>The feet and starting lengths vary. The frame, body inertia at each mass and 30 kg of equipment stay the same.</p>
    ${table('Feet unload','Body rise',r=>[r.release.toFixed(3)+' s',r.riseMm.toFixed(1)+' mm'])}
    <p>The shorter 60 kg model lost floor force early. At the first pause the gap was only 0.02 mm. All six reached 5 mm of clearance in the same recorded frame.</p>
    ${source('continuous-climb.md','Compare the ascent results')}
  </details>`;
}
function climbSequence(){
  const key='second-120',end=landingRows(key).length-1;
  return `<section id="sequence-study">
    <h3>Replay the individually adjusted climb</h3>
    <p>The middle drawing carries 30 kg of assumed gear. Both lines start taut and the motors stay active. Shading marks lift-off and landing.</p>
    <label>Return method and wearer<select id="sequence-mass">
      <optgroup label="Read length and tension at 22 and 22.8 s">${[60,90,120].map(v=>`<option value="second-${v}" ${v===120?'selected':''}>Two readings · ${v} kg</option>`).join('')}</optgroup>
      <optgroup label="Read length and tension at 22 s">${[60,90,120].map(v=>`<option value="${v}">One reading · ${v} kg</option>`).join('')}</optgroup>
      <optgroup label="Use the earlier landing position"><option value="hindsight">Hindsight · 90 kg</option><option value="hindsight120">Hindsight · 120 kg</option></optgroup>
      <optgroup label="Reverse the climb">${[60,90,120].map(v=>`<option value="base-${v}">Original · ${v} kg</option>`).join('')}</optgroup>
    </select></label>
    <p id="landing-note" aria-live="polite">${landingNote(key)}</p>
    <div id="sequence-result">${climbReading(key,end)}</div>
    <label for="sequence-index">Elapsed time <output id="sequence-time">24.00 s</output></label>
    <input id="sequence-index" type="range" min="0" max="${end}" value="${end}" aria-valuetext="24.00 seconds">
    <div class="sequence-jumps">${[[0,'Start'],[30,'Feet clear'],[120,'Top'],[-1,'Last sample']].map(([i,n])=>`<button data-moment="${i}" aria-pressed="${i===-1}">${n}</button>`).join('')}</div>
    ${source('stance-return.md','Return results and drive costs')}
    ${source('floor-return.md','Why the original stopped')}
    ${source('continuous-climb.md','Check the ascent')}
  </section>`;
}
function updateSequence(i){
  const kg=$('#sequence-mass').value,rows=landingRows(kg),last=rows.length-1;
  i=i<0?last:Math.min(i,last);
  const time=rows[i].s.toFixed(i===last?2:1),slider=$('#sequence-index');
  slider.max=last;
  slider.value=i;
  slider.setAttribute('aria-valuetext',time+' seconds');
  $('#sequence-time').textContent=time+' s';
  $('#landing-note').innerHTML=landingNote(kg);
  $('#sequence-result').innerHTML=climbReading(kg,i);
  for(const button of document.querySelectorAll('[data-moment]')){
    const moment=Number(button.dataset.moment);
    button.setAttribute('aria-pressed',String((moment<0?last:moment)===i));
  }
}
function timedResult(kg,index){
  const drive=data['drive-transfer'][kg];
  const rows=drive?drive.trace:data['timed-floor'][kg];
  const r=rows[index];
  const bar=(name,field,scale,colour,unit)=>{
    const points=rows.map((d,i)=>`${i},${Math.max(.5,31-d[field]*30/scale)}`).join(' ');
    return `<div class="timed-row"><span>${name}</span><b>${Math.max(0,r[field]).toFixed(1)} ${unit}</b></div>
      <svg viewBox="-2 -1 124 34" preserveAspectRatio="none" aria-hidden="true">
        <rect x="40" width="20" height="31" fill="#dce6ed"/>
        <path d="M0 31H120" stroke="#b0c3cf" stroke-width=".4"/>
        <polyline points="${points}" stroke="${colour}" fill="none" stroke-width="1"/>
        <path d="M${index} 0V32" stroke="#102c44" stroke-width=".55"/>
        <circle cx="${index}" cy="${Math.max(.5,31-r[field]*30/scale)}" r="1.65" fill="${colour}"/>
      </svg>`;
  };
  const method=drive?(drive.peakMm===null?'The model follows the requested line length exactly.':`The largest difference between requested and actual line length is <strong>${drive.peakMm.toFixed(2)} mm</strong>.`):'The model starts with no tension and sets line length directly.';
  return `<p>${drive?'90 kg wearer. Both lines start under tension. ':''}${method}</p><p>At the end of the shaded pause, the floor still carries <strong>${rows[60].loadN.toFixed(0)} N</strong>. After a request to take in another 10 mm of line, the feet finish <strong>${rows[120].gapMm.toFixed(1)} mm</strong> above the floor.</p>
    ${bar('Weight on the floor','loadN',rows[0].loadN,'#ae6024','N')}
    ${bar('Foot clearance','gapMm',11,'#167568','mm')}
    <div class="timed-row"><span>0 s</span><span>1.5 s</span><span>3 s</span></div>`;
}
function timedPanel(){
  return `<section id="timed-study">
    <h3>From standing to feet clear</h3>
    <p>All runs use one body drawing and 30 kg of gear. The three 90 kg runs with taut lines start from the same stance.</p>
    <label>Simulation<select id="timed-mass">
      <optgroup label="90 kg · lines already taut">
        <option value="feedback" selected>Speed + length correction</option>
        <option value="speed">Speed only</option>
        <option value="matched">Ideal tracking</option>
      </optgroup>
      <optgroup label="Earlier runs · no starting tension">
        ${[60,90,120].map(kg=>`<option value="${kg}">${kg} kg · ideal tracking</option>`).join('')}
      </optgroup>
    </select></label>
    <div id="timed-result">${timedResult('feedback',60)}</div>
    <label for="timed-index">Time in simulation <output id="timed-time">1.500 s</output></label>
    <input id="timed-index" type="range" min="0" max="120" value="60" aria-valuetext="1.500 seconds">
    ${source('drive-transfer.md','Why the drive starts with tension')}
    ${source('timed-floor.md','Earlier runs without the drive')}
  </section>`;
}
function slipResult(kg,mu){
  const d=data['slip-path'].find(r=>r.profile==='middle'&&r.kg===Number(kg)&&r.mu===Number(mu));
  const v=d.duplicate;
  const nearby=data['foot-response'].find(r=>r.kg===d.kg&&r.mu===d.mu);
  const bar=(label,f)=>`<div class="scope-row"><span>${label}</span>
    <svg viewBox="0 0 100 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${f*100}" height="1" fill="#167568"/><rect x="${f*100}" width="${(1-f)*100}" height="1" fill="#edb570"/></svg>
    <b>${(100*f).toFixed(1)}%</b></div>`;
  return `<p>Sliding starts when the lines carry ${(100*d.first).toFixed(1)}% of the weight. The feet shift ${d.travel.toFixed(1)} mm towards the wall overall.${d.back>.01?' This includes '+d.back.toFixed(1)+' mm of reverse movement.':''}</p>
    ${v?`<strong>Weight carried by the lines at the same length</strong>
    <p>Green shows line support. Amber shows floor support.</p>
    ${bar('Earlier in the transfer',v.fraction)}${bar('At lift-off',1)}
    <p>Both states have the same amount of line out. Each line lengthens by ${d.payout.toFixed(2)} mm over part of the transfer as tension rises.</p>
    <strong>Can the feet balance elsewhere?</strong>
    <p>At that same line length, the model also balances with the feet 0.1 mm either side of the earlier position. The floor force changes with each position.</p>
    ${nearby.loads.map((n,i)=>`<div class="scope-row"><span>${['Away from wall','Earlier position','Towards wall'][i]}</span>
      <svg viewBox="0 0 250 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${n}" height="1" fill="#ae6024"/></svg>
      <b>${n.toFixed(1)} N</b></div>`).join('')}
    <p>The body initially accelerates back after a small shift, even while the feet stay put. We still need to simulate what happens over time.</p>
    ${source('foot-response.md','Check the disturbances and limits')}`:
    '<p>In this example the line shortens throughout. The final length appears only at lift-off.</p>'}`;
}
function slipPanel(){
  return `<section id="slip-study">
    <h3>How much weight is still on the feet?</h3>
    <p>Middle drawing with 30 kg of simulated gear. Each point is a balance calculation. Floor grip is hypothetical.</p>
    <label>Wearer mass<select id="slip-mass"><option value="60">60 kg</option><option value="90" selected>90 kg</option><option value="120">120 kg</option></select></label>
    <label>Assumed friction<select id="slip-mu">${[0,.05,.1,.3,.6].map(v=>`<option value="${v}" ${v===.3?'selected':''}>${v.toFixed(2)}</option>`).join('')}</select></label>
    <div id="slip-result" aria-live="polite">${slipResult(90,.3)}</div>
    ${source('slip-path.md','See all 45 comparisons and limitations')}
  </section>`;
}
function transferResult(kg,profile){
  const d=data['posture-path'][kg][profile];
  const rows=['1 mm back','Fitted position','1 mm forward'];
  return `<p>With the feet free to move, the sole shifts ${d.travel.toFixed(1)} mm. Both wall rows meet the model’s load split only once the lines carry ${(d.share*100).toFixed(1)}% of the weight.</p>
    <p>Holding the feet still requires a starting push against the wall of ${d.firstN.toFixed(1)} N in this model. At lift-off the floor can no longer supply any horizontal force.</p>
    <strong>Horizontal force still needed at lift-off</strong>
    ${rows.map((label,i)=>{
      const v=Math.abs(d.lastN[i]);
      return `<div class="scope-row"><span>${label}</span>
        <svg viewBox="0 0 2.1 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${v}" height="1" fill="#af5027"/></svg>
        <b>${v.toFixed(2)} N</b></div>`;
    }).join('')}`;
}
function transferPanel(){
  return `<section id="transfer-study">
    <h3>Can the feet stay in place?</h3>
    <p>Compare three drawings at each wearer mass. Gear adds 30 kg. Each point tests static balance.</p>
    <label>Wearer mass<select id="transfer-mass"><option value="60">60 kg</option><option value="90" selected>90 kg</option><option value="120">120 kg</option></select></label>
    <label>Drawing<select id="transfer-shape"><option value="short">Shorter</option><option value="middle" selected>Middle</option><option value="tall">Taller</option></select></label>
    <div id="transfer-bars" aria-live="polite">${transferResult('90','middle')}</div>
    <p>The fitted position uses advance knowledge of lift-off. The 1 mm shifts test sensitivity. They do not set a physical tolerance.</p>
    ${source('posture-path.md','Read the balance checks')}
  </section>`;
}
function startGaps(kg){
  const profiles=data['start-floor'][kg];
  const rows=[['short','Shorter'],['middle','Middle'],['tall','Taller']];
  return rows.map(([key,label])=>{
    const gap=profiles[key].gap/10;
    return `<div class="scope-row"><span>${label} drawing</span>
      <svg viewBox="0 0 30 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${gap}" height="1" fill="#246d79"/></svg>
      <b>${gap.toFixed(1)} cm</b></div>`;
  }).join('')+`<p>In a separate balance check with the feet lowered, all three drawings could offset the tipping force when the lines carried ${profiles.middle.relaxed[4]?'90%':'75%'} of the weight. None could at 95%. This assumes a wider sole contact area and fixed body angles.</p>`;
}
function startPanel(){
  return `<section id="floor-study">
    <h3>Where are the feet when the lift starts?</h3>
    <p>Distance above the simulated floor. The same three body drawings are shown at each wearer mass. Gear adds 30 kg.</p>
    <label>Wearer mass
      <select id="floor-kg"><option value="60">60 kg</option><option value="90" selected>90 kg</option><option value="120">120 kg</option></select>
    </label>
    <div id="floor-bars" aria-live="polite">${startGaps('90')}</div>
    ${source('start-floor.md','See the floor and balance checks')}
  </section>`;
}
function panelEndResult(id){
  const row=data['panel-ends'].drawings.find(r=>r.id===id);
  const bars=[['One scale',row.uniform],['Width + length',row.separate]];
  const caption=id==='middle'?'Both reproduce the reference drawing.':
    id==='chest-broad'?'Here even the best possible rigid placement with two settings must miss by more than the one-scale example.':
    'Separate width and length brought the endpoints closer. Some mismatch remains.';
  const joined=data['panel-waist'][id];
  const note=id==='middle'?'Both choices use the original panel.':
    id==='chest-broad'?'One scale worked better in motion. The upright scores differ by less than 0.001 percentage points.':
    'Separate settings reduced the largest edge error in both poses.';
  const trials=data['panel-range'];
  const differences=trials.map(r=>r.errors[id][1]-r.errors[id][0]);
  const verdict=differences.every(x=>Math.abs(x)<=1e-6)?'Both settings tied in all four replays.':
    differences.every(x=>x>1e-6)?'One scale gave smaller errors in all four replays.':
    differences.every(x=>x< -1e-6)?'Separate width and length gave smaller errors in all four replays.':
    'The result varied between replays.';
  return `<h3>${verdict}</h3>
    <div class="stock-check"><table id="panel-range" aria-label="Largest moving edge error by wearer mass and sole">
      <thead><tr><th scope="col">Wearer · sole</th><th scope="col">One scale</th><th scope="col">Width + length</th></tr></thead>
      <tbody>${trials.map(r=>`<tr><th scope="row">${r.kg} kg · ${r.profile==='short'?'short':'long'}</th>
        ${r.errors[id].map(x=>`<td>${x.toFixed(2)}%</td>`).join('')}</tr>`).join('')}</tbody>
    </table></div>
    <p>We kept this drawing fixed and applied four simulated torso movements. The sole changes foot geometry only. Each model carries 30 kg of equipment.</p>
    ${source('panel-range.md','See what the replays tested')}
    <details id="panel-history"><summary>How joining the waist changed the results</summary>
    <h3>Matching the belt</h3>
    <p>${note}</p>
    <div class="stock-check"><table aria-label="Largest panel edge errors before and after joining the waist">
      <thead><tr><th scope="col">Edge error</th><th scope="col">One scale</th><th scope="col">Width + length</th></tr></thead>
      <tbody>${[['Upright before','before','upright'],['Upright joined','after','upright'],['Moving, unchanged','after','moving']].map(([label,phase,key])=>
        `<tr><th scope="row">${label}</th><td>${joined.uniform[phase][key].toFixed(2)}%</td><td>${joined.separate[phase][key].toFixed(2)}%</td></tr>`).join('')}</tbody>
    </table></div>
    <p>The largest error in motion stayed the same because we moved whole columns of points together. Their lengths stayed fixed. This replay uses the 120 kg model with 30 kg of equipment and the original weight split.</p>
    ${source('panel-waist.md','Compare both weight splits')}
    <h3>Before joining the waist</h3>
    <p>Only the middle drawing lined up exactly when we rotated and moved each rigid panel. The bars show the largest miss at either end.</p>
    ${bars.map(([label,r])=>`<div class="scope-row"><span>${label}</span>
      <svg viewBox="0 0 13 1" preserveAspectRatio="none" aria-hidden="true">
        <rect width="${r.endMax}" height="1" fill="#8dbbae"/><rect width="${r.bound}" height="1" fill="#126455"/>
      </svg><b>${r.endMax.toFixed(2)} mm</b></div>`).join('')}
    <p>${caption}</p>
    <p>Dark green shows the minimum mismatch we can prove from distances between points. The full bar shows the largest miss after matching both ends by least squares.</p>
    <div class="stock-check"><table aria-label="Panel mismatch in drawing millimetres">
      <thead><tr><th scope="col">Drawing mm</th><th scope="col">One scale</th><th scope="col">Width + length</th></tr></thead>
      <tbody>${[['Lower bound','bound'],['Largest interior miss','interiorMax']].map(([label,key])=>
        `<tr><th scope="row">${label}</th><td>${row.uniform[key].toFixed(2)}</td><td>${row.separate[key].toFixed(2)}</td></tr>`).join('')}</tbody>
    </table></div>
    ${source('panel-ends.md','Check the geometry and limits')}
    </details>`;
}
function turnResult(value){
  const [pose,grid]=value.split('-'),r=data['chest-turn'][pose][grid];
  const bands=data['band-turn'][pose][grid];
  const rows=[['Right band and pelvis','R thigh band / Pelvis'],['Between thigh bands','L thigh band / R thigh band'],
    ['Right hip panel and thigh','R hip / R thigh'],['Any issue',null]];
  const fields=[['Chest band','beyond'],['Waist belt','belt'],['Body','body'],['Between thigh bands','thighBands'],['Any issue','any']];
  return `<div class="stock-check">
    <p><strong>Thigh position</strong> · ${r.n.toLocaleString('en-US')} samples with the mannequin’s thighs apart on both meshes. Both options use the shared chest edge.</p>
    <table aria-label="Samples flagged at each thigh position">
      <thead><tr><th scope="col">Crossing</th><th scope="col">Standing rule</th><th scope="col">Always lower</th></tr></thead>
      <tbody>${rows.map(([label,k])=>{
        const v=k?bands.byName[k]:bands.any;
        return `<tr><th scope="row">${label}</th><td>${v?.rule??0}</td><td>${v?.lower??0}</td></tr>`;
      }).join('')}</tbody>
    </table>
    ${pose==='turn'?`<p>Lower bands cleared most pelvis crossings. One turn gained a hip crossing on the finer mesh. It persisted on two more detailed meshes.</p>`:''}
    <p><strong>Chest join</strong> · Both options use the standing rule.</p>
    <table aria-label="Drawings flagged with each chest join">
      <thead><tr><th scope="col">Crossing</th><th scope="col">Overlap</th><th scope="col">Shared edge</th></tr></thead>
      <tbody>${fields.map(([label,k])=>`<tr><th scope="row">${label}</th>
        <td>${r.overlap[k].toLocaleString('en-US')}</td><td>${r.direct[k].toLocaleString('en-US')}</td></tr>`).join('')}</tbody>
    </table>
    <p>Counts overlap. The chest row excludes crossings confined to the last row of panel triangles. The waist row checks upper panels against the belt.</p>
  </div>`;
}
function chestTurn(){
  return `<details class="source-list" id="chest-turn"><summary>What still crossed during a step or turn?</summary>
    <section>
      <p>We chose the thigh position once before moving. The standing rule lowered the bands on two of 64 drawings. We compared that with lowering them on all 64.</p>
      <label>Movement and mesh <select id="chest-turn-choice">
        <option value="turn-56">Left turns · finer</option><option value="turn-28">Left turns · original</option>
        <option value="step-56">Right step · finer</option><option value="step-28">Right step · original</option>
      </select></label>
      <div id="chest-turn-result" aria-live="polite">${turnResult('turn-56')}</div>
      <p>The 64 survey drawings missed a rare problem. In the wider check on 5,428 drawings, the shared edge added two right-step belt crossings. Physical fit is untested.</p>
      ${source('band-turn.md','Compare thigh positions')} ${source('chest-turn.md','Compare chest joins')}
    </section>
  </details>`;
}
function chestEntryResult(index){
  const trial=data['chest-entry'][index],rows=trial.methods;
  const options=[['Overlap','original'],['Resampled','resampled'],['Shared edge','direct']];
  return `<div class="stock-check">
    <table aria-label="Upper panel crossings and largest edge changes during entry">
      <thead><tr><th scope="col">Chest join</th><th scope="col">Crossed</th><th scope="col">Peak %</th><th scope="col">Peak mm</th></tr></thead>
      <tbody>${options.map(([label,k])=>`<tr><th scope="row">${label}</th>
        <td>${rows[k].drawings.beyond}/64</td><td>${rows[k].worstPeak.toFixed(2)}%</td>
        <td>${rows[k].worstMm.toFixed(2)}</td></tr>`).join('')}</tbody>
    </table>
    <p>With the shared edge, the largest change in millimetres fell on ${trial.paired.peakMm.improved} of 64 drawings. The percentage rose on all 64 because the join changes the starting lengths.</p>
    <p>For comparison, using the same starting lengths to divide both changes gives peaks of ${rows.original.worstCommon.toFixed(2)}% for overlap and ${rows.direct.worstCommon.toFixed(2)}% for the shared edge.</p>
  </div>`;
}
function chestEntry(){
  return `<details class="source-list" id="chest-entry"><summary>How did a shared chest edge change the first three seconds?</summary>
    <section>
      <p>Joining the panels directly to the chest band cleared the simulated crossings. We compared each drawing with its own upright shape, with 30 kg of equipment in each motion.</p>
      <label>Wearer and sole <select id="chest-entry-choice">${data['chest-entry'].map((c,i)=>
        `<option value="${i}" ${i===2?'selected':''}>${c.kg} kg · ${c.profile==='short'?'Short':'Long'} sole</option>`).join('')}</select></label>
      <div id="chest-entry-result" aria-live="polite">${chestEntryResult(2)}</div>
      <p>Crossed counts drawings where a panel passed through the chest band beyond its final row of triangles. Resampling changed only the band mesh. No upper panel crossed the belt in these replays.</p>
      <p>These are changes in drawn edge lengths. Physical fit and material behaviour remain untested.</p>
      ${source('chest-entry.md','Compare all four movements')}
    </section>
  </details>`;
}
function chestResult(mesh){
  const rows=data['panel-chest'][mesh];
  const options=[['Original','original'],['One scale','uniform'],['Width + length','separate']];
  return `<div class="stock-check">
    <table aria-label="Chest band geometry across 64 upright drawings">
      <thead><tr><th scope="col">Panel</th><th scope="col">In range</th><th scope="col">Farthest tip</th><th scope="col">Crossed</th></tr></thead>
      <tbody>${options.map(([label,k])=>`<tr><th scope="row">${label}</th>
        <td>${rows[k].allInHeight}/64</td><td>${rows[k].worstMm.toFixed(2)} mm</td>
        <td>${rows[k].beyond}/64</td></tr>`).join('')}</tbody>
    </table>
    <p>With separate settings, all tips lined up in height. The farthest was ${rows.separate.worstMm.toFixed(2)} mm from the band surface in the drawing.</p>
  </div>`;
}
function panelChest(){
  return `<details class="source-list" id="panel-ends-chest"><summary>Do the upper panels reach the chest band?</summary>
    <section>
      <p>We checked 20 points at the tops of four panels on each of 64 standing drawings. A point can reach the right height and still sit away from the band.</p>
      <label>Band drawing <select id="panel-chest-mesh"><option value="standard">Original mesh</option><option value="resampled">Resampled mesh</option></select></label>
      <div id="panel-chest-result" aria-live="polite">${chestResult('standard')}</div>
      <p><b>In range</b> counts drawings where all tips stayed between the band edges in height. <b>Crossed</b> counts drawings where a panel crossed the band beyond the final row of triangles.</p>
      <p>Resampling changes where the band’s triangles meet. The panels stay fixed. These checks cannot verify physical contact or fit.</p>
      ${source('panel-chest.md','Check distances and crossings')}
    </section>
  </details>`;
}
function panelPilot(){
  const p=data['panel-pilot'], rows=p.comparisons;
  const options=[['One scale','uniform'],['Width + length','separate'],['Choose upright','upright']];
  return `<div id="panel-pilot" class="stock-check">
    <h3>Standing still sometimes gave the wrong answer</h3>
    <p>We tried both settings on ${p.paired} drawings made from individual sets of measurements. Each drawing went through the same four virtual movements. We also tried picking whichever setting looked better standing up.</p>
    <table aria-label="Peak moving edge errors for three ways of choosing panel settings">
      <thead><tr><th scope="col">Method</th><th scope="col">Average</th><th scope="col">Worst</th><th scope="col">Missed</th></tr></thead>
      <tbody>${options.map(([label,k])=>`<tr><th scope="row">${label}</th>
        <td>${rows[k].meanPeak.toFixed(2)}%</td><td>${rows[k].worstPeak.toFixed(2)}%</td>
        <td>${rows[k].ever}/${p.paired}</td></tr>`).join('')}</tbody>
    </table>
    <p>Smaller is better. We measured the largest edge length error in each replay. “Missed” counts drawings where another setting did better in at least one movement.</p>
    <p>Adjusting width and length separately gave the lowest average. Choosing upright had a slightly lower worst error. These are virtual comparisons. Physical fit is untested.</p>
    ${source('panel-pilot.md','See the survey comparison')}
  </div>`;
}
function panelEnds(){
  const d=data['panel-ends'];
  return `<details class="source-list" id="panel-ends"><summary>Which panel settings helped at 60 and 120 kg?</summary>
    <section>
      ${panelPilot()}
      <h3>Explore the original 13 drawings</h3>
      <p>Each example combines typical measurements from a group. Compare the first three seconds of motion for the same drawing at both wearer masses.</p>
      <label>Drawing <select id="ends-drawing">${d.drawings.map(r=>`<option value="${esc(r.id)}" ${r.id==='chest-broad'?'selected':''}>${esc(r.label)}</option>`).join('')}</select></label>
      <div id="ends-result" aria-live="polite">${panelEndResult('chest-broad')}</div>
    </section>
  </details>`;
}
function stanceScale(layout){
  const c=data['stance-scale'][layout], p=data['panel-proportions'][layout];
  const groups=[['Set upright','worstUprightChoice',p.uprightChoice],['Set tilted','worstStartChoice',p.startChoice]];
  return `<div id="stance-scale" class="stock-check">
    <h3>One scale or separate width and length?</h3>
    <p>We set the panel proportions once and held them fixed. The table shows the largest length error across 13 drawings. Smaller is better.</p>
    <table aria-label="Largest panel edge error by setting and pose">
      <thead><tr><th scope="col">Setting</th><th scope="col">Upright</th><th scope="col">Moving</th></tr></thead>
      ${groups.map(([label,key,two])=>`<tbody>
        <tr><th scope="rowgroup" colspan="3">${label}</th></tr>
        <tr><th scope="row">One scale</th><td>${c.upright[key].toFixed(2)}%</td><td>${c.moving[key].toFixed(2)}%</td></tr>
        <tr><th scope="row">Width + length</th><td>${two.upright.worst.toFixed(2)}%</td><td>${two.moving.worst.toFixed(2)}%</td></tr>
      </tbody>`).join('')}
    </table>
    <p>With upright settings, separate adjustments reduced both errors on ${p.uprightChoice.bothBetter} drawings. The middle drawing tied. The broad-chest drawing got worse in motion.</p>
    ${source('panel-proportions.md','Compare panel proportions')} · ${source('stance-scale.md','Compare starting poses')}
  </div>`;
}
function entryResult(layout){
  const r=data['entry-panels'].find(c=>c.layout===layout);
  const points=r.tiltDeg.map((deg,i)=>`${(300*i/(r.count-1)).toFixed(2)},${(85-5*deg).toFixed(2)}`).join(' ');
  const bars=[['Upright and start',r.startPair],['Motion only',r.moving],['Upright and motion',r.combined]];
  return `<div class="entry-grid">
    <div><h3>Torso tilt from vertical</h3>
      <p>The simulation starts at <b>${r.startDeg.toFixed(2)}°</b>. During lift-off it ranges from ${r.minDeg.toFixed(2)}° to ${r.maxDeg.toFixed(2)}°.</p>
      <div class="entry-plot">
        <svg viewBox="0 0 300 94" preserveAspectRatio="none" aria-hidden="true">
          <path d="M0 85 L${points.replaceAll(' ',' L')} L300 85 Z" fill="#def0ec"/>
          <polyline points="${points}" fill="none" stroke="#167568" stroke-width="3" vector-effect="non-scaling-stroke"/>
          <path d="M0 85H300" stroke="#8192a2" stroke-dasharray="5 3"/>
        </svg>
        <span>0° · Upright drawing</span>
      </div>
      <div class="line fine"><span>Start</span><span>3 seconds</span></div>
    </div>
    <div><h3>Upper panel length error</h3>
      <p>Smallest possible worst error if every edge had its own fixed length, chosen after the replay.</p>
      ${bars.map(([label,s],i)=>`<div class="scope-row"><span>${label}</span>
        <svg viewBox="0 0 10 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${s.local.worst}" height="1" fill="${i===1?'#167568':'#5c7891'}"/></svg>
        <b>${s.local.worst.toFixed(2)}%</b></div>`).join('')}
    </div>
  </div>${stanceScale(layout)}`;
}
function entryStudy(){
  return `<details class="source-list" id="entry-study"><summary>Compare upper panel adjustments</summary>
    <section>
      <label>Gear below the waist
        <select id="entry-layout">${data['entry-panels'].map(r=>`<option value="${esc(r.layout)}">${Number(r.lowerKg.toFixed(3))} kg</option>`).join('')}</select>
      </label>
      <div id="entry-result" aria-live="polite">${entryResult('prior')}</div>
      <p>One simulated 120 kg wearer with 30 kg of gear. We replayed the tilt on 13 drawings. The transition from upright to the start was never simulated. Fabric stretch remains unknown.</p>
      ${source('entry-panels.md','How the comparison works')}
    </section>
  </details>`;
}
function climbLengthBars(metric){
  const d=data['ascent-panels'],rows=[['16 climbing poses',d.control],
    ...d.cases.map(c=>[c.kg+' kg · straight lift',c.withStanding])];
  return rows.map(([label,r],i)=>{
    const value=r[metric].worst;
    return `<div class="scope-row"><span>${label}</span>
      <svg viewBox="0 0 100 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${value}" height="1" fill="${i?'#167568':'#8192a2'}"/></svg>
      <b>${value.toFixed(1)}%</b></div>`;
  }).join('');
}
function climbLengths(){
  const d=data['ascent-panels'];
  return `<section id="lift-study">
    <h3>How far do the panels move from their target lengths?</h3>
    <p>The straight lift keeps the torso almost still. The broader climbing poses include deep bends. Both comparisons include standing.</p>
    <label>Choose a fixed target
      <select id="lift-metric">
        <option value="standingChoice">Set while standing</option>
        <option value="family">Best scale after replay</option>
        <option value="local">Best per edge after replay</option>
      </select>
    </label>
    <div id="lift-bars" aria-live="polite">${climbLengthBars('standingChoice')}</div>
    <p>Largest upper panel length error across 13 drawings. Each wearer mass has 30 kg of simulated gear. The last two options use advance knowledge of every pose. No material stretch was measured.</p>
    <details class="source-list"><summary>Would extra sizes help?</summary>
      <p>Across 5,428 drawings, nine choices on one base gave ${d.sizes[0].toFixed(1)}% error at the 95th percentile in motion. Sharing nine choices between two sizes gave ${d.sizes[2].toFixed(1)}–${d.sizes[1].toFixed(1)}%. Three sizes gave ${d.sizes[3].toFixed(1)}%.</p>
      <p>Even with an ideal target for every edge, the same two poses set the extremes for ${d.pairCount.toLocaleString('en-GB')} drawings.</p>
      ${basePanel()}
    </details>
    ${source('ascent-panels.md','See the comparisons and limits')}
  </section>`;
}
function panelBars(metric){
  const options=data['panel-split'];
  const rows=options.map(r=>{
    const value=metric==='worst'?Math.max(...r.retained):r.retained[Number(metric)];
    return `<div class="scope-row"><span>${esc(r.name)}</span>
      <svg viewBox="0 0 100 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${value*100}" height="1" fill="${r.name==='One group'?'#8192a2':'#167568'}"/></svg>
      <b>${(100*value).toFixed(1)}%</b></div>`;
  });
  return rows.join('');
}
function basePanel(){
  return `<section id="panel-study">
    <h3>How much would each size need to adjust?</h3>
    <p>We compared panel targets in 5,428 standing drawings. Each bar shows the widest spread within a group compared with using one group. Shorter bars mean less variation.</p>
    <label>What to compare
      <select id="panel-metric">
        <option value="worst">Widest of four ranges</option>
        <option value="0">Upper · whole paths</option><option value="1">Hip · whole paths</option>
        <option value="2">Upper · local edges</option><option value="3">Hip · local edges</option>
      </select>
    </label>
    <div id="panel-bars" aria-live="polite">${panelBars('worst')}</div>
    <p>Using back length, the third group cuts the widest remaining range by 3.5 percentage points. We have no measured strap travel.</p>
    ${source('panel-spans.md','See how the panels were compared')}
  </section>`;
}
function stockEffect(seller){
  const rows=data['size-choice'].prices.rows.filter(r=>r.seller===seller);
  return `<details class="source-list stock-check"><summary>What would extra harnesses cost?</summary>
    <p>Archived prices for ${esc(seller)} and two stock lengths. One harness is worn at a time. The virtual size groups are separate from these catalogue examples.</p>
    <table><thead><tr><th>Stock</th><th>New items</th><th>With past spend</th></tr></thead>
    <tbody>${rows.map(r=>`<tr><th scope="row">${r.count}</th><td>${money(r.newUsd)}</td><td>${money(r.includingPaidUsd)}</td></tr>`).join('')}</tbody></table>
    <p>With three harnesses, the partial total is ${money(-rows[2].roomUsd)} above the historical ${money(c.target)} comparison before missing costs.</p>
    ${source('size-choice.md','See the price assumptions')}
  </details>`;
}
function spanResults(mm){
  const d=data['size-spans'],r=d.sensitivity[mm];
  const widths=d.rangesMm.map(([a,b])=>b-a);
  const rows=[{fraction:1,worstMm:widths},r.two,r.three].map((v,i)=>{
    const pct=100*v.fraction;
    const limit=v.worstMm.findIndex((s,j)=>s/widths[j]===v.fraction);
    const text=i?['Waist','Thigh','Back'][limit]+' · '+v.worstMm[limit]+' mm':'All dimensions';
    return `<div class="span-row"><strong>${i+1} ${i?'groups':'group'}</strong>
      <svg viewBox="0 0 100 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${pct}" height="1" fill="${i?'#167568':'#8192a2'}"/></svg>
      <b>${pct.toFixed(1)}%</b><small>${text}</small></div>`;
  });
  const message=mm?`With this uncertainty, ${r.three.ambiguous.toLocaleString('en-GB')} records could change groups under the three-group rule and ${r.two.ambiguous.toLocaleString('en-GB')} under the two-group rule.`:
    'With the recorded measurements, back length limits the two-group result. Waist limits the three-group result.';
  return rows.join('')+`<p>${message}</p>`;
}
function spanPanel(){
  const d=data['size-spans'];
  return `<section id="size-spans">
    <h3>How much variation remains within a size?</h3>
    <p>We split ${d.n.toLocaleString('en-GB')} survey records by thigh circumference and back length. The bars show the widest remaining range across waist, thigh and back, as a share of that measurement’s original range. Shorter is better.</p>
    <label>Allow for measurement error when choosing a group
      <select id="span-error">${[0,1,5,9,10,20,23,30,50].map(v=>`<option value="${v}">${v?'±'+v+' mm':'None'}</option>`).join('')}</select>
    </label>
    <div id="span-results" aria-live="polite">${spanResults(0)}</div>
    <p class="fine">The millimetres show a difference between body measurements. Actual harness adjustment and fit are still unknown.</p>
    ${source('size-spans.md','Compare the grouping rules')}
  </section>`;
}
function torsoPanel(){
  const d=data['torso-hold'];
  return `<details class="source-list" id="torso-check"><summary>Does upper body balance affect the start?</summary>
    <p>We moved the upper centre of mass closer to the joint and farther away. The distances use proportions from drawings. Each start recalculates the line lengths and wall distance.</p>
    <p>Smallest share of wall force carried by either row during the four-second hold</p>
    <table><thead><tr><th>Wearer</th><th>Closer</th><th>Original</th><th>Farther</th></tr></thead>
      <tbody>${['60','120'].map(kg=>`<tr><th scope="row">${kg} kg</th>${d[kg].map(v=>`<td>${v.continuous?(100*v.minShare).toFixed(1)+'%':'Failed'}</td>`).join('')}</tr>`).join('')}</tbody>
    </table>
    <p>The simulation requires at least 10%. This check covers the start only.</p>
    ${source('torso-hold.md','See the balance check')}
  </details>`;
}
function lowerResults(mode){
  const revised=mode==='lower';
  const holds=revised?data['lower-hold']:data['fixed-entry'].both;
  const climbs=revised?data['lower-ascent']:data['slower-climb'];
  const rows=['60','90','120'].map(kg=>{
    const hold=holds[kg][mode],r=climbs[kg][mode];
    return `<tr><th scope="row">${kg} kg</th><td>${hold.continuous?'Held':'Lost'}</td>
      <td>${(r.peak/10).toFixed(1)}</td><td>${(r.final/10).toFixed(1)}</td>
      <td>${r.passed?r.end.toFixed(2):'Failed'}</td></tr>`;
  });
  const lower=revised?7.01:6;
  const share=Math.min(...Object.values(holds).map(x=>x[mode].minShare));
  return `<div class="mass-split"><span>Upper ${(30-lower).toFixed(2)} kg</span><span>Lower ${lower.toFixed(2)} kg</span></div>
    <svg class="split-bar" viewBox="0 0 30 1" preserveAspectRatio="none" aria-hidden="true"><rect x="${30-lower}" width="${lower}" height="1" fill="#755781"/></svg>
    <table aria-label="Straight climbs with ${lower} kg of gear on the lower segment">
      <thead><tr><th>Wearer</th><th>Start</th><th>Peak<br>cm</th><th>End<br>cm</th><th>Time<br>s</th></tr></thead>
      <tbody>${rows.join('')}</tbody>
    </table>
    <p>The weaker row of wall contacts took at least ${(share*100).toFixed(1)}% of the force during the four-second start. The model needs 10%.</p>`;
}
function lowerPanel(){
  return `<section id="lower-gear">
    <div class="line"><h3>Where the 30 kg sits</h3>
      <select id="lower-split" aria-label="Gear distribution">
        <option value="lower">Revised split</option><option value="reference">Earlier split</option>
      </select>
    </div>
    <p>The revised split puts the harness, rollers and all 50 m of line on the lower segment.</p>
    <div id="lower-results" aria-live="polite">${lowerResults('lower')}</div>
    <p class="fine">The climb targets 50 cm at a requested 12 cm/s. Time includes the top hold and excludes the start. These are simulated weights and positions.</p>
    ${source('lower-ascent.md','Compare the runs')} · ${source('line-inventory.md','Check the weights')}
  </section>`;
}
function fixedRise(kg,mode){
  const r=data['fixed-ascent'][kg][mode],s=data['slower-climb'][kg][mode];
  const x=t=>42+t*270/14000, y=h=>163-h*.24;
  const line=q=>q.trace.map(([t,h],i)=>(i?'L':'M')+x(t).toFixed(2)+' '+y(h).toFixed(2)).join(' ');
  const margin=q=>(575-q.maxPeak).toFixed(2);
  const change=s.end-r.end;
  return `<figure class="pulse-chart">
    <figcaption>Height gained at two requested speeds</figcaption>
    <svg viewBox="0 0 326 189" role="img" aria-label="At 13.5 cm/s the model peaked at ${(r.peak/10).toFixed(1)} cm. At 12 cm/s it peaked at ${(s.peak/10).toFixed(1)} cm.">
      <g text-anchor="end"><text x="36" y="27">57.5</text><text x="36" y="48">50</text>
        <text x="36" y="108">25</text><text x="36" y="167">0 cm</text></g>
      <path d="M42 103H312 M42 163H312" stroke="#d0dce1"/>
      <path d="M42 25H312" stroke="#a44916" stroke-width="1.8" stroke-dasharray="5 3"/>
      <path d="M42 43H312" stroke="#586a9e" stroke-width="1.5" stroke-dasharray="2 3"/>
      <path d="${line(r)}" fill="none" stroke="#755781" stroke-width="2.4" stroke-dasharray="7 3"/>
      <path d="${line(s)}" fill="none" stroke="#11645a" stroke-width="2.6"/>
      <circle cx="${x(s.end*1000)}" cy="${y(s.final)}" r="3.6" fill="#11645a"/>
      <text x="42" y="182">0 s</text><text x="177" y="182" text-anchor="middle">7 s</text><text x="312" y="182" text-anchor="end">14 s</text>
    </svg>
    <div><b class="rise-original">13.5 cm/s</b><b class="pulse-shared">12 cm/s</b></div>
    <p class="fine">The target is 50 cm. The orange line marks the 57.5 cm simulation limit.</p>
  </figure>
  <div class="rise-summary">
    <strong>${s.passed&&r.passed?'Both climbs held at the top':'A climb missed a simulation check'}</strong>
    <p>At 12 cm/s the model peaked ${(r.peak-s.peak).toFixed(1)} mm lower. It finished ${Math.abs(change).toFixed(3)} seconds ${change>=0?'later':'earlier'}.</p>
    <p class="rise-gap${r.maxPeak>574?' tight':''}">The gap below the height limit grew from ${margin(r)} mm to <b>${margin(s)} mm</b>, using the higher peak for each speed.</p>
    <p>At the lower request the model settled at ${(s.final/10).toFixed(1)} cm and completed the hold after ${s.end.toFixed(3)} seconds.</p>
  </div>`;
}
function frameFit(kg,mode,pose){
  const r=data['frame-fit'][kg][mode][pose];
  const gap=r.gap===31?'at least 31 mm':r.gap.toFixed(1)+' mm';
  const where=r.gap<31?' The broad-chest drawing came closest to the upper wall link at 9.14 s.':'';
  return `<p><strong>The smallest arm gap was ${gap}.</strong>${where}</p>
    <p>With the drawing aligned at the simulated joint, ${r.direct} of 13 shapes crossed a link, line, wall or floor. Routing the lower link from the belt gave ${r.belt} of 13.</p>
    <p>With the drawing 10.6 cm lower, the upper wall link crossed an arm on ${r.earlier} of 13 shapes.</p>`;
}
function fixedPanel(){
  if(!data['fixed-ascent'])return '';
  return `<details class="source-list fixed-panel"><summary>Earlier gear split · compare two climb speeds</summary>
    <p>All six starts use the same frame and line attachment positions. Starting distance and line lengths vary. The plot tracks the model's centre of mass.</p>
    <div class="pulse-choices">
      <label>Wearer <select id="fixed-person"><option value="60">60 kg</option><option value="90">90 kg</option><option value="120">120 kg</option></select></label>
      <label>Assumed gear <select id="fixed-load"><option value="allocated">25 kg</option><option value="reference">30 kg</option></select></label>
    </div>
    <div id="fixed-result" class="return-grid" aria-live="polite">${fixedRise('60','allocated')}</div>
    <p class="fine">The chart uses the finer time step. Both steps must pass. The limit applies only to this simulation.</p>
    ${source('slower-climb.md','Compare the speeds')} · ${source('fixed-ascent.md','Original climbs')}
    <h3>Arm clearance at the original 13.5 cm/s</h3>
    <div class="pulse-choices"><label>Held pose <select id="frame-pose">
      <option value="hands-in">Hands in</option><option value="arms-low">Arms low</option>
      <option value="elbows-high">Elbows high</option><option value="stand">Standing</option>
    </select></label></div>
    <div id="frame-result" aria-live="polite">${frameFit('60','allocated','hands-in')}</div>
    <p class="fine">The slower runs have no body replay yet. Gaps are measured to link and line centrelines at saved times. Each drawing follows the same recorded motion.</p>
    ${source('frame-fit.md','See the tightest pose across all six climbs')}
  </details>`;
}
function equalPanel(){
  return `<details class="source-list equal-panel"><summary>What changes when the lines move together?</summary>
    <div class="return-grid">
      <figure class="pulse-chart">
        <figcaption>Difference in left and right tension</figcaption>
        <svg viewBox="0 0 330 164" role="img" aria-label="Absolute difference in line tension from one to five seconds"></svg>
        <div><b class="pulse-separate">Separate travel</b><b class="pulse-shared">Equal travel</b></div>
      </figure>
      <div><label>Simulated wearer <select id="equal-kg"><option value="120">120 kg</option><option value="60">60 kg</option></select></label>
      <label>Motion <select id="equal-sign"><option value="1">Sideways turn</option><option value="0">Straight climb</option></select></label>
      <p id="equal-note" aria-live="polite"></p></div>
    </div>
    <p>Both models use two drives and assume 30 kg of gear. One lets each side move separately. The other forces both sides to move the same distance.</p>
    ${source('equal-motion.md','See the comparison and cost limits')}
    <div class="motor-study">
      <strong>What if one motor did the work of two?</strong>
      <p id="motor-note" aria-live="polite"></p>
      <p>Both simulations here use equal travel and keep both mechanical paths. No weight or cost saving has been shown.</p>
      ${source('single-motor.md','Check the energy comparison')}
    </div>
  </details>`;
}
function mountEqual(){
  const kg=$('#equal-kg'),sign=$('#equal-sign'),svg=$('.equal-panel svg');
  function update(){
    const set=data['equal-motion'].cases[kg.value][sign.value];
    const {before,after}=data['single-motor'][kg.value][sign.value];
    const joules=v=>Math.round(v).toLocaleString('en-US')+' J';
    $('#motor-note').textContent=`Battery use rose ${Math.round(100*(after.batteryJ/before.batteryJ-1))}% for the same half-metre climb, from ${joules(before.batteryJ)} to ${joules(after.batteryJ)}. Total winding heat rose from ${joules(before.copperJ)} to ${joules(after.copperJ)}.`;
    const x=t=>41+68*(t-1),y=v=>135-Math.abs(v)*1.22;
    const line=(rows,colour,dash)=>`<polyline fill="none" stroke="${colour}" stroke-width="2.6"
      stroke-dasharray="${dash}" stroke-linejoin="round"
      points="${rows.map(([t,v])=>x(t)+','+y(v)).join(' ')}"/>`;
    const turn=sign.value==='1';
    svg.innerHTML=`${turn?`<rect x="${x(1.5)}" y="30" width="68" height="105" fill="#e6eef4"/>
      <text x="${x(2)}" y="19" text-anchor="middle">Turn</text>`:''}
      ${[0,40,80].map(v=>`<path d="M41 ${y(v)}H313" stroke="#c7d6dc"/>
        <text x="35" y="${y(v)+4}" text-anchor="end">${v} N</text>`).join('')}
      ${[1,2,3,4,5].map(t=>`<text x="${x(t)}" y="155" text-anchor="middle">${t} s</text>`).join('')}
      ${line(set.before,'#99501f','5 3')}${line(set.after,'#11645a','none')}`;
    $('#equal-note').textContent=turn?
      `Travel differed by up to ${set.gap.toFixed(1)} mm between sides. Forcing equal travel reduced peak tilt by ${Math.round(100*(1-set.newTilt/set.oldTilt))}%. The largest tension difference rose from ${set.oldGap.toFixed(1)} to ${set.newGap.toFixed(1)} N.`:
      'On the straight climb, both sides moved together even when free to move separately. The two curves overlap at zero to the precision shown.';
  }
  kg.onchange=sign.onchange=update;
  update();
}
function solePanel(){
  return `<section class="sole-study">
    <div class="line"><h3>Would the feet touch down?</h3>${source('sole-return.md','Floor check')}</div>
    <p id="sole-ground"></p>
    <label>Body drawing <select id="sole-profile">${data['rig-profiles'].profiles.map(p=>
      `<option value="${esc(p.id)}" ${p.id==='middle'?'selected':''}>${esc(p.label)}</option>`).join('')}</select></label>
    <div id="sole-result" aria-live="polite"></div>
    <p class="fine">The line marks a hypothetical floor at the starting soles. Each picture shows the lower foot at its lowest point on return. The simulation applies no floor force, so a crossing shows where its motion would need to change.</p>
    <div id="floor-result"></div>
  </section>`;
}
function drawFloor(response){
  const when=response.times.map(t=>t.toFixed(3)).join(' or ');
  $('#floor-result').innerHTML=`<div class="line"><h3>What if the floor pushes back?</h3>${source('floor-response.md','Simulation')}</div>
    <p>We tested the middle drawing only. The existing controller treats ground support as a fault. With standing legs, all ${response.stops} runs stopped before the final hold at ${when} s. With the step held, all ${response.stepHolds} finished in the air. Landing remains open.</p>`;
}
function drawSoles(kg){
  const p=data['sole-return'][kg][$('#sole-profile').value];
  $('#sole-ground').textContent=`The original ground stayed at least ${p.ground.toFixed(1)} mm below the standing feet. Moving the floor up to the starting soles makes leg position matter.`;
  const response=data['floor-response']?.[kg];
  if(response)drawFloor(response);
  const foot=(key,title)=>{
    const y=p.minimum[key],amount=Math.abs(y).toFixed(1)+' mm '+(y<0?'below':'above');
    const shape=p.outlines[key].map(([x,h])=>(150+x)+','+(156-h)).join(' ');
    return `<figure><figcaption>${title}</figcaption>
      <svg viewBox="0 0 300 190" role="img" aria-label="${title}, ${amount} the hypothetical floor">
        <rect x="0" y="156" width="300" height="34" fill="#dfe9e9"/>
        <polygon points="${shape}" fill="${y<0?'#e3bea1':'#acd8cd'}" stroke="${y<0?'#924815':'#11645a'}" stroke-width="2"/>
        <path d="M0 156H300" stroke="#254158" stroke-width="2.5" stroke-dasharray="9 4"/>
      </svg><b>${amount}</b></figure>`;
  };
  $('#sole-result').innerHTML=`<div class="sole-pair">${foot('stand','Standing legs')}${foot('left-step','Left step')}</div>
    <p>With standing legs the soles crossed that level between ${p.cross[0].toFixed(2)} and ${p.cross[1].toFixed(2)} seconds. With the step held, they stayed above it.</p>`;
}
function tripEnergy(kg,interrupted){
  const e=data['return-energy']?.[kg];
  if(!e)return '';
  const stat=(label,value)=>`<div><span>${label}</span><strong>${value.toFixed(1)} J</strong></div>`;
  const title=interrupted?'Three seconds after the interruption':'Does going down recharge the battery?';
  const values=interrupted?
    stat('Brakes, normal trip',e.normalBrake)+stat('Brakes, interrupted',e.brake)+stat('Battery used, interrupted',e.lossNet):
    stat('Brake release',e.stages[0])+stat('Recovered while lowering',-e.stages[1])+
    stat('Settling',e.stages[2])+stat('Braking and hold',e.stages[3]);
  const note=interrupted?
    'Both runs cover the same three seconds. The interrupted model moves less and keeps the electronics powered. This comparison uses the 0.25 ms simulation.':
    `The battery gained charge while the target moved down. Settling alone used more than that gain. From brake release through the final hold, the return used <b>${(e.net+e.stages[3]).toFixed(1)} J net</b> across both drives.`;
  return `<div class="line"><h3>${title}</h3>${source('return-energy.md','Energy check')}</div>
    <div class="geared-stats">${values}</div><p class="fine">${note}</p>`;
}
function chargeView(){
  if(!data['charge-replay'])return '';
  const options=data['charge-replay']['60'].control.map(({percent})=>
    `<option value="${percent}" ${percent===96?'selected':''}>${percent}%</option>`).join('');
  return `<section class="charge-view">
    <div class="line"><h3>What if the battery starts nearly full?</h3>${source('charge-replay.md','Replay')}</div>
    <label>Starting charge <select id="charge-start">${options}</select></label>
    <p id="charge-outcome" aria-live="polite"></p>
    <p class="fine">This separate check keeps the recorded power demand fixed. The trip above starts near 80% charge. Changing this setting leaves its motion and energy figures unchanged.</p>
  </section>`;
}
function stopComparison(){
  const study=data['lower-stop'],rows=study.rows;
  const check=data['lower-stop-fine'];
  const result=check.gridAgreement===null?'The finer 32 Nm run timed out.':
    check.gridAgreement?'Halving the time step changed the 32 Nm drop by '+check.pair.dropDifferenceMm.toFixed(2)+' mm.':
    'The 32 Nm comparison failed at least one check across time steps.';
  const [early,late]=data['floor-interrupt'].rows,refined=data['floor-refine'];
  const {original,trial}=data['floor-line'];
  const {faster,original:slower,commonS}=data['floor-ramp'];
  const moving=data['late-floor'],motion=data['free-motion'].rows;
  const end=Math.round(1/study.displayStepS);
  const labels=['Original',...rows.slice(1).map(r=>r.limitNm+' Nm')];
  const styles=['pulse-shared','pulse-separate','pulse-mid'];
  const max=50*Math.ceil(Math.max(...rows.map(r=>r.dropMm))/50);
  const y=mm=>14+114*mm/max;
  const lines=rows.map((r,i)=>{
    const points=r.dropSeriesMm.slice(0,end+1).map((mm,t)=>[42+280*t/end,y(mm).toFixed(2)].join(','));
    return `<polyline class="${styles[i]}" stroke="currentColor" stroke-width="2.6" stroke-dasharray="${['none','7 4','2 3'][i]}" fill="none" points="${points.join(' ')}"/>`;
  });
  return `<details class="source-list" id="stop-comparison">
    <summary>How far did the model drop after interruption?</summary>
    <p>The 120 kg model carried 30 kg of simulated equipment. Electrical power stayed on.</p>
    <p><strong>Moving down with ${moving.original.start.gapMm.toFixed(2)} mm underfoot</strong> · Both original runs reached the floor and ended at zero line pull.</p>
    <div class="line fine"><span>Original · time to zero pull</span><b>${(1000*moving.original.end.afterS).toFixed(1)} ms</b></div>
    <div class="line fine"><span>Faster · time to zero pull</span><b>${(1000*moving.faster.end.afterS).toFixed(1)} ms</b></div>
    <p><strong>Latest calculation</strong> · Using average velocity before touchdown kept the energy error within the limit. Both runs still stopped at the traction limit, with ${motion.original.mean.end.pullN.toFixed(2)} and ${motion.faster.mean.end.pullN.toFixed(2)} N per line left. We cannot tell whether the feet regain stable support.</p>
    ${source('free-motion.md','See what changed before touchdown')}
    ${source('contact-work.md','Compare the earlier line calculations')}
    ${source('late-floor.md','See what happened after touchdown')}
    <p><strong>Nearly stationary one second earlier</strong> · The original response lost tension after touchdown. With a faster response the feet stayed above the floor for three seconds.</p>
    <div class="line fine"><span>Starting clearance</span><b>${faster.start.gapMm.toFixed(2)} mm</b></div>
    <div class="line fine"><span>Closest with faster braking</span><b>${faster.closest.gapMm.toFixed(2)} mm</b></div>
    <p>Peak pull per line increased from ${Math.round(slower.commonPeakN)} to ${Math.round(faster.commonPeakN)} N over the first ${Math.round(1000*commonS)} ms. The original run ended there.</p>
    ${source('floor-ramp.md','Compare the braking times')}
    <p><strong>Farther from the floor</strong> · These separate runs changed the braking limit during descent. Ground contact was disabled.</p>
    <figure class="pulse-chart">
      <figcaption>Drop in the first second (mm)</figcaption>
      <svg viewBox="0 0 334 157" role="img" aria-label="Drop in millimetres over one second. Downward on the chart means farther below the starting height.">
        ${[0,max/2,max].map(mm=>`<text x="35" y="${y(mm)+4}" text-anchor="end">${mm}</text><path stroke="#cddee5" d="M42 ${y(mm)}h280"/>`).join('')}
        ${[0,.5,1].map(t=>`<text y="150" text-anchor="middle" x="${42+280*t}">${t} s</text>`).join('')}
        ${lines.join('')}
        <path id="stop-marker" stroke="#243c50" d="M0 9V132"/>
      </svg>
      <label for="stop-time">Time after interruption · <output id="stop-readout" for="stop-time"></output></label>
      <input id="stop-time" type="range" min="0" max="${end}" value="${end/2}" step="1">
      <div>${rows.map((r,i)=>`<b class="${styles[i]}">${labels[i]}</b><span data-drop="${i}"></span>`).join('')}</div>
    </figure>
    <p><strong>Largest drop over three seconds</strong></p>
    ${rows.map((r,i)=>`<div class="line fine"><span>${labels[i]}</span><b>${r.dropMm.toFixed(1)} mm</b></div>`).join('')}
    <p>${rows.every(r=>r.passed)?'All three settled in this simulation.':'One or more runs failed the model checks.'} ${result} The finer 40 Nm run timed out before interruption. These results cannot verify real braking.</p>
    ${source('lower-stop.md','See motion, forces and limitations')}
    <p><strong>With the original timing and the floor present, both runs failed the energy check.</strong> The earlier interruption started with ${early.start.gapMm.toFixed(0)} mm under the feet. The later one started with ${late.start.gapMm.toFixed(1)} mm. The later run ended ${((late.endS-late.eventS)*1000).toFixed(0)} ms after interruption when line pull reached zero. Neither run gives a reliable landing force.</p>
    <p>Halving the time step roughly halved both errors. The model still lost tension on the finer grid.</p>
    <div class="line fine"><span>Energy error limit</span><b>${refined.bodyLimitJ.toFixed(3)} J</b></div>
    ${refined.rows.map((r,i)=>`<div class="line fine"><span>${i?'Near the floor':'Earlier in descent'}</span><b>${r.bodyErrorJ.toFixed(5)} J</b></div>`).join('')}
    <p><strong>Why did the pull disappear?</strong> After touchdown the drive fed out line faster than the distance between its ends grew. The simulated damping cancelled the pull while the line was still stretched by ${trial.end.extensionMm.toFixed(2)} mm.</p>
    <p>Changing how the simulation applies line force reduced the largest energy error near the floor from ${Math.abs(original.peak.errorJ).toFixed(5)} to ${Math.abs(trial.peak.errorJ).toFixed(5)} J. It still exceeded the limit. Both calculations lost tension ${(trial.windowS*1000).toFixed(2)} ms after contact.</p>
    ${source('floor-line.md','Compare the two calculations')}
    ${source('floor-refine.md','See the smaller time step test')}
    ${source('floor-interrupt.md','Read the original test')}
    ${source('return-clearance.md','Compare the two moments on the way down')}
  </details>`;
}
function mountStop(){
  const slider=$('#stop-time'),study=data['lower-stop'];
  slider.oninput=()=>{
    const i=Number(slider.value);
    $('#stop-marker').setAttribute('transform',`translate(${42+280*i/slider.max} 0)`);
    $('#stop-readout').textContent=(i*study.displayStepS).toFixed(3)+' s';
    study.rows.forEach((r,j)=>$(`[data-drop="${j}"]`).textContent=r.dropSeriesMm[i].toFixed(1)+' mm');
  };
  slider.oninput();
}
function returnPanel(){
  return `<details class="source-list trip-panel"><summary>See the return trip</summary>
    <div class="return-grid"><figure class="pulse-chart"><figcaption>Height above the supported start</figcaption>
      <svg viewBox="0 0 334 157" role="img" aria-label="Height of the centre of mass during one virtual climb and return"></svg>
      <div><b class="pulse-shared">Simulated height</b><b class="pulse-separate">Return target</b></div>
      <label>Time<input id="trip-time" type="range" min="0" step="1"></label>
      <output for="trip-time trip-kg"></output>
    </figure><div>
    <label>Wearer <select id="trip-kg"><option value="60">60 kg</option><option value="120">120 kg</option></select></label>
    <label class="loss-choice"><input id="trip-loss" type="checkbox"> Interrupt the drives on the way down</label>
    <p id="trip-note" aria-live="polite"></p>
    <p>Both runs use 30 kg of assumed gear. The model stays supported throughout. Ground contact is disabled. Landing and physical fit are open.</p>
    <div id="trip-doc"></div></div></div>
    <section id="trip-energy" aria-live="polite"></section>
    ${chargeView()}
    ${solePanel()}
  </details>`;
}
function mountReturn(){
  const panel=$('.trip-panel'),mass=$('#trip-kg'),slider=$('#trip-time');
  const svg=panel.querySelector('svg'),out=panel.querySelector('output');
  const charge=$('#charge-start');
  function drawCharge(){
    if(!charge)return;
    const rows=data['charge-replay'][mass.value][$('#trip-loss').checked?'loss':'control'];
    const r=rows.find(x=>x.percent===Number(charge.value));
    const phase=r.phase==='ascent'?'before the return':'on the way down';
    $('#charge-outcome').textContent=r.time===null?
      'The virtual battery accepted the full power history at this starting charge.':
      `The model could no longer accept all the returning power ${r.time.toFixed(3)} s into the trip, ${phase}. Across the recorded trip, at least ${(Math.floor(r.missing*10)/10).toFixed(1)} J would need another destination.`;
  }
  if(charge)charge.onchange=drawCharge;
  function update(){
    drawCharge();
    const r=data['return-trip'][mass.value],loss=data['descent-loss'][mass.value];
    const interrupted=$('#trip-loss').checked;
    panel.querySelector('.sole-study').hidden=interrupted;
    $('#trip-energy').innerHTML=tripEnergy(mass.value,interrupted);
    if(!interrupted)drawSoles(mass.value);
    const rows=interrupted?r.plot.filter(p=>p[0]<loss.triggerS)
      .concat(loss.plot.map(([t,drop])=>[loss.triggerS+t,null,loss.startMm-drop])):r.plot;
    const target=interrupted?r.plot.filter(p=>p[0]>=loss.triggerS):r.plot.filter(p=>p[0]>=r.returnS);
    panel.querySelector('.pulse-separate').textContent=interrupted?'Planned trip':'Return target';
    svg.setAttribute('aria-label',interrupted?'Simulated height with a drive interruption during descent':'Simulated height for a complete return trip');
    const x=t=>48+t*12,y=v=>127-v*.2;
    const line=(series,i)=>series.map(row=>x(row[0])+','+y(row[i])).join(' ');
    const times=[0,5,10,15,20];
    svg.innerHTML=`<path d="M48 27H320 M48 77H320 M48 127H320" stroke="#c7d6dc" fill="none"/>
      ${[0,250,500].map(h=>`<text x="42" y="${y(h)+4}" text-anchor="end">${h/10} cm</text>`).join('')}
      ${times.map(t=>`<text x="${x(t)}" y="151" text-anchor="middle">${t} s</text>`).join('')}
      <polyline fill="none" stroke="#99501f" stroke-dasharray="5 3" stroke-width="2" points="${line(target,interrupted?2:1)}"/>
      ${interrupted?`<path d="M${x(loss.triggerS)} 22V132" stroke="#99501f" stroke-dasharray="2 3"/>
        <text x="${x(loss.triggerS)}" y="15" text-anchor="middle" fill="#99501f">Drives off</text>`:''}
      <polyline fill="none" stroke="#11645a" stroke-width="2.6" points="${line(rows,2)}"/>
      <path data-time stroke="#485e70" d="M0 12V133"/>
      <circle data-position r="4.5" fill="#11645a" stroke="white" stroke-width="1.5"/>`;
    slider.max=rows.length-1;
    slider.value=slider.max;
    slider.oninput=()=>{
      const [t,target,h]=rows[Number(slider.value)];
      svg.querySelector('[data-time]').setAttribute('transform',`translate(${x(t)},0)`);
      svg.querySelector('[data-position]').setAttribute('transform',`translate(${x(t)},${y(h)})`);
      out.textContent=`${t.toFixed(2)} s / ${(h/10).toFixed(1)} cm`+
        (interrupted?(t>=loss.triggerS?` / Drop ${((loss.startMm-h)/10).toFixed(1)} cm`:''):
          t>=r.returnS?` / Target ${(target/10).toFixed(1)} cm`:'');
    };
    slider.oninput();
    $('#trip-doc').innerHTML=source(interrupted?'descent-loss.md':'return-trip.md','Read the results and limits');
    if(interrupted){
      const evidence=loss.verified?'Two simulation steps agree.':'The comparison remains unresolved.';
      const coarse=loss.coarseFailed?' The coarsest run failed an energy check.':'';
      $('#trip-note').textContent=`With immediate detection, the model dropped up to ${(loss.dropMm/10).toFixed(1)} cm. The simulation ends three seconds after the interruption. ${evidence}${coarse}`;
      return;
    }
    const note=r.tension.meetsOldLimit?'':` Line tension started at ${Math.round(r.tension.startN)} N, below the older ${r.tension.oldLimitN} N threshold.`;
    $('#trip-note').textContent=`The model dipped ${Math.abs(r.minRiseMm).toFixed(1)} mm below its start, then settled ${Math.abs(r.returnErrorMm).toFixed(1)} mm below it.${note}`;
  }
  mass.onchange=update;
  $('#trip-loss').onchange=update;
  $('#sole-profile').onchange=()=>drawSoles(mass.value);
  update();
}
function projectSteps(){
  const next=b.tasks.find(t=>['Active','Next'].includes(t.state));
  return `<div class="motion-links"><a class="primary" href="/cad/index.html">Open 3D assembly ${icon('arrow')}</a>${source('assembly.md','Design notes')}</div>
    <a href="/cad/index.html"><img width="100%" src="/cad/preview.png" alt="Inspect the rear hip carrier and compare R2 with the previous frame"></a>
    <ol class="roadmap" aria-label="Project milestones">
      <li><b>R2 hip assembly</b><span>The equipment is 664 mm wide, down from 1,459 mm. The new layout clears the body and garment in 34 sampled poses. Balance and wall support are unresolved.</span></li>
      <li><b>Weight and cost</b><span>The retained estimates add up to 23.67 kg before the new carrier and line hardware. The $2,900.22 comparison includes past spending. Installed cost is unknown.</span></li>
      <li class="now"><b>Next</b><span>${esc(next?.title||'Scheduled design review stopped')}</span></li>
    </ol>`;
}
function turnChart(key){
  const v=data['turn-travel'].matched[key];
  const rows=[['Equal movement',v.errorMm],['Adjusted start',v.bestBiasMm],['Best fixed ratio',v.freeRatioMm]];
  return `<p>Median of the largest distance errors per side in each of ${v.n} one-second windows. Shorter bars mean closer agreement.</p>
    ${rows.map(([name,measure])=>`<div class="turn-bar"><span>${name}</span>
      <svg aria-hidden="true" viewBox="0 0 60 8" preserveAspectRatio="none"><rect width="60" height="8" fill="#edf2f5"/><rect width="${measure.median}" height="8" fill="#246d79"/></svg>
      <b>${measure.median.toFixed(1)} mm</b></div>`).join('')}
    <p>Even choosing the ratio and starting difference separately for every window leaves a worst error of ${v.freeRatioMm.max.toFixed(1)} mm per side. This measures geometry only.</p>`;
}
function pulseCurve(kg,mode){
  const find=name=>data[name].plots.find(r=>r.kg===kg&&r.mode===mode).values;
  const old=find('pulse-response'),raised=find('raised-response'),high=find('high-response');
  const limit=Math.ceil(Math.max(high.at(-1)[0],raised.at(-1)[0],old.at(-1)[0],4));
  const x=s=>16+(s-1.5)*300/(limit-1.5),y=v=>148-600*v;
  const line=(values,color,dash)=>{
    const [s,v]=values.at(-1);
    const points=values.map(([s,v])=>x(s).toFixed(2)+','+y(v).toFixed(2)).join(' ');
    return `<polyline fill="none" stroke="${color}" stroke-dasharray="${dash}" stroke-width="3" points="${points}"/>
      <circle cx="${x(s)}" cy="${y(v)}" r="4" fill="${color}"/>`;
  };
  const which=r=>r.kg===kg&&r.mode===mode&&r.sign===1;
  const row=data['high-response'].rows.find(r=>which(r)&&r.dt===.00025);
  const pair=data['high-response'].pairs.find(which);
  const fault=v=>'Tilt fault at '+v.toFixed(3)+' s';
  const result=pair.passed?'Passed both steps':row.passed?'Steps disagree':row.tripS!==null?fault(row.tripS):row.executed?'Did not settle':'Stopped early';
  return `<figure class="pulse-chart">
    <figcaption>Simulated tilt over time</figcaption>
    <svg viewBox="0 0 332 179" role="img" aria-label="Original pull points. ${fault(old.at(-1)[0])}. 10 cm higher. ${fault(raised.at(-1)[0])}. 45 cm higher. ${result}.">
      <rect x="16" y="28" width="${x(2.5)-16}" height="120" fill="#e7eef4"/>
      <path d="M16 148H316 M${x(2.5)} 28V148" fill="none" stroke="#8498a7"/>
      <path d="M16 28H316" stroke="#a14c25" stroke-dasharray="3 3"/>
      <text x="16" y="17" fill="#924018">Tilt limit · 0.2 rad</text>
      <text x="16" y="168">1.5 s</text><text x="316" y="168" text-anchor="end">${limit} s</text>
      ${line(old,'#99501f','6 3')}${line(raised,'#695495','2 3')}${line(high,'#11645a','none')}
    </svg>
    <div>
      <b class="pulse-separate">Original</b><strong>${fault(old.at(-1)[0])}</strong>
      <b class="pulse-mid">+10 cm</b><strong>${fault(raised.at(-1)[0])}</strong>
      <b class="pulse-shared">+45 cm</b><strong>${result}</strong>
    </div>
  </figure>`;
}
function clearanceResult(kg,probe){
  const report=data['line-clearance'], item=report.cases[kg], i=report.probes.indexOf(probe);
  const rows=item.reference.rows;
  const n=item.reference.windows;
  return `<p>One climber, two recordings. We could use parts of ${n} of ${report.scheduled} one-second intervals. Only ${item.reference.complete} were complete.</p>
    <p>Intervals with a line or support within ${probe} mm of an arm or hand marker segment</p>
    <div class="gap-legend"><span>Line alone</span><span>With straight support</span></div>
    ${rows.map((r,j)=>{
      const counts=[r.windows[i],item.linked.rows[j].windows[i]];
      return `<div class="gap-row"><strong>${j?'+'+r.height/10+' cm':'Original'}</strong>
        ${counts.map((v,k)=>`<div aria-label="${k?'With support':'Line alone'}"><svg aria-hidden="true" viewBox="0 0 ${n} 8" preserveAspectRatio="none"><rect width="${v}" height="8"/></svg><b>${v} / ${n}</b></div>`).join('')}</div>`;
    }).join('')}
    <p>This earlier marker check used the fixture centres. The newer waist comparison uses the actual line ends. A straight support back to the waist occupies much of the space it leaves. These gaps are comparisons only. Missing motion and body thickness remain unknown.</p>`;
}
function routeGapResult(probe){
  const cases=data['end-routes'];
  const count=(kg,i)=>cases[kg].rows[i].within[probe];
  return cases['60'].rows.map((r,i)=>{
    const mm=Math.min(...r.armGapMm,...cases['120'].rows[i].armGapMm);
    return `<div class="route-gap-row">
      <b>${i?'Longer':'Shorter'} route · ${(r.longMm/1000).toFixed(2)} m per side</b>
      <div class="waist-count"><span>Closest arm gap</span><b>${mm.toFixed(1)} mm</b></div>
      <div class="waist-count"><span>60 kg start</span><b>${count(60,i)} flagged</b></div>
      <div class="waist-count"><span>120 kg start</span><b>${count(120,i)} flagged</b></div>
    </div>`;
  }).join('');
}
function routeGapPanel(){
  const starts=data['high-start'];
  return `<details class="source-list route-gap-panel"><summary>How close do the two routes come to the arms?</summary>
    <p>Only two of 252 bends avoided crossings. Both reach 50 cm behind the waist centre. The lengths below are the longest for each route across the body drawings.</p>
    <label>Flag arm gaps up to<select id="route-probe">
      ${[5,10,20,30].map((v,i)=>`<option value="${i}"${i===1?' selected':''}>${v} mm</option>`).join('')}
    </select></label>
    <div id="route-gap-result" aria-live="polite">${routeGapResult(1)}</div>
    <p>Each count covers 100,984 drawings from two climbs by one person. These gaps show how little room remains for thickness or movement. The thresholds are comparison tools.</p>
    <p>The separate balance model settled in ${starts.filter(r=>r.ready).length} of ${starts.length} starts with the higher points. It assumes the supports add no mass or flex.</p>
    ${source('end-routes.md','See the route comparison')}
    ${source('high-start.md','See the startup checks')}
  </details>`;
}
function locationResult(height,field){
  const {cases,scenes}=data['pull-locations'];
  const rows=kg=>cases[kg].filter(r=>r.rise===height);
  const left=rows(60),right=rows(120),n=value=>value.toLocaleString('en-US');
  return `<p>Number of drawings flagged out of ${n(scenes)} at each start. Width is the distance between the two points, rounded to the nearest centimetre.</p>
    <div class="point-count"><b>Width</b><b>60 kg</b><b>120 kg</b></div>
    ${left.map((r,i)=>`<div class="point-count${height===300&&r.out===0?' previous':''}"><span>${Math.round(r.spanMm/10)} cm</span>
      <span>${n(r[field])}</span><span>${n(right[i][field])}</span></div>`).join('')}`;
}
function locationPanel(){
  if(!data['pull-locations'])return '';
  const {cases}=data['pull-locations'], c=data['pull-occupancy'];
  return `<details class="source-list location-panel"><summary>Why move the pull points?</summary>
    <p>At the 60 kg start, all twelve supports crossed an arm in ${c['60'].everyPath.scenes} drawings. In ${c['60'].blocked} of those, a pull point itself touched or entered the arm. The 120 kg result was similar.</p>
    <div class="pulse-choices">
      <label>Height above waist<select id="point-height">
        ${[...new Set(cases['60'].map(r=>r.rise))].map(h=>`<option value="${h}"${h===300?' selected':''}>${h/10} cm</option>`).join('')}
      </select></label>
      <label>Count drawings with<select id="point-probe">
        <option value="hits">Contact</option><option value="within10">Gap up to 1 cm</option><option value="within30">Gap up to 3 cm</option>
      </select></label>
    </div>
    <div id="point-result" aria-live="polite">${locationResult(300,'hits')}</div>
    <p>Orange marks the earlier position. Try 45 cm to see the narrowest clear pair. This checks the points alone. Open the support comparison to see what crosses on the way there.</p>
    ${source('pull-locations.md','Compare positions')}
    ${source('pull-occupancy.md','How the points were checked')}
  </details>`;
}
function bendResult(i,height=450){
  const cases=data['high-paths'][height], [[belt,bend]]=data['bent-support'].preview[i];
  const pull=cases['120'].right;
  const point=([x,y,z])=>[220+z*.77+.24*x,386-.69*y];
  const {back,up,out}=cases['120'].rows[i];
  const original=point([bend[0]-out,bend[1]-up,bend[2]+back]);
  const [a,b,c]=[belt,bend,pull].map(point);
  const n=x=>x.toLocaleString('en-US');
  const rows=['60','120'].map(kg=>{
    const d=cases[kg],r=d.rows[i];
    return `<div class="waist-count"><span>${kg} kg start</span><b>${n(r.hits)} of ${n(d.scenes)}</b></div>`;
  });
  const full=Object.entries(cases).map(([kg,d])=>
    `<div class="waist-count"><span>${kg} kg start</span><b>${n(d.rows[i].complete)} of ${n(d.matched)}</b></div>`);
  const last=Object.values(cases).map(c=>c.rows[i].segments[2]);
  const mark=b.map((v,k)=>.25*v+.75*c[k]);
  return `<svg role="img" aria-label="One side of the virtual support. The pull point is ${height/10} cm above waist level." viewBox="0 0 490 457">
    <path d="M${a} L${original} L${c}" fill="none" stroke="#9db1c2" stroke-width="5" stroke-dasharray="10 9"/>
    <path d="M${a} L${b}" fill="none" stroke="#006c74" stroke-width="10"/>
    <path d="M${b} L${c}" fill="none" stroke="#006c74" stroke-width="10"/>
    <path d="M${mark} L${c}" fill="none" stroke="#ae461f" stroke-width="13"/>
    ${[a,b,c].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="11" fill="white" stroke="#16364b" stroke-width="5"/>`).join('')}
    <text x="${a[0]}" y="443">Waist</text><text x="${c[0]}" y="${c[1]-28}">Pull point</text>
    <text x="${b[0]-26}" y="${b[1]-29}">Bend</text>
  </svg>
  <p>Drawings where a support crossed an arm or hand</p>
  ${rows.join('')}
  <p>The orange section was involved in ${n(last[0])} and ${n(last[1])} of those crossings, respectively.</p>
  <p>Body crossings when we include the wall and free lines</p>
  ${full.join('')}`;
}
function bendPanel(){
  const {rows,best}=data['high-paths']['450']['60'];
  return `<details class="source-list bend-panel"><summary>Why did the earlier twelve routes fail?</summary>
    <p>The dashed line shows the route through the original lower point. Orange marks the last quarter of the section leading to the pull point.</p>
    <label>Pull point height<select id="bend-height">
      <option value="450">45 cm above waist</option><option value="300">30 cm above waist</option>
    </select></label>
    <label>Bend position<select id="bend-option">
      ${rows.map((r,i)=>`<option value="${i}"${i===best?' selected':''}>${r.back/10} back · ${r.up/10} up · ${r.out/10} out (cm)</option>`).join('')}
    </select></label>
    <div id="bend-result" aria-live="polite">${bendResult(best)}</div>
    <p>We checked 13 body shapes across 7,768 frames from one climber. Only a subset could be placed at the virtual wall. Both checks use lines with zero thickness.</p>
    ${source('high-paths.md','See the complete path check')}
    ${source('fixed-bends.md','See the wider comparison')}
    ${source('arm-gaps.md','Why the counts changed')}
    ${source('endpoint-review.md','Check the corrected line ends')}
  </details>`;
}
function waistDrawing(option){
  const {preview:p,rear}=data['waist-route'];
  const links=option===0?p.side[2]:p.rear[option-1];
  const crosses=links.some(l=>l.crosses);
  const summary=crosses?'Link crosses the forearms':'No forearm crossing while standing';
  const number=n=>n.toLocaleString('en-US');
  return `<svg role="img" aria-label="Top view of the belt, both forearms and the two links. ${summary}." viewBox="-440 -195 880 566">
    <ellipse cx="0" cy="0" rx="${p.rx}" ry="${p.rz}" fill="#d5e5ea" stroke="#214057" stroke-width="19"/>
    <text x="0" y="11">Waist</text>
    ${p.shapes.map((points,i)=>`<polygon points="${points.map(a=>a.join(',')).join(' ')}" fill="#e6c9ad" stroke="#79583d" stroke-width="5"/>
      <text x="${i?300:-300}" y="-107">Arm</text>`).join('')}
    ${links.map(l=>`<g stroke="${l.crosses?'#ba3720':'#006c74'}" stroke-width="15" stroke-linecap="round">
      <line x1="${l.a[0]}" y1="${l.a[1]}" x2="${l.b[0]}" y2="${l.b[1]}"/>
      <circle cx="${l.b[0]}" cy="${l.b[1]}" r="13" fill="white"/></g>`).join('')}
    <text x="0" y="327">Back</text>
  </svg>
  <strong>${summary}</strong>
  <p>Drawings with a crossing during movement</p>
  ${['60','120'].map(kg=>{
    const c=rear[kg], hits=c.hits[option];
    return `<div class="waist-count"><span>${kg} kg start</span><b>${number(hits)} of ${number(c.scenes)}</b></div>`;
  }).join('')}
    <div class="pitch-check"><strong>Could the wall balance the pull?</strong>
      <p>Height of the push needed relative to the centre of mass. The model permits up to ${Math.round(data['rear-start']['60'].height*100)} cm above or below.</p>
      ${['60','120'].map(kg=>{
        const c=data['rear-start'][kg], need=c.need[Math.max(0,option-1)];
        const outside=Math.abs(need)>c.height;
        return `<div class="waist-count"><span>${kg} kg start</span><b class="${outside?'outside':''}">${Math.round(Math.abs(need)*100)} cm ${need<0?'below':'above'} · ${outside?'Too far':'Within range'}</b></div>`;
      }).join('')}
      ${option===4 && ['60','120'].every(kg=>!data['rear-start'][kg].ready)?'<p>Both simulations kept rotating. We stopped before the climb.</p>':'<p>This checks one standing pose. Being within range alone cannot confirm balance.</p>'}
    </div>`;
}
function waistPanel(){
  return `<details class="source-list waist-path"><summary>Why did the rear layout fail?</summary>
    <p>Looking down at a standing drawing, the side links run through the arms. Move the links toward the back to compare the replay results.</p>
    <label>Virtual path<select id="waist-option">
      <option value="0">Original side links</option><option value="1">Rear belt, same outer points</option>
      <option value="2">10 cm back</option><option value="3">20 cm back</option><option value="4" selected>30 cm back</option>
    </select></label>
    <div id="waist-result" aria-live="polite">${waistDrawing(4)}</div>
    <p>We rechecked all five paths with the simulated line ends. No retained drawing changed its overall crossing result.</p>
    ${source('rear-start.md','Check the startup results')}
    ${source('waist-route.md','See all paths and coverage')}
  </details>`;
}
function shoulderResult(kg){
  const rows=data['shoulder-travel'][kg];
  const items=[['Fixed shoulders','fixed'],['Chest reference','chest'],['Back reference','back']];
  const n=rows.fixed.scenes;
  return `<p>Each bar counts shoulder line crossings in the same ${n} drawings with elbows raised. Each drawing combines one body shape and one moment in the reach.</p>
    <div class="gap-legend"><span>Learned from another climb</span><span>Learned from other moments in this climb</span></div>
    ${items.map(([label,key])=>{
      const pair=key==='fixed'?[rows.fixed]:[rows[key],rows[key+'Within']];
      return `<div class="gap-row"><strong>${label}</strong>
        ${pair.map((v,i)=>`<div aria-label="${key==='fixed'?'Fixed reference':i?'Same climb':'Other climb'}"><svg aria-hidden="true" viewBox="0 0 ${n} 8" preserveAspectRatio="none"><rect width="${v.shoulder}" height="8"/></svg><b>${v.shoulder} / ${n}</b></div>`).join('')}</div>`;
    }).join('')}
    <p>With the back reference, the result swung from zero crossings to ${rows.backWithin.shoulder} just by changing the training movement. The waist path had no crossings in this group. It still has conflicts in other poses.</p>`;
}
function shoulderPanel(){
  return `<details class="source-list shoulder-panel"><summary>Why did we set the shoulder path aside?</summary>
    <p>The shoulder path looked clear in one version of the model. We checked whether that result held up when we changed how the shoulders move.</p>
    <label>Simulation start<select id="shoulder-start"><option value="60">60 kg</option><option value="120">120 kg</option></select></label>
    <div id="shoulder-result" aria-live="polite">${shoulderResult('60')}</div>
    ${source('shoulder-travel.md','See the wrist errors and missing poses')}
  </details>`;
}
function reachResult(kg){
  const r=data['reach-paths'][kg];
  const items=[['Shoulder path',r.shoulder],['Waist path',r.waist]];
  return `<p>We replayed ${r.frames} frames across 13 body drawings. Of ${r.scenes} usable combinations, the counts below show how often a line crossed the drawing.</p>
    ${items.map(([label,count])=>`<div class="turn-bar"><span>${label}</span>
      <svg aria-hidden="true" viewBox="0 0 ${r.scenes} 8" preserveAspectRatio="none"><rect width="${r.scenes}" height="8" fill="#edf2f5"/><rect width="${count}" height="8" fill="#b15922"/></svg>
      <b>${count} / ${r.scenes}</b></div>`).join('')}
    <p>Every shoulder crossing in this replay involved the left hand. Moving the drawn hands about ${Math.round(r.leftMm/10)} cm to the recorded wrist positions removed all crossings, but left the hands detached. The waist path still had conflicts in other poses.</p>`;
}
function routePanel(){
  return `<details class="source-list route-panel"><summary>Does the line cross a raised hand?</summary>
    <h3>Individual reaches</h3>
    <label>Simulation start<select id="reach-kg"><option value="60">60 kg</option><option value="120">120 kg</option></select></label>
    <div id="reach-result" aria-live="polite">${reachResult('60')}</div>
    ${source('reach-paths.md','Check the wrist and shoulder assumptions')}
    <h3>Earlier averaged pose</h3>
    <p>The averaged pose gives a different result. The red ring marks where the line crosses the right hand and thumb in the raised pose.</p>
    <div class="route-pair">${[['stand','Standing'],['elbows-high','Elbows raised']].map(([id,label])=>
      `<figure><canvas width="720" height="560" data-route="${id}" role="img" aria-label="${label}, ${id==='stand'?'no surface crossing':'line crosses right hand and thumb'}"></canvas><figcaption>${label}</figcaption></figure>`).join('')}</div>
    <p>Middle body drawing, 120 kg simulation start. The coloured lines are drawn over the figure. Only the red ring indicates a calculated crossing.</p>
    <p id="route-coverage"></p>
    ${source('torso-routes.md','Compare all 14 paths and limitations')}
  </details>`;
}
function drawRoutes(){
  const m=rigModel, profile=data['rig-profiles'].profiles.find(p=>p.id==='middle');
  const study=data['torso-routes'];
  const panel=$('.route-panel');
  panel.addEventListener('toggle',()=>{
    if(!panel.open||panel.dataset.drawn)return;
    for(const canvas of panel.querySelectorAll('canvas')){
      const id=canvas.dataset.route;
      const pose=id==='stand'?m.standing():data['rig-poses'].poses.find(q=>q.id===id);
      const shape=m.shape(profile,pose), scene=m.figure(shape,64);
      const parts=[...scene.body,...scene.zones.filter(p=>p.name.endsWith('yoke')||p.name==='Chest')];
      const yaw=-.22, w=canvas.width,h=canvas.height,scale=Math.min(w/570,h/735),zoom=.97;
      const meshes=parts.map(p=>m.normals({...p,positions:p.positions.map((v,i)=>{
        const mm=(v-shape.spine.o[i%3])*profile.stature/640;
        return i%3===1?162+(mm-412)*zoom:mm*zoom;
      })}));
      const ctx=canvas.getContext('2d');
      ctx.putImageData(new ImageData(fitRender.draw(meshes,w,h,yaw,0),w,h),0,0);
      const point=([x,y,z])=>[w/2-scale*zoom*(Math.cos(yaw)*x+Math.sin(yaw)*z),h/2-scale*zoom*(y-412)];
      for(const {a,b,marks} of study.preview[id]){
        ctx.lineCap='round';
        ctx.beginPath();ctx.moveTo(...point(a));ctx.lineTo(...point(b));
        ctx.strokeStyle='#ffffff';ctx.lineWidth=11;ctx.stroke();
        ctx.strokeStyle='#006c74';ctx.lineWidth=6;ctx.stroke();
        ctx.fillStyle='#006c74';ctx.beginPath();ctx.arc(...point(a),10,0,2*Math.PI);ctx.fill();
        if(marks.length){
          const mid=marks.reduce((s,f)=>s+f.at,0)/marks.length;
          ctx.beginPath();ctx.arc(...point(m.mix(a,b,mid)),51,0,2*Math.PI);
          ctx.strokeStyle='#fff';ctx.lineWidth=12;ctx.stroke();
          ctx.strokeStyle='#c82b23';ctx.lineWidth=7;ctx.stroke();
        }
      }
    }
    const [lo,hi]=['60','120'].map(kg=>study.elbows[kg].retained);
    $('#route-coverage').textContent='Of 304 recorded frames in this pose group, '+lo+' remained at the 60 kg start and '+hi+' at 120 kg. The recordings have no thumb markers.';
    panel.dataset.drawn='true';
  });
}
function clearancePanel(){
  return `<details class="source-list gap-panel"><summary>Why did the straight supports get in the way?</summary>
    <div class="pulse-choices"><label>Model start
      <select id="gap-person"><option value="60">60 kg</option><option value="120">120 kg</option></select></label>
      <label>Distance to check
      <select id="gap-probe">${data['line-clearance'].probes.map(p=>`<option value="${p}"${p===50?' selected':''}>${p} mm</option>`).join('')}</select></label>
    </div>
    <div id="gap-result" aria-live="polite">${clearanceResult(60,50)}</div>
    ${source('line-clearance.md','See the geometry and missing frames')}
  </details>`;
}
function twistChart(){
  const d=data['twist-response'];
  const {windows,limit}=d;
  const start=windows[0].startS,end=windows.at(-1).endS;
  const x=t=>12+(t-start)*306/(end-start);
  const peak=Math.ceil(100*Math.max(limit,...windows.map(r=>r.spin)))/100;
  const y=v=>147-v*105/peak;
  const bars=windows.map(r=>{
    const width=Math.max(1,x(r.endS)-x(r.startS)-2);
    return `<rect x="${x(r.startS)+1}" y="${y(r.spin)}" width="${width}" height="${147-y(r.spin)}" fill="${r.endS<=14?'#6a8093':'#11645a'}"/>`;
  }).join('');
  const value=v=>v.toFixed(3);
  return `<figure class="twist-chart">
    <figcaption>How long did the twist last?</figcaption>
    <svg viewBox="0 0 332 181" role="img" aria-label="Peak rotation speed before and after the 14 second deadline. The dashed line is the original speed limit.">
      <text x="12" y="16">Peak rotation speed · rad/s</text>
      <path d="M12 147H318" stroke="#8498a7"/>
      ${bars}
      <path d="M${x(14)} 29V150" stroke="#243f52" stroke-dasharray="3 2"/>
      <path d="M12 ${y(limit)}H318" stroke="white" stroke-width="4"/>
      <path d="M12 ${y(limit)}H318" stroke="#a14c25" stroke-width="2" stroke-dasharray="5 3"/>
      <text x="12" y="166">${start} s</text>
      <text x="${x(14)}" y="166" text-anchor="middle">14 s</text>
      <text x="318" y="166" text-anchor="end">${Number(end.toFixed(3))} s</text>
    </svg>
    <p>Each bar shows the highest rotation speed of either segment in one second or the final partial second. The dashed line marks ${value(limit)} rad/s. Green shows extra observation time after the 14 second deadline.</p>
    <div class="waist-count"><span>Before deadline</span><b>${value(d.early.spin)} rad/s</b></div>
    <div class="waist-count"><span>End of replay</span><b>${value(d.late.spin)} rad/s</b></div>
    <p>Peaks over the last three seconds of each period. The model needs a full second within the limits. It first reached that mark at ${end.toFixed(3)} s. The original run still missed the deadline.</p>
    ${source('twist-response.md','See the extended observation')}
  </figure>`;
}
function contactFit(){
  const d=data['contact-fit'];
  function row(kg){
    const moves=Object.values(d.motion[kg]).map(r=>r.raw);
    const bound=Math.min(...moves.map(r=>r.lowerBoundMm[0]));
    return `<tr><th scope="row">${kg} kg</th><td>${d.layouts[kg].maxDepth.toFixed(1)} mm</td><td>≥ ${Math.floor(bound*10)/10} mm</td></tr>`;
  }
  const moves=Object.values(d.motion[60]).map(r=>r.raw);
  const windows=moves.reduce((total,r)=>total+r.windows,0);
  return `<h3>Can the hips turn freely?</h3>
    <p>The simulation kept the contact frame nearly parallel to the wall. If the frame follows a climber’s hips, one corner can move away while another presses in.</p>
    <table class="fit-result"><thead><tr><th scope="col">Wearer</th><th scope="col">Simulated<br>compression</th><th scope="col">Needed for<br>recorded turns</th></tr></thead>
      <tbody>${row(60)}${row(120)}</tbody></table>
    <p>Even the easiest of ${windows.toLocaleString('en-US')} overlapping one-second clips needed more movement than we saw in simulation. These came from one person climbing without the rig. The table compares the simulated maximum with a lower bound for the recorded movement. Actual hardware travel is unknown.</p>
    <p>Keeping the hips square also leaves a fit problem. On all 13 body shapes a straight support to the lower contact crossed an arm in at least one pose.</p>
    ${source('contact-fit.md','Check the motion and arm overlaps')}`;
}
function contactComparison(){
  const two=data['light-pulse-response'].pairs, four=data['wide-contact'].pairs;
  function result(cases,kg){
    const trials=cases.filter(p=>p.kg===kg&&p.sign!==0);
    if(![-1,1].every(sign=>trials.some(p=>p.sign===sign)))return 'Incomplete';
    if(trials.some(p=>p.continuous===false))return 'Lost contact';
    return trials.every(p=>p.passed)?'Passed':'Failed';
  }
  const point=(x,y)=>`<circle cx="${x}" cy="${y}" r="5" fill="#186d79"/>`;
  return `<h3>What changed at the wall?</h3>
    <p>Looking at the wall, each dot is a place where the virtual rig presses against it. We split each central contact into a pair, keeping the same total spring stiffness.</p>
    <svg role="img" aria-label="Two stacked contacts compared with two rows of two contacts, 80 centimetres across" viewBox="0 0 254 120" class="contact-diagram">
      <path d="M62 13V88 M151 13H231V88H151Z" stroke="#96afbb" stroke-dasharray="3 3" fill="none"/>
      ${[62,151,231].map(x=>point(x,13)+point(x,88)).join('')}
      <text x="62" y="57" fill="#344f63" font-size="12" text-anchor="middle" stroke="white" stroke-width="5" paint-order="stroke">Centre</text>
      <text x="191" y="57" fill="#344f63" font-size="12" text-anchor="middle">80 cm</text>
      <g text-anchor="middle" fill="#344f63" font-size="12"><text x="62" y="111">Two points</text><text x="191" y="111">Four points</text></g>
    </svg>
    <table class="contact-result"><thead><tr><th scope="col">Wearer</th><th scope="col">Two points</th><th scope="col">Four points</th></tr></thead>
      <tbody>${[60,120].map(kg=>`<tr><th scope="row">${kg} kg</th><td>${result(two,kg)}</td><td>${result(four,kg)}</td></tr>`).join('')}</tbody></table>
    <p>Both models carried 30 kg of assumed gear. Passing requires both turn directions at both time steps. All four points stayed loaded. The forces came from virtual points. Their supporting frame was absent.</p>
    ${source('wide-contact.md','See the motion and contact checks')}`;
}
function entryComparison(kg,mode){
  const base=data['contact-entry'][kg][mode], changed=data['entry-distance'][kg][mode];
  const top=Math.ceil(Math.max(base.peakN,changed.peakN)/50)*50;
  const shift=changed.shiftMm;
  return `<h3>Changing the starting distance</h3>
    <p>The model moved ${Math.abs(shift).toFixed(1)} mm ${shift>=0?'closer to':'farther from'} the wall and reset tension in both lines. The frame setting stayed the same.</p>
    <div class="entry-pair">
      ${entryPlot(base,'Original start',top)}
      ${entryPlot(changed,'Repositioned',top)}
    </div>
    <p>Both charts show the first half second, sampled every 5 ms. A dot marks the highest force on one row if it occurred in that window. Peaks use the finest time step over four seconds.</p>`;
}
function entryPlot(r,title,top){
  const peakVisible=r.peakMs<=500;
  const spread=r.peakMax-r.peakMin>=.1?` Across time steps the peak ranged from ${r.peakMin.toFixed(1)} to ${r.peakMax.toFixed(1)} N.`:'';
  const path=i=>r.samples.map((p,n)=>(n?'L':'M')+(37+p[0]*.53).toFixed(1)+' '+(124-p[i]/top*108).toFixed(2)).join(' ');
  const outcome=r.continuous?'Held from the start':r.firstMs===null?'Never held':r.firstMs>0?'First met the rule at '+r.firstMs+' ms':'Lost contact or load share';
  return `<figure class="pulse-chart entry-chart">
      <figcaption>${title}<br><span>${outcome}</span></figcaption>
      <svg viewBox="0 0 316 151" role="img" aria-label="Row forces, peak of ${Math.round(r.peakN)} newtons on one row during preparation">
        <path d="M37 16H302 M37 70H302 M37 124H302" stroke="#d0dce1" fill="none"/>
        <text x="31" y="20" text-anchor="end">${top}</text><text x="31" y="74" text-anchor="end">${top/2}</text>
        <text x="31" y="128" text-anchor="end">0</text>
        <text x="37" y="144">0 ms</text><text x="169" y="144" text-anchor="middle">250</text><text x="302" y="144" text-anchor="end">500 ms</text>
        <path d="${path(1)}" fill="none" stroke="#11645a" stroke-width="2.4"/>
        <path d="${path(2)}" fill="none" stroke="#99501f" stroke-width="2.4" stroke-dasharray="6 3"/>
        ${peakVisible?`<circle cx="${37+r.peakMs*.53}" cy="${124-r.peakN/top*108}" r="4" stroke="white" fill="#142f45"/>`:''}
      </svg>
      <div><b class="pulse-shared">Lower row (N)</b><b class="pulse-separate">Upper row (N)</b></div>
      <p><strong>${r.peakN.toFixed(1)} N</strong> peak at ${r.peakMs} ms.${spread}</p>
      <p>${r.lateHold?'Held for the final second at all three time steps.':'The final hold needs review.'}</p>
    </figure>`;
}
function compareEntryFrames(kg,mode){
  const options=[
    ['Adjusted frame',data['entry-distance'][kg][mode]],
    ['Fixed frame',data['fixed-entry'].frame[kg][mode]],
    ['Both fixed',data['fixed-entry'].both[kg][mode]]
  ];
  return `<h3>Can we simplify the frame?</h3>
    <p>All six cases held with one frame and one pair of line attachment positions. The model still resets its distance and line lengths for each case.</p>
    <table class="frame-result" aria-label="Contact during preparation">
      <thead><tr><th scope="col">Layout</th><th scope="col">Contact</th><th scope="col">Min. share</th><th scope="col">Peak</th></tr></thead>
      <tbody>${options.map(([label,r])=>`<tr><th scope="row">${label}</th>
        <td class="${r.continuous?'shift-passed':'shift-separation'}">${r.continuous?'Held':'Failed'}</td>
        <td>${(r.minShare*100).toFixed(1)}%</td><td>${r.peakN.toFixed(1)} N</td></tr>`).join('')}</tbody>
    </table>
    <p>Minimum share is the least either row carried across all three time steps. Peak is the highest force on one row at the finest step.${kg==='90'?' Both fixed layouts are identical at 90 kg.':''}</p>
    ${source('fixed-entry.md','See the fixed frame comparison')}`;
}
function depthResult(kg,mode){
  const variants=kg==='90'?data.midpoint[kg][mode]:{...data['soft-contact'][kg][mode],...data['shared-depth'][kg][mode]};
  const choices=kg==='90'?[['fixed','Fixed'],['predicted','Predicted']]:[['fixed','Fixed'],['translated','Together'],['separate','Separate']];
  const rows=choices.map(([id,label])=>{
    const cells=[-2,0,2].map(mm=>{
      const {status,share}=variants[id][mm];
      const value=status==='passed'?(share*100).toFixed(1)+'%':({separation:'Lost',share:'Low'}[status]||'Check');
      return `<td class="shift-${status}">${value}</td>`;
    });
    return `<tr><th scope="row">${label}</th>${cells.join('')}</tr>`;
  });
  return `${entryComparison(kg,mode)}${compareEntryFrames(kg,mode)}<h3>Starting already balanced</h3>
    <table aria-label="Weakest row share at ${kg} kg with ${mode==='allocated'?25:30} kg of gear">
    <thead><tr><th scope="col">Rows</th><th scope="col">2 mm away</th><th scope="col">Start</th><th scope="col">2 mm closer</th></tr></thead>
    <tbody>${rows.join('')}</tbody></table>`;
}
function depthPanel(){
  if(!data['shared-depth']||!data['soft-contact']||!data['contact-entry']||!data['entry-distance']||!data['fixed-entry'])return '';
  return `<section class="shift-panel depth-panel">
    <h3>Can the model get into position?</h3>
    <p>The virtual body starts with both lines attached. Four points must stay loaded and each row must carry at least 10% of the wall force.</p>
    <div class="pulse-choices">
      <label>Wearer <select id="depth-person"><option value="60">60 kg</option><option value="90">90 kg</option><option value="120">120 kg</option></select></label>
      <label>Gear <select id="depth-load"><option value="allocated">25 kg B</option><option value="reference">30 kg</option></select></label>
    </div>
    <div id="depth-result" aria-live="polite">${depthResult('60','allocated')}</div>
    <p>Each percentage shows the smallest share of wall force carried by either row during a four-second hold. Both time steps had to pass. <b>Low</b> means below 10%. <b>Lost</b> means a point unloaded.</p>
    <p>At 60 and 120 kg we knew the balance position beforehand. At 90 kg we predicted the setting from those two cases. The fixed frame also held at 90 kg.</p>
    ${source('entry-distance.md','Compare both starting distances')}
    ${source('contact-entry.md','See how contact began')}
    ${source('midpoint.md','Check the prediction for 90 kg')}
    ${source('shared-depth.md','Compare the three settings')}
    ${source('soft-contact.md','How the softer model works')}
  </section>`;
}
function shiftTable(kg){
  const grid=data['start-shift'][kg];
  const label={passed:'Held',separation:'Lost',share:'Low'};
  const lines=[-4,-2,-1,-.5,0,.5,1,2,4].map(mm=>{
    const direction=mm<0?'away':mm>0?'closer':'';
    const cols=['reference','proportional','allocated'].map(mode=>{
      const status=grid[mode][mm];
      return `<td class="shift-${status}">${label[status]||'Check'}</td>`;
    });
    return `<tr><th scope="row">${Math.abs(mm)} ${direction}</th>${cols.join('')}</tr>`;
  });
  return `<p>${kg===60?'Moving 2 mm away unloaded both upper points immediately. At 4 mm closer, the weaker row fell below 10% after about 0.06 to 0.07 seconds.':'Only the 4 mm shift away caused a loss, and only with the two lighter loads.'}</p>
    <table aria-label="Four-second hold after a shift, ${kg} kg wearer"><thead><tr>
      <th scope="col">Shift (mm)</th><th scope="col">30 kg</th><th scope="col">25 kg A</th><th scope="col">25 kg B</th>
    </tr></thead><tbody>${lines.join('')}</tbody></table>`;
}
function shiftPanel(){
  if(!data['start-shift'])return '';
  return `<section class="shift-panel">
    <h3>What if the body starts a little farther from the wall?</h3>
    <p>We shifted an already balanced model without adjusting the lines. Each column shows a different gear load.</p>
    <label>Simulated wearer <select id="shift-person"><option value="60">60 kg</option><option value="120">120 kg</option></select></label>
    <div id="shift-result" aria-live="polite">${shiftTable(60)}</div>
    <p><b>Held</b> for four seconds at both time steps. <b>Lost</b> means a point unloaded. <b>Low</b> means one row carried less than 10% of the wall force.</p>
    <p>Of the 25 kg, A puts 5 kg below the waist and B puts 6.19 kg there. These are simulated shifts only. Physical fit remains open.</p>
    ${source('start-shift.md','See how the starting positions were tested')}
  </section>`;
}
function loadComparison(){
  const light=data['light-pulse-response'].pairs;
  const original=data['high-response'].pairs.filter(p=>p.mode==='shared');
  function result(cases,kg){
    const trials=cases.filter(p=>p.kg===kg&&p.sign!==0);
    if(![-1,1].every(sign=>trials.some(p=>p.sign===sign)))return 'Incomplete';
    return trials.every(p=>p.passed)?'Passed':'Missed hold';
  }
  return `<p><b>Did less gear help after a sideways turn?</b></p>
    <p>Both gear loads are assumptions. We kept 24 kg above the waist and reduced the lower allowance from 16 to 6 kg. The two drives shared a command.</p>
    <table class="load-result"><thead><tr><th scope="col">Wearer</th><th scope="col">40 kg gear</th><th scope="col">30 kg gear</th></tr></thead>
      <tbody>${[60,120].map(kg=>`<tr><th scope="row">${kg} kg</th><td>${result(original,kg)}</td><td>${result(light,kg)}</td></tr>`).join('')}</tbody></table>
    <p>Passing requires both directions and both time steps to finish within 14 seconds. With lighter gear the 60 kg model twisted less in the final second, but still too fast to complete the hold. All straight climbs passed.</p>
    ${source('light-pulse-response.md','See the gear comparison')}`;
}
function rollPanel(){
  return `<details class="source-list turn-panel roll-panel"><summary>Wall contact, fit and climbing motion</summary>
    ${depthPanel()}
    ${contactFit()}
    ${contactComparison()}
    ${shiftPanel()}
    <h3>Earlier tests with two wall contacts</h3>
    ${loadComparison()}
    <h3>Did higher pull points help?</h3>
    <p>Compare three pull heights during the same sideways turn. The model carries 40 kg of virtual gear and uses two drives.</p>
    <div class="pulse-choices"><label>Simulated wearer
      <select id="roll-person"><option value="60">60 kg</option><option value="120">120 kg</option></select></label>
      <label>Drive commands
      <select id="roll-mode"><option value="shared">Shared average</option><option value="separate">Separate</option></select></label>
    </div>
    <div id="roll-result" aria-live="polite">${rollResult(60,'shared')}</div>
    ${source('high-response.md','See the 45 cm results')}
    ${source('raised-response.md','Earlier 10 cm results')}
  </details>`;
}
function rollResult(kg,mode){
  const rows=data['common-command'].rows.filter(r=>r.kg===kg&&r.dt===.00025).sort((a,b)=>a.sign-b.sign);
  const time=(t,pass)=>pass?'Finished':t==null?'Incomplete':t.toFixed(3)+' s';
  const delay=rows.filter(r=>r.sign).map(r=>r.firstFaultS-r.referenceFaultS);
  const outcome=mode==='separate'?'Sideways motion kept interrupting the settling period.':
    kg===60?'The model kept twisting at the 14 second deadline. We observed four longer runs to see when it settled.':
    'The model completed the climb and hold in both directions at both time steps.';
  return `${pulseCurve(kg,mode)}
    <p><strong>At +45 cm</strong> ${outcome}</p>
    <p>The shaded second is the disturbance. The curves show one direction at the finer time step. Each ends at the first fault or when the run ends.</p>
    ${kg===60&&mode==='shared'?twistChart():''}
    <details><summary>Earlier sustained disturbance</summary>
    <table><thead><tr><th>Disturbance</th><th>Separate</th><th>Shared</th></tr></thead>
    <tbody>${rows.map(r=>`<tr><th scope="row">${['One way','None','Opposite'][r.sign+1]}</th>
    <td>${time(r.referenceFaultS,r.referenceMission)}</td>
    <td>${time(r.firstFaultS,r.mission)}</td></tr>`).join('')}</tbody></table>
    <p>The shared command delayed the tilt fault by <b>${Math.min(...delay).toFixed(2)} seconds</b> in both directions. Neither version finished the sideways test.</p>
    ${source('common-command.md','See the earlier comparison')}</details>`;
}
function momentResult(key,split){
  const v=data['central-pull'][key][split];
  const metrics=[['Central force error',v.directionPct.median.toFixed(2)+'%'],
    ['Missing turn at midpoint',v.midpointNmPerKn.median.toFixed(1)],
    ['Missing turn at best point',v.irreducibleNmPerKn.median.toFixed(1)],
    ['Two points, equal tension',v.sharedMomentNmPerKn.median.toFixed(1)]];
  return metrics.map(([label,value])=>`<div class="line fine"><span>${label}</span><b>${value}</b></div>`).join('');
}
function momentPanel(){
  return `<h3>What one pull misses</h3>
    <p>A pull through the middle can match the direction of two forces and still miss their turning effect. Choose how much tension each line carries in the example.</p>
    <label for="split-case">Assumed tension · left / right</label>
    <select id="split-case"><option value="equal">50% / 50%</option><option value="left">60% / 40%</option><option value="right">40% / 60%</option><option value="parallel">Match the central direction</option></select>
    <div id="moment-result" aria-live="polite">${momentResult('reference','equal')}</div>
    <p>Last three rows show the median peak turning error in N·m per kN of net force. The best point can be anywhere if the force matches exactly. The last row keeps both points but splits tension equally.</p>
    ${source('central-pull.md','Original force method')}`;
}
function turnPanel(){
  const d=data['turn-travel'];
  const names={reference:'Original geometry',rotate:'Rotation only',translate:'Translation only',
    narrow:'25% narrower spacing',wide:'25% wider spacing',lower:'Different pivot',
    yawLeft:'Initial heading −15°',yawRight:'Initial heading +15°',light:'60 kg starting pose',heavy:'120 kg starting pose'};
  return `<details class="source-list turn-panel"><summary>Compare movement and force in a turn</summary>
    <p>We replayed one climber’s waist movement. The distance to each fixed point changes as the waist turns. How well could one movement match both sides?</p>
    <label for="turn-case">Change the virtual geometry</label>
    <select id="turn-case">${Object.entries(names).map(([value,name])=>`<option value="${value}">${name}</option>`).join('')}</select>
    <div id="turn-result" aria-live="polite">${turnChart('reference')}</div>
    <p>Of ${d.planned} windows, ${d.planned-d.n} lacked waist markers and ${d.n-d.matched.reference.n} placed an endpoint at or beyond the wall in at least one comparison. The remaining windows overlap. These are virtual distances.</p>
    ${source('endpoint-review.md','Updated movement and force results')}
    ${momentPanel()}
  </details>`;
}
function systemScreen(){
  return `<details class="source-list system-screen"><summary>Compare weight and earlier prices</summary>
    <p>Each row counts two drives with power, one full-body harness and the same 40 m rope inventory. The cash column counts only items with prices. It excludes the ${money(c.paid)} already spent.</p>
    <label><input type="checkbox" data-frame checked> Include the earlier frame and roller allowance</label>
    <label><input type="checkbox" data-rope checked> Count all rope weight as carried</label>
    <div aria-live="polite" id="screen-result">${screenResult(true,true)}</div>
    <p>This earlier table counts only the harness, rope and two limiters in the separate parts price. <a class="link" href="#budget">See updated costs</a>. The ACE-51 price excludes batteries, though their mass is counted. Compatibility and complete costs remain unknown.</p>
    <p>Buying two harness sizes for one shared drive raises the separate parts subtotal to ${money(data['system-screen'].stock[1].paidPlusListedUsd)} including prior spending. Even the best pair misses ${data['system-screen'].stock[1].heightsOutside} survey heights. Only one harness is worn.</p>
    ${source('system-screen.md','Sources and limits')}
  </details>`;
}
function screenResult(frame,rope){
  const key=frame?(rope?'stressFullKg':'stressDryKg'):(rope?'withLineKg':'withHarnessKg');
  return `<table><thead><tr><th>Drive</th><th>Partial kg</th><th>Listed new</th></tr></thead>
    <tbody>${data['system-screen'].cases.map(r=>{
      const masses=r.grid.map(x=>x[key]);
      return `<tr><th scope="row">${esc(r.name)}</th><td>${Math.min(...masses).toFixed(1)}–${Math.max(...masses).toFixed(1)}</td><td>${money(r.listedNewUsd)}</td></tr>`;
    }).join('')}</tbody></table>`;
}
function overview(){
  const asks = b.tasks.filter(t=>t.ask);
  const queue = sorted().filter(t=>!['Done','Parked'].includes(t.state));
  return `<div class="columns">
    <section class="card inset decision">
      <div class="eyebrow">Project overview · Virtual design</div>
      <h2>${esc(b.focus)}</h2>
      <p>${esc(b.brief)}</p>
      ${projectSteps()}
      <div class="motion-links"><a class="link" href="#budget">Compare costs ${icon('arrow')}</a></div>
      <details class="source-list study-library" id="earlier-work"><summary>Earlier simulations and comparisons</summary>
      <div class="motion-links"><a class="link" href="#turn-view">Compare storage shapes ${icon('arrow')}</a><a class="link" href="#motion">Play the climb ${icon('arrow')}</a><a class="link" href="#budget">Earlier costs ${icon('arrow')}</a></div>
      ${fitComparison()}
      ${swayComparison()}
      ${regionReturns()}
      <div class="motion-links"><a class="link" href="#chest-space">Earlier chest study ${icon('arrow')}</a><a class="link" href="#rig-view">Explore earlier harnesses ${icon('arrow')}</a></div>
      ${regionSurvey()}
      ${reachTransfer()}
      ${stockMotion()}
      ${transferView()}
      ${returnMatrix()}
      ${landingStudy()}
      ${rowMotion()}
      ${combinedFit()}
      <details class="source-list"><summary>Pack fit and standing balance</summary>
      ${sideDip()}
      ${depthStance()}
      ${depthFit()}
      ${depthBalance()}
      </details>
      <details class="source-list"><summary>Returning to the floor</summary>
      ${nearReturn()}
      ${reverseReturn()}
      ${weightedReturn()}
      </details>
      <details class="source-list"><summary>Equipment weight, energy and costs</summary>
      <div class="motion-links"><a class="link" href="#carried">Earlier equipment overlaps ${icon('arrow')}</a></div>
      ${brakeBalance()}
      ${returnPower()}
      ${brakeWeights()}
      ${rigLedger()}
      </details>
      <details class="source-list"><summary>Climbing, reach and foot contact</summary>
      ${expandedReturn()}
      ${pullWarning()}
      ${estimatedReturn()}
      ${revisedReturn()}
      ${bothHands()}
      ${stanceLevels()}
      ${supportRadii()}
      ${spansReplay()}
      ${bendsReplay()}
      ${gripReplay()}
      ${elbowReplay()}
      ${biasReplay()}
      ${recoveryReplay()}
      ${floorReplay()}
      ${tripReplay()}
      ${riseReplay()}
      ${holdReplay()}
      </details>
      <details class="source-list"><summary>Frame and pack layouts</summary>
      ${branchReplay()}
      ${endsReplay()}
      ${spacingReplay()}
      ${detourReplay()}
      ${pullReplay()}
      ${divideReplay()}
      ${pairReplay()}
      ${smallerStop()}
      ${smallerBrakes()}
      ${pelvisReplay()}
      ${staggerReplay()}
      ${columnReplay()}
      ${splitReplay()}
      ${frontRear()}
      ${nineBalance()}
      ${boxShift()}
      ${secondRecording()}
      </details>
      <details class="source-list"><summary>Harness adjustment and movement</summary>
      ${chestTurn()}
      ${chestEntry()}
      ${panelChest()}
      ${panelEnds()}
      ${entryStudy()}
      ${pickupStudy()}
      </details>
      <details class="source-list"><summary>Earlier motion and sizing studies</summary>
      ${climbSequence()}
      ${shapeResults()}
      ${stopComparison()}
      <details class="source-list earlier-timed"><summary>Compare the first three seconds</summary>${timedPanel()}</details>
      <details class="source-list earlier-slip"><summary>Why line length alone is ambiguous</summary>${slipPanel()}</details>
      <details class="source-list earlier-transfer"><summary>Compare free and fixed feet</summary>${transferPanel()}</details>
      <details class="source-list earlier-floor"><summary>Why the lift needs a different start</summary>${startPanel()}</details>
      <details class="source-list earlier-lift"><summary>Compare the lift with deeper bends</summary>${climbLengths()}</details>
      <details class="source-list earlier-sizes"><summary>Compare the original body measurements</summary>${spanPanel()}
        <p>Checking waist, thigh and back together flagged 17 of 5,428 held-out records with three groups. Seven matched a neighbouring group. Ten stayed outside all three.</p>
        ${source('size-choice.md','See when a second choice helped')}
      </details>
      ${torsoPanel()}
      <details class="source-list lower-panel"><summary>Compare two ways to carry 30 kg</summary>${lowerPanel()}</details>
      ${fixedPanel()}
      ${equalPanel()}
      ${returnPanel()}
      ${guidedView.panel()}
      ${rollPanel()}
      ${routeGapPanel()}
      ${locationPanel()}
      ${bendPanel()}
      ${waistPanel()}
      ${shoulderPanel()}
      ${routePanel()}
      ${clearancePanel()}
      ${turnPanel()}
      ${systemScreen()}
      <details class="source-list"><summary>Earlier comparisons</summary><div class="motion-links">
        <a class="link" href="#packsize">Check equipment size and position ${icon('arrow')}</a>
        <a class="link" href="#beltfront">Compare belt shapes ${icon('arrow')}</a>
        <a class="link" href="#sizes">Compare size settings ${icon('arrow')}</a>
        <a class="link" href="#range">Check the 60–120 kg range ${icon('arrow')}</a>
        <a class="link" href="#chestjoin">Compare chest joins ${icon('arrow')}</a>
        <a class="link" href="#sharing">Compare moving panels ${icon('arrow')}</a>
        <a class="link" href="#legs">See what changed in a turn ${icon('arrow')}</a>
        <a class="link" href="#tracking">Compare head movement ${icon('arrow')}</a>
        <a class="link" href="#thighs">Thigh shape</a><a class="link" href="#choice">Tilt the model’s head</a><a class="link" href="#shoulders">Compare shoulder curves</a>
        <a class="link" href="#belt">Curved belt</a><a class="link" href="#width">Belt widths</a><a class="link" href="#rims">Belt edges</a>
        <a class="link" href="#joins">Waist close-up</a>
        <a class="link" href="#torso">Torso motion</a>
        <a class="link" href="#panels">Back panel</a><a class="link" href="#sizing">Front panel</a>
      </div></details>
      <details class="source-list"><summary>Study notes</summary><div class="motion-links">
        ${source('block-volume.md','Equipment size')}${source('belt-front.md','Belt shapes')}${source('chest-rim.md','Chest joins')}${source('panel-opposition.md','Panel motion')}${source('panel-share.md','Panel lengths')}${source('path-clips.md','Recorded sizes')}${source('path-menu.md','Size settings')}${source('step-replay.md','Band adjustment')}${source('turn-check.md','Left turn')}${source('hip-origin.md','Leg movement')}${source('head-motion.md','Head movement')}${source('choice-motion.md','Shoulder settings')}${source('shoulder-front.md','Front curves')}${source('panel-exception.md','Panel fold')}${source('current-survey.md','Size range')}${source('belt-curve.md','Curved belt')}${source('shoulder-map.md','Shoulder strips')}${source('waist-width.md','Belt width')}${source('waist-rims.md','Belt edges')}${source('band-joins.md','Waist')}${source('torso-markers.md','Torso')}${source('panel-motion.md','Back panel')}${source('band-settings.md','Sizing')}
        ${source('carried-middle.md','Balance')}${source('thigh-shape.md','Thigh shape')}${source('combined.md','Full body')}${source('carried-motion.md','Video')}</div></details>
      </details>
      </details>
    </section>
    <section class="card summary">${spend()}
    ${asks.length?`<button class="request pending" data-asks>${asks.length} decision${asks.length===1?'':'s'} for you ${icon('arrow')}</button>`:
    `<div class="request"><span>${icon('check')}</span><div><b>Nothing needed from you</b><small>${money(c.nextSpend)} proposed spend</small></div></div>`}</section>
    ${location.hash==='#packsize'?packView.panel(data,source):''}
    ${location.hash==='#beltfront'?frontView.panel(source):''}
    ${location.hash==='#chestjoin'?joinPanel():''}
    ${location.hash==='#sharing'?sharePanel():''}
    ${location.hash==='#sizes'?sizePanel():''}
    ${location.hash==='#range'?`<section class="card wide inset" id="range">
      <div class="line"><h2>Fit across the size range</h2><a class="link" href="#overview">Close</a></div>
      <div class="fv-group" role="group" aria-label="Model detail">
        <button data-grid="28" aria-pressed="true">Original grid</button>
        <button data-grid="56" aria-pressed="false">Finer grid</button>
      </div>
      <div class="survey-chart" aria-live="polite">${surveyChart(28)}</div>
    </section>`:''}
    ${turnPreview()}
    ${chestSpace()}
    <section class="card wide" id="rig-view" aria-label="Full-body design comparison"></section>
    <section class="card wide" id="motion" aria-label="Climb replay"></section>
    <details class="card wide"><summary class="inset">Earlier step comparison · 7 builds</summary><section id="system-view"></section></details>
    <section class="card"><div class="head"><h2>Work queue <small>${queue.length}</small></h2><a class="link" href="#work">View all ${icon('arrow')}</a></div>
      ${rows(queue.slice(0,5))}</section>
    <section class="card"><div class="head"><h2>Recent updates</h2><button class="link" data-log>History ${icon('arrow')}</button></div>${activity(b.history.slice(0,3))}</section>
  </div>`;
}
function work(){
  const tasks=sorted().filter(t=>(owner==='All'||t.owner===+owner));
  return `<section class="card"><div class="controls"><div class="filters">${['All',...data.states].map(s=>
    `<button aria-pressed="${s===filter}" data-filter="${s}">${s} <small>${tasks.filter(t=>s==='All'||s===t.state).length}</small></button>`).join('')}</div>
    <select aria-label="Filter by owner" id="owner"><option value="All">All owners</option>${ownerOptions(owner)}</select></div>
    ${rows(tasks.filter(t=>filter==='All'||filter===t.state))}</section>`;
}
let trialKg=5, chooseScene;
function massView(){
  const r=data.masses.find(x=>x.kg===trialKg);
  const explanation=r.negative?
    `${r.negative} cases would require the lower row to pull on the wall. The assumed contact breaks down in the model.`:
    r.minimum<.1?'Both rows remain in compression. The lower row misses the 10% study margin.':
    'Both rows meet the study margin in all tested poses. Motion and actual hardware remain unverified.';
  return `<div class="line"><h2>What changes with lighter equipment?</h2>${source('contact-centre.md','Full comparison')}</div>
    <p>Select an equipment mass in kg. Each trial includes 60 and 120 kg surrogates, separate from the equipment.</p>
    <div class="filters mass-buttons" aria-label="Equipment mass">${data.masses.map(v=>`<button data-kg="${v.kg}" aria-pressed="${v.kg===r.kg}">${v.kg}${v.kg===66.743?' · Original':''}</button>`).join('')}</div>
    <table class="mass-stats"><thead><tr><th>Layout</th><th>Cases passed</th><th>Lowest share</th></tr></thead>
    <tbody><tr><th>Original</th><td>${r.passed} / ${r.cases}</td><td>${(r.minimum*100).toFixed(2)}%</td></tr>
    <tr><th>Mass-specific</th><td>${r.revised} / ${r.cases}</td><td>${(r.revised_min*100).toFixed(2)}%</td></tr></tbody></table>
    <div class="mass-note ${r.minimum<.1?'warn':''}" role="status"><b>Original layout.</b> ${explanation}</div>
    <p class="fine">Each contact row must carry at least 10% of the total wall reaction in this static model.</p>`;
}
function fitIntro(){
  const primary=data['adjustment-shortcuts'].primary;
  const three=primary.rows.find(row=>row.k===3);
  const count=n=>n.toLocaleString('en-GB');
  return `<section class="card inset shortcut-card">
    <div class="line"><h2>Three shortcuts, all 81 pairs</h2>${source('adjustment-shortcuts.md','Study')}</div>
    <p>The same three pairs came out on top in all five survey splits. Keep both separate controls for everything else.</p>
    <div class="shortcut-chart">${primary.rows.filter(r=>[1,3,8,17].includes(r.k)).map(r=>`<div class="shortcut-row">
      <span>${r.k} shortcut${r.k>1?'s':''}</span>
      <progress value="${r.hits}" max="${primary.n}" aria-label="Direct matches with ${r.k} shortcuts"></progress>
      <b>${(100*r.hits/primary.n).toFixed(1)}%</b></div>`).join('')}</div>
    <p class="fine">${count(three.hits)} of ${count(primary.n)} targets matched a shortcut. We held out records for ranking, using the full sample to set label ranges. Actual usability is unknown.</p>
  </section><aside class="card inset">
    <h2>Keep both adjustments</h2>
    <p>A letter represents waist size and a number represents back length. Most combinations still need the two separate controls.</p>
    <details><summary>Optional label experiment · parked</summary>
    <p>This checks how easily someone can copy example codes. It tells us nothing about real fit.</p>
    <a href="/trial.html" class="link">Open experiment ${icon('arrow')}</a></details></aside>`;
}
function drawPosture(plot,key,angle){
  const pose=plot.poses[key], rad=angle*Math.PI/180;
  const xy=([x,y,z])=>[1000*(x*Math.cos(rad)+z*Math.sin(rad)),-1000*y];
  const dot=(point,r,fill,edge='none',w=0)=>{
    const [x,y]=xy(point);
    return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${edge}" stroke-width="${w}"/>`;
  };
  const bar=([a,b],width,color)=>{
    const [x,y]=xy(a),[u,v]=xy(b);
    return `<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="${color}" stroke-width="${width}" stroke-linecap="round"/>`;
  };
  const side=['left','right'];
  const arms=side.map(k=>{
    const {upper_arm,forearm,hand}=pose[k].parts;
    return bar(upper_arm.axis,2000*upper_arm.radius_m,'#87c9d8')+
      bar(forearm.axis,2000*forearm.radius_m,'#b8e2e8')+
      dot(hand.axis[0],1000*hand.radius_m,'#def5f5')+
      dot(pose[k].elbow,14,'#123248','#b8e2e8',6);
  }).join('');
  const lines=side.map(k=>bar(plot.lines[k],15,'#132e42')+
    bar(plot.lines[k],7,'#ffad60')+dot(plot.lines[k][0],15,'#ffad60','#132e42',4)).join('');
  const shoulders=[pose.left.shoulder,pose.right.shoulder];
  return `<svg viewBox="-620 -235 1240 815" aria-hidden="true" overflow="hidden">
    ${bar(shoulders,54,'#53758c')}
    ${bar([[0,.1,0],plot.joint_m],55,'#53758c')}
    ${dot([0,.123,0],73,'#53758c')}
    ${dot(plot.joint_m,24,'#132e42','#7494aa',10)}
    ${arms}${lines}</svg>`;
}
function posture(){
  const {plot,checks,intersections}=data.posture;
  const reach=data['arm-reach'].total;
  const diagram=(key,label)=>`<figure><div data-diagram="${key}">${drawPosture(plot,key,0)}</div>
      <figcaption><strong>${label}</strong><span>${intersections[key]===0?'No intersections':intersections[key]===checks?'Both lines intersect':'Mixed results'}</span></figcaption></figure>`;
  return `<section class="card inset wide comparison-card">
    <div class="eyebrow">Arm position · Virtual mannequin</div>
    <h2>Same mannequin, different result</h2>
    <p>Both poses use the same elbow bend and the same orange line positions in each frame. Moving the elbows outward put both arms across the lines in all ${(checks/2).toLocaleString('en-GB')} saved frames.</p>
    <div class="postures">${diagram('closer','Elbows in')}${diagram('wider','Elbows out')}</div>
    <label class="pose-turn">Turn the view <input type="range" id="pose-angle" min="-65" max="65" value="0" step="1"><output for="pose-angle">0°</output></label>
    <p class="fine">The drawing shows the start of the ${plot.kg} kg simulation. Blue arms and orange lines use model coordinates. The head and spine are symbols. We checked intersections in 3D. A flat view can hide the distance between objects.</p>
    <details><summary>What does this tell us about real people?</summary>
    <p>We also checked ${reach.n.toLocaleString('en-GB')} sets of survey measurements. A thin upper arm pointed straight down missed the line in every case. With unrestricted rotation, all were long enough to reach it at the assumed central shoulder position. A real shoulder has limits, and we don’t know its position relative to the equipment.</p>
    ${source('arm-reach.md','Survey assumptions')}</details>
    <div class="motion-links">${source('articulated-overlay.md','Mannequin comparison')}${source('arm-width.md','Width comparison')}</div>
  </section>`;
}
function fit(){
  const sample=data.fitSweep;
  const {avao,tarzan}=data.coverage.charts;
  const drawing=data['arm-width'];
  const status=n=>n===0?'None':n===drawing.frames*2?'Every frame':n.toLocaleString('en-GB')+' checks';
  const group=f.two_sizes[split],same=f.same_mass;
  const fields={waistbacklength:'Back waist length',biacromialbreadth:'Shoulder breadth',chestcircumference:'Chest circumference',waistcircumference:'Waist circumference',hipbreadth:'Hip breadth'};
  return `<div class="columns">
    ${systemView.sizing(data['harness-height'],data['body-sizes'],data['harness-chart'],data['harness-omit'])}
    ${posture()}
    <details class="card inset wide comparison-card"><summary>Earlier comparison with fixed arm drawings</summary>
      <div class="eyebrow">Fit study · Simulated lines</div>
      <h2>Did the earlier drawings agree?</h2>
      <p>Only in the original drawing. We kept the lines and movement identical across ${drawing.frames.toLocaleString('en-GB')} frames and changed the width of the arm graphics. A front view can make objects look like they touch even when one passes behind the other.</p>
      <table><thead><tr><th>Drawing width</th><th>Overlap in width</th><th>Overlap in 3D</th></tr></thead>
      <tbody>${drawing.rows.map(r=>`<tr><th>${r.width_mm/10} cm${r.name==='Original'?' · Original':''}</th><td>${status(r.projected_overlap)}</td><td>${status(r.inside)}</td></tr>`).join('')}</tbody></table>
      <p>We borrowed the widest seated upper arm and forearm measurements from the survey. Neither tells us where a standing person’s arms would be.</p>
      <div class="motion-links">${source('arm-width.md','How we checked')}${source('span-proxy.md','Original drawing')}</div>
    </details>
    ${fitIntro()}
    <section class="card inset wide" id="adjustment"></section><section class="card inset"><div class="line"><h2>One size or two?</h2>${source('fit-study.md','Method')}</div>
    <p>${f.sample_n.toLocaleString('en-US')} US Army records in the 60–120 kg range. Compare the full spread of each body measurement with the widest spread in either of two overlapping groups.</p>
    <div class="filters">${['waistbacklength','waistcircumference'].map((k,i)=>`<button aria-pressed="${k===split}" data-split="${k}">Group by ${i?'waist':'back length'}</button>`).join('')}</div>
    <div class="legend"><span>One group</span><span>Two groups</span><span>Span in mm</span></div>
    ${Object.keys(fields).map(k=>`<div class="compare"><b>${fields[k]}</b><div>${[f.one_size.span_mm[k],group.largest_span_mm[k]].map(n=>`<div class="bar"><progress aria-label="${fields[k]} in mm" max="700" value="${n}"></progress>${n}</div>`).join('')}</div></div>`).join('')}
    <p class="fine">${group.overlap_n.toLocaleString('en-US')} records fall in both groups. These spans describe bodies. Equipment adjustment travel is still unknown.</p>
    </section>
    <aside class="card inset"><div class="eyebrow">Same weight · Different shapes</div><h2 class="big">${same.n} people at ${same.kg} kg</h2>
    <p>Waist circumference varies by ${same.span_mm.waistcircumference/10} cm and back length by ${same.span_mm.waistbacklength/10} cm in this small group.</p>
    <h3>Earlier height study · different products</h3>
    ${[['Petzl AVAO · all sizes',avao.any_size],['TARZAN ECONOMIC · UNI',tarzan.sizes.UNI],['TARZAN ECONOMIC · both sizes',tarzan.any_size]].map(([name,row])=>`<div class="line fine"><span>${name}</span><b>${row.excluded_n}</b></div>`).join('')}
    <p>Adding the smaller size closes the height gap. Waist and leg measurement locations remain uncertain. Neither chart verifies fit.</p>
    ${source('fit-coverage.md','Earlier sizing comparison')}</aside>
    <section class="card wide" id="fit-model" aria-label="Interactive vest concept"></section>
    <section class="card inset wide decision">
      <div class="eyebrow">Optional torso study · parked</div>
      <h2>Why the vest cannot establish fit</h2><p>The mannequin underestimated waist circumference by about 50 mm at the median. The chart measures surface overlap in a drawing. The vest has no role in supporting a person.</p>
      <div class="fv-chart">
        <b>Drawings with overlap · ${sample.total.toLocaleString('en-GB')} per version</b>
        ${[['hip','Hip width'],['fixed','Same flare'],['independent','Straight edge'],['linked','Fixed ratio']].map(([key,name])=>`<div>${name}
          <progress aria-label="${name} with overlap" value="${sample[key]}" max="${sample.total}"></progress>
          <b>${(100*sample[key]/sample.total).toFixed(1)}%</b></div>`).join('')}
      </div>
      <div class="motion-links">${source('fit-perimeter.md','Mannequin limits')}${source('fit-flare.md','Lower edge study')}
        <a class="link" href="#evidence">Tilt results ${icon('arrow')}</a></div>
    </section>

  </div>`;
}
function balanceFinding(){
  const r = data.climbs.balance;
  const x=t=>40+(t-1.5)*108, y=p=>137-p*2.8;
  const points=list=>list.map(([t,p])=>`${x(t).toFixed(2)},${y(p).toFixed(2)}`).join(' ');
  return `<section class="card inset wide comparison-card">
    <div class="eyebrow">Change in balance · 120 kg simulation</div>
    <div class="balance">
      <div><h2>The lower point stopped pushing first</h2>
      <p>We applied a turning force during the climb. In one direction the lower point first registered zero pressure at ${r.zero.toFixed(2)} s. The first tilt warning appeared at ${r.tilt.toFixed(2)} s. Reversing the force let it finish the climb.</p>
      <p>The 110 kg model also tilted. At 90 kg it held. Each started with its own settings.</p></div>
      <figure><figcaption>Lower point’s share of wall pressure</figcaption>
      <svg viewBox="0 0 330 166" role="img" aria-label="From 1.5 to 4 seconds the lower share falls from 15 percent to zero in one direction and rises to 39 percent in the other.">
        ${[0,10,20,30,40].map(n=>`<path d="M40 ${y(n)} H310" stroke="#d3dfe6"/><text x="32" y="${y(n)+4}" text-anchor="end">${n}%</text>`).join('')}
        ${[1.5,2,2.5,3,3.5,4].map(n=>`<text x="${x(n)}" y="157" text-anchor="middle">${n} s</text>`).join('')}
        <polyline fill="none" stroke="#087463" stroke-width="3" points="${points(r.negative)}"/>
        <polyline fill="none" stroke="#b3491a" stroke-width="3" points="${points(r.positive)}"/>
        <circle cx="${x(r.zero)}" cy="137" r="4" fill="#b3491a"/>
        <text x="300" y="53" text-anchor="end" fill="#087463">Reversed · held</text>
        <text x="300" y="126" text-anchor="end" fill="#a34218">Tilt limit at 4 s</text>
      </svg></figure>
    </div>
    <h3>Did the tilt happen again?</h3>
    <p>Yes. At both finer time steps, the original climbs held and the same change in balance triggered a tilt fault. The chart above shows the earlier comparison of opposite directions.</p>
    <table><thead><tr><th>Simulated load</th><th>Original</th><th>Balance changed</th></tr></thead>
    <tbody>${r.refined.pairs.filter(p=>p.sign===1).map(p=>`<tr><th>${p.kg} kg</th>
      <td>${r.refined.pairs.find(c=>c.kg===p.kg && c.sign===0).both_missions_passed?'Held':'Check failed'}</td>
      <td class="tilted">Tilt at ${p.tilt_s.toFixed(2)} s</td></tr>`).join('')}</tbody></table>
    <p><b>One recording check failed.</b> At ${r.refined.conflict.t_s.toFixed(2)} s the angle exceeded the model limit. The sensor recorded the tilt warning. The animation frame still showed the status from before that update.</p>
    <details><summary>What the checks cover</summary>
      <p>The 0.25 and 0.125 ms runs agreed on the outcome and met the numerical limits. At 120 kg, the angle was ${r.refined.conflict.angle_rad.toFixed(6)} radians against a limit of ${r.refined.limit.toFixed(2)}. Both labels showed tilt at the next saved frame. We kept the disagreement on record.</p>
      <p>The earlier coarse tilt runs missed energy checks. ${r.incomplete} of the original 8 runs had unmatched final counts. Simulation alone cannot establish physical fit or stability.</p>
      <div class="motion-links">${source('span-disturbance.md','Original test')}${source('span-bounds.md','Why pressure alone fell short')}${source('span-offset.md','Could the points move?')}</div>
    </details>
    <div class="motion-links">${source('span-refine.md','Finer simulations')}${source('phase-boundary.md','Why the labels differed')}</div>
  </section>`;
}
function climbFindings(){
  const {cases,retained}=data.climbs;
  const result=retained?'All seven prepared climbs held':'The two-point model missed a check';
  return `<section class="card inset wide comparison-card">
    <div class="eyebrow">Wall support · Simulation only</div>
    <h2>${result}</h2>
    <p>Each run starts with two lines already attached. The first model chooses where the wall pushes. The second holds that height fixed above the load centre. In the third, two points push independently as they compress.</p>
    <table><thead><tr><th>Support model</th>${cases.map(r=>`<th>${r.kg} kg</th>`).join('')}</tr></thead><tbody>
    <tr><th>Moving force</th>${cases.map(r=>`<td>${r.moving_ok?'Held':'Check failed'}</td>`).join('')}</tr>
    <tr><th>Fixed height</th>${cases.map(r=>`<td class="tilted">${r.fixed_tilt_s==null?'See results':'Tilt at '+r.fixed_tilt_s.toFixed(2)+' s'}</td>`).join('')}</tr>
    <tr><th>Two points</th>${cases.map(r=>`<td>${r.pair_ok?'Held at '+(r.pair_rise_m*100).toFixed(1)+' cm':'Check failed'}</td>`).join('')}</tr>
    </tbody></table>
    <p>The two points start with a different pressure split for each simulated wearer. All runs include 66.743 kg of equipment. The table uses matched timesteps, 0.25 ms at 60 and 120 kg and 0.5 ms at 90 kg. Tilt times are the first recorded fault samples.</p>
    <div class="motion-links">${source('span-motion.md','Seven climbs')}${source('contact-passive.md','Fixed height')}${source('contact-refine.md','120 kg check')}${source('span-replay.md','Force split')}</div>
    <h3>Can we use the same spacing?</h3>
    <p>Yes, in ${data.climbs.masses.length} simulated climbs with different starting positions and angles. We used the target balance for each pose to set up the model. We still need a way to find those settings when putting it on.</p>
    <p>When we changed the turning force at the same mass, readjustment recovered 12 of 14 starting balances. One contact carried too little at 110 kg. The required position was out of reach at 120 kg.</p>
    <div class="motion-links">${source('contact-start.md','Shared settings')}${source('contact-span.md','One spacing')}${source('span-sensitivity.md','Changes in balance')}</div>
  </section>`;
}
function evidence(){
  const {fixed,relaxed,relative}=data.lateral, widths=data['body-envelope'];
  const count=n=>n.toLocaleString('en-GB');
  return `<div class="columns">
    ${legChoiceView.panel(data,source)}
    ${headView.panel(data,source)}
    ${settingView.panel(data,source)}
    ${shoulderView.panel(data,source)}
    ${location.hash==='#rims'?rimView.panel(data,source):rimView.widthPanel(data,source)}
    ${joinView.panel(data,source)}
    ${torsoView.panel(data,source)}
    ${balanceFinding()}
    ${climbFindings()}
    <section class="card inset wide" id="clearance"></section>
    <section class="card inset"><div class="line"><h2>What happens off centre?</h2>${source('contact-lateral.md','Study')}</div>
    <p>Moving the surrogate’s centre of mass 10 or 25 mm sideways gave different results depending on which parts could move.</p>
    <div class="review">${state('Model')}<div><b>${count(relative.feasible)} / ${count(relative.cases)} balanced with sliding contact</b>
    <p>Both lines and four straps kept their lengths. The largest slide was ${relative.max_slide_mm.toFixed(2)} mm on an ideal frictionless plane. Reversing which body supplies the surface also worked in the model. ${source('contact-relative.md','Sliding model')} · ${source('contact-face.md','Finite face')}</p></div></div>
    <div class="review">${state('Failed')}<div><b>${fixed.feasible} / ${count(fixed.cases)} balanced with fixed geometry</b>
    <p>Letting the two bodies rotate together still cannot recover balance with equal, fixed line lengths.</p></div></div>
    <div class="review">${state('Relaxed')}<div><b>${count(relaxed.feasible)} / ${count(relaxed.cases)} balanced with changed lengths</b>
    <p>This model also allowed sideways translation. One segment lengthened in every case. This is a mathematical comparison only.</p></div></div>
    ${source('contact-rotation.md','Why rotation alone fails')}</section>
    <aside class="card inset"><div class="eyebrow">Body dimensions</div><h2 class="big">The box is too small</h2>
    <p>${count(widths.ballast_box.either_exceeded_n)} of ${count(widths.sample_n)} profiles exceed the virtual ballast box in torso width or depth. The viewer leaves the body out because the data do not place it in the same 3D pose.</p>
    ${source('body-envelope.md','Body comparison')}</aside>
    <section class="card inset" id="mass-view">${massView()}</section>
    <aside class="card inset"><div class="eyebrow">Centred cases only</div><h2 class="big">Different layouts by mass</h2>
    <p>At each equipment mass, moving the two virtual contact rows together recovered all 54 centred static cases. The layout stayed fixed across surrogate masses.</p>
    <p class="fine">One shared layout across all eight equipment masses passed ${data.shared.passed} of ${data.shared.cases} cases when optimised for the worst share. Physical clearance and stability are untested.</p>
    <a class="link" href="#fit">Try the sizing controls ${icon('arrow')}</a></aside>
    <section class="card inset wide"><div class="line"><h2>What clears the virtual ballast box?</h2>${source('box-clearance.md','Box study')}</div>
    <table class="mass-stats"><thead><tr><th>Closest approach</th><th>Centred</th><th>Off centre</th></tr></thead>
    <tbody>${[['lines','Support line'],['paths','Side path'],['straps','Strap']].map(([key,label])=>`<tr><th>${label}</th>
      ${['centred','displaced'].map(mode=>`<td>${data.box[mode][key].min_mm.toFixed(1)} mm</td>`).join('')}</tr>`).join('')}</tbody></table>
    <p class="fine">These distances are to a solid box in the reversed contact model. The 3D viewer compares lines and side paths in the first sliding model. Both omit real part thickness, attachments and the person.</p></section>
    <section class="card inset"><div class="line"><h2>Simulation review</h2>${source('evidence-review.md','Audit')}</div>
    ${[['Keep','Power loss at 120 kg','Two finer comparisons agree. Peak differences fell to 1.629 N and 0.809 N against a 2 N limit. This covers one simulated fault.'],['Failed','Original coarse comparison','The 0.5 ms run missed the energy limit. Its peak differed by 3.299 N from the 0.25 ms run.'],['Keep','Fixed geometry','Static checks at 61 masses. Physical stability and slip remain unmeasured.'],['Keep','Supported motion','7 of 7 sampled masses completed a simulated half-metre climb on an ideal controlled pad. Zero met the feet-only screen.'],['Parked','Free suspension','Local dynamics failed acceptance. No continuous mission ran.']].map(([s,t,n])=>`<div class="review">${state(s)}<div><b>${t}</b><p>${n}</p></div></div>`).join('')}
    ${source('contact-convergence.md','Power-loss results')}</section>
    <aside class="card inset"><h2>Reference footage</h2><p>The wearer braces against a wall and makes foot contact during the exterior climb. The edit leaves contact forces and repeatability unknown.</p>
    ${link('https://www.youtube.com/watch?v=8ouS7G6k04A&t=992s','Watch at 16:32')}<h3>Project boundary</h3><p>Unoccupied research only. No software result or task status clears equipment for lifting people.</p>${source('system-scope.md','Full project scope')}</aside></div>`;
}
function gearTrial(index){
  const {custom,integrated,trialsKg,burden,moves}=data['drive-comparison'];
  const target=trialsKg[index],top=custom.map(r=>r.upperGapKg[index]);
  const span=values=>[...new Set(values.map(v=>Math.abs(v)).sort((a,b)=>a-b).map(v=>v.toFixed(2)))].join('–')+' kg';
  const spare=custom.map(r=>target-r.withFrameRollersKg);
  const room=values=>span(values)+(values[0]<0?' over':' left');
  return `<div class="trial-height${top[0]<0?' too-high':''}">
    <strong>${room(top)} in the upper body allocation</strong>
    The model assigns 60% of the gear to the upper body. At ${target} kg that allows ${target*.6} kg for ${span(custom.map(r=>r.poweredPairKg))} of parts.
    After the old frame and roller allowances, we have <b>${room(spare)}</b> overall.
    ${target===30?`Moving all 4.5 kg of power and electronics down still leaves the upper body ${room(moves.mechanicalKg.map(v=>18-v))}.`:''}
  </div>
  <p>${target} kg of gear adds ${burden[0].gearPercent[index]}% of a 60 kg wearer's mass and ${burden.at(-1).gearPercent[index]}% of a 120 kg wearer's mass.</p>
  <table><thead><tr><th>Drive option</th><th>Counted so far</th><th>At ${target} kg</th></tr></thead>
    <tbody>${[custom,...integrated.map(c=>[c])].map(group=>`<tr><td>${esc(group[0].name)}</td><td>${span(group.map(r=>r.fullKg))}</td><td>${room(group.map(r=>r.remainingKg[index]))}</td></tr>`).join('')}</tbody>
  </table>`;
}
function gearWeight(){
  const ledger=data['traction-ledger'],trial=ledger.trialKg;
  const drives=data['drive-comparison'],assigned=drives.custom.map(r=>r.fullKg);
  const mid=(Math.min(...assigned)+Math.max(...assigned))/2;
  return `<div id="gear-weight">
    <div class="line"><h2>How heavy is the gear?</h2>${source('reference-weight.md','Video comparison')}</div>
    <p>JLaser shows a compact waist rig, then more equipment at the hips. I found no total weight in the video. ${link('https://www.youtube.com/watch?v=8ouS7G6k04A&t=382s','Early drive')}  ${link('https://www.youtube.com/watch?v=8ouS7G6k04A&t=861s','Later rig')}</p>
    <div class="traction-plot">
      <h3>Original test with a 60 kg wearer + ${trial} kg of gear</h3>
      <svg class="traction-track" aria-hidden="true" viewBox="0 0 ${trial} 20" preserveAspectRatio="none">
        <rect width="${trial}" height="20" fill="#91b9ce"/><rect width="${mid}" height="20" fill="#206782"/>
      </svg>
      <div class="traction-key"><span>About ${Math.round(mid)} kg assigned to parts</span><span>About ${Math.round(trial-mid)} kg unassigned</span></div>
    </div>
    <p>The old winding design added up to <b>${ledger.archivedKg.toFixed(1)} kg</b>. The ${trial} kg figure is an earlier test case. See the <a class="link" href="#overview">new weight and cost comparison</a>. We still need a complete weight estimate. Gearboxes, brakes and limiters account for about ${Math.round(mid-ledger.commonKg)} kg alone.</p>
    <div class="line"><h3>The gear clears 17 poses but gets in the way during a climb</h3>${source('slide-ranges.md','Movement study')}</div>
    ${dividedView.slides(data)}
    <details id="prior-light"><summary>Earlier layout and weight comparisons</summary>
    <div class="line"><h3>The earlier 30 kg layout</h3>${source('light-balance.md','Fit and balance')}</div>
    <p>Only ${data['light-balance'].clear.length} of ${Object.keys(data['light-balance'].standing).length} body shapes cleared the boxes in all 17 poses. The same two boxes overlapped the shoulder straps on every other shape while standing.</p>
    <div class="line"><h3>Can the whole assembly slide into place?</h3>${source('shift-study.md','Adjustment study')}</div>
    <p>On <b>${data['shift-study'].excluded.length} of ${data['shift-study'].total} shapes</b>, moving everything together still leaves an overlap or puts the load too far back to balance. The new study above changes the spacing between groups.</p>
    ${dividedView.lighter(data)}
    <div class="line"><h3>What if we keep the old 60/40 split?</h3>${source('drive-comparison.md','Weight and cost')}</div>
    <div class="trial-people" role="group" aria-label="Compare equipment allowances">Gear
      ${drives.trialsKg.map((v,i)=>`<button data-gear-trial="${i}" aria-pressed="${v===30}">${v} kg</button>`).join('')}
    </div>
    <div id="gear-trial" aria-live="polite">${gearTrial(1)}</div>
    <p class="fine">Each subtotal counts two drives with power, a harness allowance and 40 m of line. The table excludes the external frame and rollers. ICX and ACX are commercial benchmarks. The cheaper pair lists for ${money(drives.integrated[0].listedPairUsd)}. The separate design has no complete price.</p>
    </details>
  </div>`;
}
function carriedMass(){
  const estimate=data['carried-mass'];
  const starts=data['loaded-start'];
  const runs=data['carried-balance'].rows;
  const share=(person,sign)=>{
    const row=runs.find(r=>r.kg===person&&r.sign===sign&&r.variant==='retained').case;
    const mark=(row.support.minimum_share*100).toFixed(2)+'%';
    return row.checks.row_share?mark:`<strong>${mark} · Low</strong>`;
  };
  return `<section id="carried" class="card inset wide comparison-card">
    ${gearWeight()}
    <div class="line"><h3>40 kg control loses contact during setup</h3>${source('loaded-study.md','Start study')}</div>
    <div id="loaded-check">
      <p>We put the short model directly into the balanced pose. All ${starts.matched} tests matched the calculation. Then we tried starting from the original pose with the wall contacts fixed in advance.</p>
      <p>Both contacts need to carry at least <b>10% of the wall force</b>. Here is how much the weaker contact carried.</p>
      <table><thead><tr><th>Gear estimate</th><th>Lowest during setup</th><th>After 4 seconds</th></tr></thead>
        <tbody>${starts.rows.map((r,i)=>`<tr><td>${i?'Heavier':'Lighter'}</td><td><strong class="tilted">${(r.minimum*100).toFixed(0)}%</strong></td><td>${(r.final*100).toFixed(2)}%</td></tr>`).join('')}</tbody>
      </table>
      <p>The final pose looks balanced, but at least one contact lost all load on the way there. We need a starting pose that keeps both contacts loaded. No climb was run.</p>
    </div>
    <div class="line"><h3>What balanced at rest</h3>${source('packed-study.md','Layout study')}</div>
    ${dividedView.packed(data)}
    <div class="line"><h3>Why the boxes need to move</h3>${source('adjust-study.md','Earlier study')}</div>
    ${dividedView.adjust(data)}
    <details id="prior-side"><summary>Why one layout fell short</summary>
    ${source('side-study.md','Side clearance study')}
    <div id="side-check">
      <p>We let the seven rear boxes use gaps beside the body. With the four front boxes fixed, a layout shared by three body shapes still puts the load too far back for the short 60 kg model.</p>
      <p>With 1 mm around each rear box, the balance calculation falls short by <b>${data['side-results'].filter(r=>r.marginMm===1).map(r=>r.shortfallMm.toFixed(2)+' mm').join(' to ')}</b> across the two weight estimates. Letting boxes touch nearly closes the gap in the lighter case.</p>
      <p class="fine">These are limits from a simulation. The actual dimensions are less certain.</p>
    </div>
    </details>
    <div class="line"><h3>Why one earlier layout balanced</h3>${source('rear-study.md','Earlier study')}</div>
    ${dividedView.rear(data)}
    <details id="prior-front"><summary>Can the hands move past the gear?</summary>
      ${source('front-share.md','Earlier study')}${dividedView.cargo(data,true)}
    </details>
    <details id="prior-cargo"><summary>Why moving everything behind the body failed</summary>
      ${source('cargo.md','Earlier study')}${dividedView.cargo(data)}
    </details>
    <details id="prior-range"><summary>Did one speed work at all seven weights?</summary>
      ${source('approach-range.md','Speed study')}${rangeStudy()}
    </details>
    <details id="prior-approach"><summary>How slowing down changed the climb</summary>
      ${source('approach-study.md','Speed study')}
      <div id="approach-check">${approachResult(60)}</div>
    </details>
    <details id="prior-motion"><summary>Original climb and contact forces</summary>
      ${source('traction-motion.md','Original study')}${tractionMotion()}
    </details>
    <details id="prior-traction"><summary>What would the climbing gear weigh?</summary>
      ${source('traction-ledger.md','Drive estimates')}${tractionStudy()}
    </details>
    <details id="prior-weight"><summary>Why the older design failed the balance check</summary>
      ${source('weight-study.md','Earlier study')}${weightStudy()}
    </details>
    <details id="prior-pair"><summary>Would smaller boxes work?</summary>
      ${source('pair-clearance.md','Earlier study')}${dividedView.pair(data)}
    </details>
    <details id="prior-flank"><summary>Earlier balance test with the sides available</summary>
      ${source('flank.md','Earlier study')}${dividedView.flank(data)}
    </details>
    <details id="prior-lateral"><summary>Earlier test with a gap between front and back</summary>
      ${source('lateral.md','Earlier study')}${dividedView.lateral(data)}
    </details>
    <div class="line"><h3>Why the hands need space</h3>${source('divided.md','Earlier study')}</div>
    ${dividedView.panel(data)}
    <details id="prior-posture"><summary>Compare the earlier rear and side boxes</summary>
      ${source('posture.md','Rear and side layout study')}${postureView.panel(data)}
    </details>
    <details id="prior-start"><summary>Earlier balance tests with the rear boxes</summary>
    ${source('spatial-start.md','Starting balance')}
    <p>The original simulation counted the weight of the boxes at the centre of the upper body. Moving that same ${estimate.driveAndPowerKg.toFixed(1)} kg behind the body left the model rotating after four seconds. We stopped before the climb.</p>
    ${balanceView.panel(data)}</details>
    <a class="link" href="#packsize">Compare the space needed for this equipment</a>
    <details><summary>Earlier equipment totals</summary>
    <table><thead><tr><th>Person</th><th>Estimated gear</th><th>Combined</th></tr></thead>
    <tbody>${estimate.scenarios.retained.map(r=>`<tr><th>${r.personKg} kg</th>
      <td>${r.equipmentKg.toFixed(1)} kg</td><td>${r.combinedKg.toFixed(1)} kg</td></tr>`).join('')}</tbody></table>
    <p>These are comparison loads from an earlier inventory. The estimate includes the entire line. The motor pair is counted once.</p>
    ${source('segment-results.md','Earlier climb tests')} ${source('carried-mass.md','Mass assumptions')} ${source('carried-middle.md','110 kg and mass assumptions')} ${source('carried-reverse.md','60 and 120 kg')}</details>
    <details><summary>Earlier comparison including 90 kg</summary>
      <p>Minimum share of wall force at the less loaded contact. The model checks for at least 10% with and without a simulated forward disturbance.</p>
      <table><thead><tr><th>Person</th><th>Steady</th><th>Disturbed</th></tr></thead>
      <tbody>${estimate.scenarios.retained.map(r=>`<tr><th>${r.personKg} kg</th>
        <td>${share(r.personKg,0)}</td><td>${share(r.personKg,1)}</td></tr>`).join('')}</tbody></table>
      <p>The climb model assumes a mass distribution independently of the 3D viewer. ${source('carried-balance.md','Simulation details')}</p>
    </details>
  </section>`;
}
function rangeRows(filter){
  const {rows,minimum}=data['approach-results'];
  return [...new Set(rows.map(r=>r.kg))].sort((x,y)=>x-y).map(kg=>{
    const selected=rows.filter(r=>r.kg===kg&&(filter==='all'||r.sign===Number(filter)));
    const peak=Math.max(...selected.map(r=>r.peakM)),share=Math.min(...selected.map(r=>r.share));
    const ok=selected.every(r=>r.passed);
    return `<tr><th scope="row">${kg} kg${ok?'':'<strong>Check failed</strong>'}</th>
      <td>${(peak*100).toFixed(2)} cm</td>
      <td><div class="range-share">
        <svg viewBox="0 0 50 14" aria-hidden="true" preserveAspectRatio="none">
          <rect width="50" y="2" height="10" fill="#dce6ee"/>
          <rect width="${100*share}" y="2" height="10" fill="${share<minimum?'#a94319':'#216b80'}"/>
          <line x1="${minimum*100}" x2="${minimum*100}" y2="14" stroke="#10273a" stroke-width="2" vector-effect="non-scaling-stroke"/>
        </svg>
        <b>${(100*share).toFixed(2)}%</b>
      </div></td></tr>`;
  }).join('');
}
function rangeStudy(){
  const {rows,equipment,limit,minimum}=data['approach-results'];
  const count=rows.filter(r=>r.passed).length;
  return `<div id="range-check">
    <div>
      <p class="range-score"><strong>${count} of ${rows.length}</strong> conditions passed</p>
      <p>We simulated a 50 cm climb with ${equipment} kg of gear. Each wearer model tried the same slower speed in a steady climb and with a disturbance in each direction.</p>
      <p>The height limit was ${(limit*100).toFixed(1)} cm. Each wall contact had to carry at least ${100*minimum}% of the wall force, marked by the black line.</p>
      <p class="fine">Each weight had its own starting position. Whether the gear fits on the full-body model is still open.</p>
    </div>
    <div class="range-plot">
      <div role="group" aria-label="Compare disturbance directions" class="range-filter">
        ${[['all','Worst'],['0','Steady'],['1','Forward'],['-1','Reverse']].map(([key,label])=>
          `<button data-range-case="${key}" aria-pressed="${key==='all'}">${label}</button>`).join('')}
      </div>
      <table aria-label="Climb height and contact force">
        <thead><tr><th>Wearer</th><th>Peak</th><th>Lowest share</th></tr></thead>
        <tbody>${rangeRows('all')}</tbody>
      </table>
      <p aria-live="polite" class="fine">Worst shows the highest rise and lowest contact share separately across all directions.</p>
    </div>
  </div>`;
}
function approachResult(kg){
  const rows=data['approach-study'].filter(r=>r.kg===kg);
  const baseline=rows.find(r=>r.scale===1),slow=rows.find(r=>r.scale<1);
  const path=r=>r.trace.map(([t,y])=>`${((t-5)*100).toFixed(2)},${((.6-y)*800).toFixed(3)}`).join(' ');
  const legend=(r,name)=>`<div class="rise-key"><span>${name}</span><strong>${(100*r.peak).toFixed(2)} cm</strong></div>`;
  return `<div class="approach-summary">
    <div class="trial-people" role="group" aria-label="Simulated wearer mass">Wearer
      ${[60,120].map(n=>`<button data-approach="${n}" aria-pressed="${kg===n}">${n} kg</button>`).join('')}
    </div>
    <div class="rise-keys">${legend(baseline,'Original peak')}${legend(slow,'Slower peak')}</div>
    <p>Lowering the requested speed by 10% reduced the peak by <strong>${((baseline.peak-slow.peak)*1000).toFixed(1)} mm</strong>. ${baseline.motion?'Both climbs met the motion checks.':'Only the slower climb met the motion checks.'}</p>
    <p class="fine">The virtual model carried 40 kg of gear, with 16 kg on the lower body. These steady climbs used no external disturbance.</p>
  </div>
  <div class="approach-chart" role="img" aria-label="Simulated height from 5 to 9 seconds. Original peak ${(baseline.peak*100).toFixed(2)} cm and slower peak ${(slow.peak*100).toFixed(2)} cm.">
    <div class="rise-scale"><span>57.5 cm</span><span>50 cm</span><span>40 cm</span><span>30 cm</span></div>
    <div class="rise-plot">
      <svg viewBox="0 0 400 240" preserveAspectRatio="none" aria-hidden="true">
        <rect width="400" height="20" fill="#fff0e7"/>
        <path d="M0 20H400" stroke="#aa4118" stroke-dasharray="5 4"/>
        <path d="M0 80H400" stroke="#37516a" stroke-dasharray="4 4"/>
        <path d="M0 160H400 M0 239.5H400" stroke="#cedae4"/>
        <polyline points="${path(baseline)}" stroke="#ab4819"/>
        <polyline points="${path(slow)}" stroke="#106889"/>
      </svg>
      <div class="rise-times"><span>5 s</span><span>6 s</span><span>7 s</span><span>8 s</span><span>9 s</span></div>
    </div>
    <p class="fine">The target is 50 cm. The shaded area is above the 57.5 cm limit.</p>
  </div>`;
}
function trialHeight(kg){
  const {limit,target,rows}=data['traction-motion'];
  const group=rows.filter(r=>r.kg===kg);
  const peak=Math.max(...group.map(r=>r.peak)),ok=group.every(r=>r.completed);
  return `<div class="trial-height ${ok?'':'too-high'}">
    <strong>${ok?'All six climbs passed the motion checks.':'All six climbs rose too high.'}</strong>
    The highest point was ${(peak*100).toFixed(2)} cm. The target was ${100*target} cm and the study allowed up to ${(100*limit).toFixed(1)} cm.
  </div>`;
}
function tractionBars(kg){
  const {criterion,rows}=data['traction-motion'];
  const selected=rows.filter(r=>r.kg===kg);
  return [0.4,0.5].map(lower=>{
    const group=selected.filter(r=>r.lower===lower);
    const bars=[['Steady',0],['Forward',1],['Reverse',-1]].map(([label,sign])=>{
      const {share}=group.find(r=>r.sign===sign);
      const low=share==null||share<criterion;
      const mark=share==null?'Unknown':(100*share).toFixed(2)+'%';
      return `<div class="trial-row">
        <span>${label}</span>
        <svg aria-hidden="true" viewBox="0 0 50 16" preserveAspectRatio="none">
          <rect y="3" width="50" height="10" fill="#d8e4ec"/>
          <rect y="3" width="${100*share}" height="10" fill="${low?'#ad481d':'#206782'}"/>
          <line x1="${100*criterion}" x2="${100*criterion}" y2="16" stroke="#10273a" stroke-width="2" vector-effect="non-scaling-stroke"/>
        </svg>
        <b>${mark}</b>
        ${low?'<strong>Below threshold</strong>':''}
      </div>`;
    }).join('');
    return `<div><h3>${lower*100}% of gear on lower body</h3>${bars}</div>`;
  }).join('');
}
function tractionMotion(){
  const {trial,criterion}=data['traction-motion'];
  return `<div id="trial-check">
    <p>We simulated a climb with <strong>${trial} kg of equipment</strong>. We changed how much moved with the lower body, then tested a steady climb and disturbances in both directions.</p>
    <div class="trial-people" role="group" aria-label="Simulated wearer mass">Wearer
      <button data-trial="60" aria-pressed="true">60 kg</button>
      <button data-trial="120" aria-pressed="false">120 kg</button>
    </div>
    <div class="trial-outcome" aria-live="polite">${trialHeight(60)}</div>
    <p>Both contacts stayed loaded. Each bar shows the lowest share of wall force carried by the less loaded of two contacts. The black line marks the ${criterion*100}% study threshold. An even split is 50%.</p>
    <div class="trial-bars" aria-live="polite">${tractionBars(60)}</div>
    <p class="fine">The simulation treats the equipment as two masses. We have yet to fit the parts into either distribution. ${source('traction-support.md','What still needs to fit')}</p>
  </div>`;
}
function tractionStudy(){
  const study=data['traction-ledger'],target=study.trialKg;
  const range=(values,digits=1)=>{
    const rounded=[...new Set(values.map(x=>x.toFixed(digits)))];
    return rounded.join('–')+' kg';
  };
  const scale=Math.ceil(Math.max(target,...study.cases.flatMap(c=>c.endpoints.map(v=>v.stressSubtotalKg))))+1;
  const comparison=study.cases.map(({name,endpoints})=>{
    const mass=endpoints.map(v=>v.stressSubtotalKg),base=endpoints.at(-1).subtotalKg;
    const gaps=endpoints.map(v=>v.stressResidualKg);
    const over=gaps[0]<0;
    const label=over?range(gaps.map(v=>-v),2)+' over':range(gaps.slice().reverse(),2)+' left';
    return `<div class="traction-row">
      <div class="line"><strong>${esc(name)}</strong><b class="${over?'over':''}">${label}</b></div>
      <svg class="traction-track" aria-hidden="true" viewBox="0 0 ${scale} 20" preserveAspectRatio="none">
        <rect y="4" width="${base}" height="12" fill="#206782"/>
        <rect x="${base}" y="4" width="${study.stressKg}" height="12" fill="#91b9ce"/>
        <line x1="${target}" x2="${target}" y2="20" stroke="#10273a" stroke-width="2" vector-effect="non-scaling-stroke"/>
      </svg>
      <div class="fine">${range(mass)} counted so far</div>
    </div>`;
  }).join('');
  return `<div id="traction-check">
    <div><p><strong>The ${money(study.archivedCalipersUsd)} estimate covers four calipers in the older winding design.</strong> The climb simulation uses a different drive. It borrowed the old weight for comparison. We still lack a total price for either design.</p>
    <p>We compared two gearbox families for the climb. Both include the motors, battery, controls, brakes and allowances for the harness and lines.</p>
    <p class="fine">The lighter estimate leaves about 2 kg for everything missing, including line handling. The separate support study checks those assumptions.</p></div>
    <div class="traction-plot"><h3>Against the old ${target} kg trial</h3>
      <div class="traction-key"><span>Partial estimate</span><span>Old allowances</span></div>
      ${comparison}
      <p class="fine">The bars show the high estimates. The marker shows ${target} kg of equipment. Both estimates include ${study.stressKg.toFixed(1)} kg borrowed from the old design for the frame, interfaces and limiters.</p>
    </div>
  </div>`;
}
function weightStudy(){
  const w=data['weight-report'],price=c.caliperComparison;
  return `<div id="weight-check">
    <div><p><strong>The old study varied caliper and gear weights.</strong> Together they account for 19 kg of the estimated 35.3 kg upper load.</p>
    <p>We varied each of ${w.categories} weight estimates by up to 25%, one at a time. All ${w.designs} layouts still failed the balance check on the short model at ${w.wearer} kg.</p>
    <p class="fine">Changing several weights together left some cases undecided. No layout is cleared for use.</p></div>
    <div class="offset-bars"><h3>Four calipers in the old design</h3>
      <div class="line"><strong>${money(price.additional)}</strong> ${link(price.source,'Listed price')}</div>
      <p>That is ${money(price.additional-c.target)} above the old ${money(c.target)} project target before other parts or delivery.</p>
      <p class="fine">Catalogue comparison only. No purchase proposed.</p></div>
    </div>`;
}
function gearedResult(index){
  const d=data['geared-screen'],r=d.integrated[index],price=r.prices[0];
  const inv=data['line-inventory'],full=inv.rows.find(q=>q.seller===r.seller);
  const label=r.ratedNm===null?`The listing gives ${r.otherNm} Nm without saying whether that is a continuous rating.`:
    `The listing gives ${r.seller==='Xrobo'?'about ':''}${r.ratedNm} Nm rated torque. For a 120 kg wearer, the ideal estimate is ${r.ideal120Nm.toFixed(2)} Nm per side with 40 m of rope, or ${r.dry120Nm.toFixed(2)} Nm without its weight.${r.seller==='Xrobo'?' That is too close to call.':''}`;
  return `<div class="geared-stats">
    <div><span>Gear with 40 m</span><strong>${r.partialKg.toFixed(1)} kg</strong></div>
    <div><span>New items priced</span><strong>${money(price.newUsd)}</strong></div>
    <div><span>Including past spending</span><strong>${money(price.withPaidUsd)}</strong></div></div>
    <p class="line-balance"><strong>With ${inv.availableM} m the partial weight is ${full.partialKg.toFixed(2)} kg.</strong>
    That is ${Math.abs(full.room25Kg).toFixed(2)} kg ${full.room25Kg<0?'over':'under'} 25 kg before missing parts.
    Two stock lengths would bring the listed items to ${money(full.twoStockNewUsd)} new or ${money(full.twoStockWithPaidUsd)} including past spending.</p>
    ${stockEffect(r.seller)}
    <p>${label} The earlier simulation with 30 kg of gear reached ${d.peakNm.toFixed(2)} Nm of line load on one side during ascent.</p>`;
}
function gearLoads(person){
  const estimates=data['light-gear'][person];
  const labels=['30 kg reference','25 kg, same split','25 kg, more below'];
  const rows=estimates.map((r,i)=>{
    if(!r.complete)return `<div>${labels[i]} · Incomplete comparison</div>`;
    return `<div class="load-row"><span>${labels[i]}</span>
      <div class="load-track"><svg viewBox="0 0 25 1" preserveAspectRatio="none" aria-hidden="true"><rect width="${r.peak}" height="1"/></svg></div>
      <strong>${r.peak.toFixed(2)} Nm</strong></div>`;
  });
  const last=estimates[2];
  const share=[...new Set(last.fraction.map(v=>Math.round(100*v)+'%'))].join(' to ');
  return `${rows.join('')}<p class="fine">The marker shows 20 Nm for comparison. ${last.complete?
    `With 6.19 kg on the lower body, the share of line travel above that mark was ${share} across sides and runs.`:
    'The second weight split needs further review.'} This compares simulated loads only.</p>`;
}
function driveWindow(index,fraction){
  const stats=data['drive-window'],unit=data['geared-screen'].integrated[index];
  const row=stats.options.find(r=>r.seller===unit.seller&&r.fraction===Number(fraction));
  const w=row.window;
  const verdict=!w?'Rated torque unknown':w.overlap?'Possible on paper':'No overlap';
  const detail=!w?'The 30 Nm figure has no confirmed rating, so we cannot compare it.':
    w.overlap?'The speed and torque limits allow a common ratio in this model.':
    'The ratio needed for torque would require more speed than we assumed available.';
  return `<div class="geared-stats">
    <div><span>${esc(row.seller)} comparison</span><strong>${verdict}</strong></div>
    <div><span>Room at 25 kg with 40 m</span><strong>${Math.round(row.remainingAt25Kg*1000)} g</strong></div></div>
    <p>${detail} The weight left must cover both sides and every missing part.</p>`;
}
function drivePanel(){
  const stats=data['drive-window'];
  if(!stats)return '';
  return `<div class="load-study" id="drive-window">
    <div class="line"><h3>Could spare speed make up for lower torque?</h3>${source('drive-window.md','Calculation')}</div>
    <p>Across both wearer weights and all three gear loads, one side needed up to ${stats.peakW.toFixed(1)} W to pull in line. During payout, up to ${stats.reverseW.toFixed(1)} W flowed back. Braking remains unverified.</p>
    <label for="window-share">Assumed share of listed speed and torque</label>
    <select id="window-share"><option value="0.75">75% of each</option><option value="1">100% of each</option></select>
    <div id="window-result" aria-live="polite">${driveWindow(1,.75)}</div>
    <p class="fine">We assumed a 15% loss in the extra transmission. This checks take-up only. The listings give no verified operating curve for this comparison.</p>
  </div>`;
}
function gearedPanel(){
  const d=data['geared-screen'];
  return `<section class="card inset wide" id="geared-study">
    <div class="line"><h2>Could the rig weigh closer to 25 kg?</h2>${source('geared-screen.md','Evidence')}</div>
    <p>Compare two compact geared motors with the separate motors, gears and brakes in the ${d.originalKg[0].toFixed(1)} to ${d.originalKg[1].toFixed(1)} kg estimate. These figures count one M/L harness and 40 m of rope.</p>
    <p>The simulation tracks 25 m on each side. Counting all 50 m adds 0.82 kg. One priced length is 45.72 m. ${source('line-inventory.md','Check the inventory')}</p>
    <label for="geared-choice">Catalogue example</label>
    <select id="geared-choice">${d.integrated.map((r,i)=>`<option value="${i}" ${i===1?'selected':''}>${esc(r.seller)}</option>`).join('')}</select>
    <div id="geared-result" aria-live="polite">${gearedResult(1)}</div>
    <p class="fine">The listings disagree. Braking performance and fit are unknown. Battery and control costs remain open. These figures are for comparison only.</p>
    <div class="load-study">
      <div class="line"><h3>Peak line torque during ascent</h3>${source('light-gear.md','Simulation')}</div>
      <label for="load-person">Simulated wearer</label>
      <select id="load-person"><option value="120">120 kg</option><option value="60">60 kg</option></select>
      <div id="load-result" aria-live="polite">${gearLoads('120')}</div>
    </div>
    ${drivePanel()}
  </section>`;
}
function pairLimits(index,which){
  const p=data['basket-limits'],r=p.stock[index],c=r.cases[which];
  const unknown=Object.entries(r.wornGrams).filter(([,g])=>g===null).map(([s])=>s);
  const range=values=>[...new Set(values.map(v=>v.toFixed(2)))].join(' to ')+' kg';
  const cash=c.roomUsd<0?`Already ${money(-c.roomUsd)} above the old target before replacements.`:
    `${money(c.roomUsd)} left for replacements and all missing costs combined.`;
  const after=c.afterCellsUsd.map(n=>money(n)).join(' or ');
  return `<div class="basket-limits">
    <div><b>${range(r.partialKg)} before changes</b>
      <p>Includes ${p.metres} m of rope, frame and roller allowances and one harness.${unknown.length?
        ' Only M/L has a recorded weight. Weights for '+esc(unknown.join(' and '))+' remain unknown.':''}</p></div>
    <div><b>${cash}</b>
      <p>The replacements and everything still missing would need to fit within ${range(c.roomKg)}.</p></div>
  </div>
  <p class="fine">After allowing for battery cells alone, the balance would be <b>${after}</b>. Both listings showed sold out.${c.afterCellsUsd.some(v=>v<0)?' Negative amounts mean a shortfall.':''}</p>`;
}
function basketResult(index){
  const p=data['drive-prices'],r=p.stock[index];
  const entries=[['Already paid',p.paidUsd],['Rope and harness stock',r.harnessAndLineUsd],['Two limiters',p.limiterPairUsd],['Two gearboxes',p.gearPairUsd],['Two brakes',p.brakePairUsd]];
  return `<div class="basket-total"><b>${money(r.withPaidUsd)}</b> partial cost · ${money(-r.leftUsd)} over the old target</div>
    <div class="basket-columns"><div>${entries.map(([label,value])=>`<div class="line fine"><span>${label}</span><b>${money(value)}</b></div>`).join('')}
      <div class="line fine basket-new"><span>New items only</span><b>${money(r.newListedUsd)}</b></div></div>
    <div><b>${esc(r.harness)} · ${esc(r.sizes[0].join(' + '))}</b>
      <p>${r.outside.toLocaleString('en-US')} of ${p.sample.toLocaleString('en-US')} survey heights fall outside these sizes. The other records still need a fit check. Only one harness is worn at a time.</p>
      <p>The complete battery, frame, installation, protection and review still need prices.</p></div></div>`;
}
function driveBasket(){
  const p=data['drive-prices'],q=data['equal-motion'].price;
  return `<section class="card inset wide" id="drive-prices">
    <div class="line"><h2>What would have to get lighter and cheaper?</h2>${source('drive-prices.md','Price check')}</div>
    <p>The three drive component pairs, rope and previous spending already exceed ${money(p.historicalUsd)} by ${money(-p.beforeHarnessUsd)} before any harness. The examples include open-box gears and used brakes. No purchase proposed.</p>
    <p class="fine" id="gear-credit">Even subtracting one gearbox (${money(q.gearUsd)}) from the cheapest listed basket leaves ${money(q.reducedNewUsd)} in new items and ${money(q.reducedPartialUsd)} including past spending. No saving is confirmed. ${source('equal-motion.md','Why equal travel still uses two drives')}</p>
    <label for="basket-choice">Harnesses sharing the same drive</label>
    <select id="basket-choice">${p.stock.map((r,i)=>`<option value="${i}" ${i===3?'selected':''}>${esc(r.harness)} · ${r.count} size${r.count===1?'':'s'}</option>`).join('')}</select>
    <div aria-live="polite" id="basket-result">${basketResult(3)}</div>
    <div class="limit-study">
      <label for="pair-choice">Which parts would change?</label>
      <select id="pair-choice">${data['basket-limits'].stock[0].cases.map((c,i)=>
        `<option value="${i}" ${i===3?'selected':''}>${c.change.map(g=>({brake:'Brakes',gear:'Gearboxes',limiter:'Limiters'})[g]).join(' + ')}</option>`).join('')}</select>
      <div aria-live="polite" id="pair-result">${pairLimits(3,3)}</div>
      <p class="fine">Compared with 30 kg of equipment and $2,000 including past spending. All functions still need to be covered. ${source('basket-limits.md','Check weights and assumptions')}</p>
    </div>
    <p class="fine">A separate, unverified powered ascender listing would cost ${money(p.integrated[1].pairUsd)} for two even if the discount applied twice. Its weight and functions are unknown.</p>
  </section>`;
}
function budgetPosition(total){
  const p=data['budget-preferences'];
  const delta=Math.round(100*(total-p.preferredTotal))/100;
  const room=Math.round(100*(p.stretchTotal-total))/100;
  return {preferred:money(Math.abs(delta))+(delta>0?' over':delta<0?' under':' at target'),
          stretch:money(Math.abs(room))+(room<0?' over':' left')};
}
function roomExamples(){
  return [...data['harness-room'].examples,...data['brake-options'].examples];
}
function nineClip(){
  const clip=data['nine-clip'];
  if(!clip)return '';
  const rows=[['Three markers','original'],['Four markers','alternative'],['Both estimates','common'],
    ['Same parts in both','pair']];
  return `<div class="stock-check" id="nine-clip">
    <h3>What did the sample miss?</h3>
    <p>In the first recording, we compared two ways to estimate waist movement. We checked 3,224 instants on 13 shapes. Each crossing count requires agreement on both meshes.</p>
    <table aria-label="Drawings with crossings out of 41,912 comparisons">
      <thead><tr><th scope="col">Waist estimate</th><th scope="col">Flat</th><th scope="col">Stack</th></tr></thead>
      <tbody>${rows.map(([label,key])=>`<tr><th scope="row">${label}</th>
        <td>${clip.flat[key]}</td><td>${clip.stack[key]}</td></tr>`).join('')}
      </tbody>
    </table>
    <p>Both estimates flagged the same drawing at ${clip.flat.times} distinct times for Flat and ${clip.stack.times} for Stack. Checking every twelfth frame missed all of them.</p>
    <p>Another 504 instants had only three markers. We counted those separately. We could not check 618 incomplete instants.</p>
    ${source('nine-clip.md','See the first recording and missed crossings')}
  </div>`;
}
function nineDrawings(){
  const palette={brake:['Brakes','#3669a3'],drive:['Drives','#148878'],power:['Power','#c67b27'],
    limiter:['Limiters','#735697'],controller:['Electronics','#697b8e']};
  function draw(item,marked){
    const [x,y,z]=item.centre,[w,h,d]=item.mm.map(v=>v/2);
    const [label,baseColor]=palette[item.key==='other'?'controller':item.key];
    const color=marked?(marked.includes(item.index)?'#ca481c':'#93adbf'):baseColor;
    function point(a,b,c){
      const u=x+a*w,v=y+b*h,t=z+c*d;
      return [266+.94*u+.38*t,427+.125*u-.92*v-.30*t].map(k=>k.toFixed(1)).join(',');
    }
    const a=point(-1,-1,-1),b=point(1,-1,-1),c=point(1,1,-1),e=point(-1,1,-1);
    const f=point(-1,1,1),g=point(1,1,1),j=point(1,-1,1);
    const face=(vertices,fill)=>`<polygon points="${vertices.join(' ')}" fill="${fill}"/>`;
    return `<g stroke="#f3f7f9" stroke-width="1.4"><title>${label}</title>
      ${face([a,b,c,e],color)}${face([e,c,g,f],color)}${face([b,j,g,c],color)}
      <g opacity=".23" stroke="none">${face([e,c,g,f],'white')}${face([b,j,g,c],'#061625')}</g>
    </g>`;
  }
  function card(mode,title,recording){
    const r=data['nine-boxes'][mode];
    const distance=({centre:[x,y,z]})=>.38*x+.36*y-z;
    const ordered=r.items.slice().sort((a,b)=>distance(a)-distance(b));
    return `<div>
      <strong>${title}</strong><span>${r.width} wide × ${r.height} high × ${r.depth} deep (mm)</span>
      <svg viewBox="0 0 510 490" role="img" aria-label="${title} layout seen from behind">
        ${ordered.map(item=>draw(item,recording?.boxes)).join('')}
      </svg>
      ${recording?`<b>${recording.drawings} drawings with crossings</b><span>${recording.times} recorded instants</span>`:
        `<b>Poses with crossings · ${r.fixed} → ${r.adjusted} of ${r.samples}</b>`}
    </div>`;
  }
  return {card,palette};
}
function heelCases(key){
  const rows=data[key];
  return Array.isArray(rows)&&rows.length===27&&rows.every(r=>Number.isFinite(r.heelMm))?rows:[];
}
function heelComparison(kg,shape,pack='nine-load'){
  const rows=heelCases(pack).filter(r=>r.kg===kg&&r.shape===shape).sort((a,b)=>a.pairKg-b.pairKg);
  if(rows.length!==3)return '<p>Comparison unavailable for this model.</p>';
  // Keep the heel at zero on the same scale across all models and both packs.
  const all=[...heelCases('nine-load'),...heelCases('nine-pack')];
  const span=Math.max(1,...all.map(r=>Math.abs(r.heelMm)));
  const format=x=>x===0?'0':(x<0?'−':'+')+(Math.abs(x)<.005?Math.abs(x).toPrecision(1):Math.abs(x).toFixed(2));
  const complete=rows.filter(r=>r.stop===null&&r.fullShare!=null).length;
  const flatStop=kg===60&&shape==='short'&&rows.some(r=>r.stop==='flat start');
  return `<div class="heel-grid">
    <b>Brakes</b><b>All gear</b><b class="heel-axis">Heel</b><b>Margin</b>
    ${rows.map(r=>`<span>${r.pairKg.toFixed(2)} kg</span><span>${r.gearKg.toFixed(2)} kg</span>
      <svg class="heel-track" aria-hidden="true" viewBox="0 0 100 22" preserveAspectRatio="none">
        <rect y="5" width="100" height="12" fill="#e8eff4"/>
        <rect y="5" height="12" x="${50+50*Math.min(0,r.heelMm)/span}" width="${50*Math.abs(r.heelMm)/span}" fill="${r.heelMm<0?'#aa471e':'#147869'}"/>
        <path d="M50 0V22" stroke="#345974" vector-effect="non-scaling-stroke"/>
      </svg>
      <strong>${format(r.heelMm)} mm</strong>`).join('')}
    </div>
    <p>The ${shape} ${kg} kg model reached full line support in <strong>${complete} of 3</strong> static checks. These checks do not test a moving climb.</p>
    ${flatStop?`<p>The flat-foot failures occurred before the lines took any load. The simulated climb starts with tension already on the lines. The separate ${source('nine-stance.md','balance check under tension')} leaves the transition into that stance untested.</p>`:''}`;
}
function chestSpace(){
  return `<section class="card wide chest-space" id="chest-space" aria-labelledby="chest-space-title">
    <div>
      <div class="eyebrow">Storage study &middot; All three drawings</div>
      <h2 id="chest-space-title">What fits in front of the chest?</h2>
      <p>We divided the space into small cubes. If any drawing touched a cube or might surround it, we set the cube aside. Add more movements to see what stays open.</p>
      <div role="group" class="space-samples" aria-label="Movement samples">
        ${data.chestSpace.views.map((v,i)=>`<button type="button" data-sample="${i}" aria-pressed="${i===2}">${v.samples} samples</button>`).join('')}
      </div>
      <div class="space-stats" aria-live="polite"></div>
      <p class="turn-note">Purple marks the largest block of open cubes. The guard around each cube can exclude empty space. A finer check lets the edges fall between grid lines. Even then, the short drawing limits a single box aligned with this grid to at most 3.77 L. The original 50 m comparison needs 4.24 L.</p>
      <div class="motion-links">${source('nine-map-transfer.md','Read comparison')}${source('nine-map-adjust.md','Adjustment limits')}</div>
    </div>
    <div class="space-slice">
      <svg viewBox="0 0 320 240" role="img" aria-label="Chest space seen from the front"></svg>
      <div class="space-key"><span>Excluded</span><span>Open</span><span>Box</span></div>
      <label><span>Near chest</span><input type="range" min="1" max="8" value="2" aria-label="Depth layer"><span>Farther out</span></label>
      <div class="space-layer"></div>
    </div>
  </section>`;
}
function mountChestSpace(){
  const root=$('#chest-space');
  if(!root)return;
  const {views,dims:[nx,ny,nz],cellMm}=data.chestSpace;
  const slider=root.querySelector('input'),map=root.querySelector('.space-slice svg');
  const buttons=root.querySelectorAll('[data-sample]');
  let current=2;
  function draw(){
    const view=views[current],box=view.box,z=Number(slider.value)-1;
    const blocked=new Set(view.blocked),square=[];
    let open=0,shown=0;
    for(let y=0;y<ny;y++)for(let x=0;x<nx;x++){
      const used=blocked.has(x+nx*(y+ny*z));
      const inside=[x,y,z].every((v,k)=>v>=box.lo[k]&&v<box.hi[k]);
      if(!used)open++;
      if(inside)shown++;
      const fill=used?'#ced8df':inside?'#774da7':'#1a8679';
      square.push(`<rect x="${20*x+1}" y="${20*(ny-1-y)+1}" width="18" height="18" rx="3" fill="${fill}"/>`);
    }
    map.innerHTML=square.join('');
    const msg=`Layer ${z+1} of ${nz} · ${open} open cubes, ${shown} in the box`;
    map.setAttribute('aria-label',msg);
    root.querySelector('.space-layer').textContent=msg;
    const total=(nx*ny*nz-blocked.size)*cellMm**3/1e6;
    root.querySelector('.space-stats').innerHTML=`<span><b>${total.toFixed(2)} L</b>All open cubes</span><span><b>${box.litres.toFixed(2)} L</b>Largest grid box</span>`;
  }
  buttons.forEach(button=>button.onclick=()=>{
    current=Number(button.dataset.sample);
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
    draw();
  });
  slider.oninput=draw;
  draw();
}
function turnPreview(){
  const counts=data['nine-turn-joint'];
  return `<section class="card wide turn-view" id="turn-view" aria-labelledby="turn-heading">
    <div>
      <div class="eyebrow">Full-body model &middot; Fit study</div>
      <h2 id="turn-heading">Where could the line go?</h2>
      <p>Teal shows the smaller space around the hips. Orange marks the parts we removed to clear more body shapes. Toggle the orange layer to compare.</p>
      <label class="turn-profile">Storage test
        <select id="turn-position">
          <option value="region">Available space &middot; both hips</option>
          <option value="adjust">Adjustable height &middot; 1.50 L</option>
          <option value="lower">Behind hips · 1.90 L</option>
          <option value="small">Chest · 2.16 L</option>
          <option value="raised">Chest · 4.24 L</option>
          <option value="front-compact">Front · compact</option>
          <option value="front-wide">Front · wide</option>
          <option value="sides">Both sides</option>
          <option value="rear-compact">Back · compact</option>
          <option value="rear-wide">Back · wide</option>
        </select>
      </label>
      <label class="turn-profile">Body drawing
        <select id="turn-shape">${data['nine-profile-link'].map(p=>
          `<option value="${p.shape}" ${p.shape==='tall'?'selected':''}>${p.shape[0].toUpperCase()+p.shape.slice(1)} · ${p.statureMm/10} cm</option>`).join('')}
        </select>
      </label>
      <div class="turn-poses" role="group" aria-label="Model pose">
        ${['Standing','Left turn','Right turn','Reach'].map((label,i)=>`<button type="button" data-pose="${i}" aria-pressed="false">${label}</button>`).join('')}
      </div>
      <button class="missed-reach" type="button" data-pose="4" aria-pressed="false">Hand conflict · short model</button>
      <button class="missed-reach" type="button" data-pose="5" aria-pressed="false">Thigh band conflict · tall model</button>
      <button class="missed-reach" type="button" data-pose="6" aria-pressed="false">Blue boxes &middot; hand conflict</button>
      <button class="missed-reach" type="button" data-pose="7" aria-pressed="true">Teal space &middot; same reach</button>
      <div class="turn-controls">
        <label>Rotate view <input type="range" min="-180" max="180" value="-20" aria-label="Rotate view in degrees"></label>
        <label><input id="turn-equipment" type="checkbox" checked> Show equipment</label>
        <label><input id="turn-reserve" type="checkbox" checked> Show storage test</label>
        <label id="turn-cut-label"><input id="turn-cut" type="checkbox" checked> Show removed parts</label>
      </div>
    </div>
    <div class="turn-model">
      <canvas width="570" height="700" role="img" aria-label="Model with curved right hip panel" hidden></canvas>
      <span role="status">Loading model…</span>
    </div>
    <div>
      <div id="turn-clash" role="status"></div>
      <details class="source-list"><summary>Earlier results without storage</summary>
        <div id="turn-reading" aria-live="polite"></div>
      </details>
      <details class="source-list"><summary>How many of 128 separate drawings passed?</summary>
      <table><thead><tr><th>Panel shape</th><th>First 27 poses</th><th>All 51</th></tr></thead>
      <tbody>${[['baseline','Original'],['right','Right curved'],['paired','Both curved']].map(([k,label])=>
        `<tr><th scope="row">${label}</th><td>${counts.old[k]}</td><td>${counts.all[k]}</td></tr>`).join('')}</tbody></table>
      <p>We added 24 right-turn poses to the original checks. Each drawing must clear every pose and pass the standing balance test at both gear weights.</p>
      <p>A separate chest change recovered one more drawing. It remains experimental. ${source('nine-chest-turn.md','Chest study')}</p>
      ${source('nine-turn-joint.md','Compare panel shapes')}</details>
      <div class="motion-links">${source('nine-trim-view.md','Storage layers')}${source('nine-adjust-hit.md','Highlighted hand')}${source('nine-adjust-view.md','Other poses')}${source('nine-band-view.md','Thigh band')}${source('nine-location-link.md','Earlier storage tests')}</div>
    </div>
  </section>`;
}
let turnAssets;
async function mountTurnPreview(){
  const section=$('#turn-view');
  if(!section)return;
  const canvas=section.querySelector('canvas'),status=section.querySelector('[role=status]');
  const angle=section.querySelector('[type=range]'),gear=section.querySelector('#turn-equipment');
  const reserve=section.querySelector('#turn-reserve');
  const buttons=section.querySelectorAll('[data-pose]');
  try{
    const shape=section.querySelector('#turn-shape');
    const reading=section.querySelector('#turn-reading'),where=section.querySelector('#turn-position');
    const notice=section.querySelector('#turn-clash');
    const cut=section.querySelector('#turn-cut');
    turnAssets??=Promise.all(['/api/turn-view','/api/named-views','/api/reserve-view','/api/position-view','/api/high-view','/api/box-view','/api/lower-view','/api/band-view','/api/adjust-view','/api/adjust-hit','/api/trim-view'].map(async url=>{
      const r=await fetch(url);
      if(!r.ok)throw new Error('Unavailable turn data');
      return r.json();
    }));
    const [middle,others,storage,layouts,raised,small,lower,band,adjust,hand,region]=await turnAssets;
    const variants={sides:storage,...layouts.variants,raised,small:small.variants,lower:lower.variants,adjust:adjust.variants,region:region.variants};
    const views={middle,...others};
    if(!section.isConnected)return;
    let selected=7;
    function paint(){
      const reach=raised[shape.value][3],key=where.value;
      const pose=selected>=6?hand.conflict:selected===5?band.conflict:selected===4?small.conflict:selected===3?reach:views[shape.value].poses[selected],w=canvas.width,h=canvas.height;
      const meshes=pose.meshes.filter(m=>m.group!=='reserve'&&(gear.checked||m.group!=='gear'));
      const blocks=selected===7?region.reach.meshes:selected>=4?pose.meshes.filter(m=>m.group==='reserve'):
        selected!==3||key==='small'||key==='lower'||key==='adjust'||key==='region'?variants[key][shape.value][selected].meshes:
        key==='raised'?reach.meshes.filter(m=>m.group==='reserve'):reach.alternatives[key];
      if(reserve.checked){
        meshes.push(...blocks);
        if(key==='region'&&cut.checked){
          const overlay=selected===7?region.reach:region.variants[shape.value][selected];
          meshes.push(...overlay.removed);
        }
      }
      const pixels=fitRender.draw(meshes,w,h,Number(angle.value)*Math.PI/180,.05);
      canvas.getContext('2d').putImageData(new ImageData(pixels,w,h),0,0);
      canvas.setAttribute('aria-label',buttons[selected].textContent+', '+shape.value+' model, '+
                          where.selectedOptions[0].textContent+', equipment '+(gear.checked?'visible':'hidden')+
                          ', storage test '+(reserve.checked?'visible':'hidden')+
                          (key==='region'&&reserve.checked?', removed parts '+(cut.checked?'visible':'hidden'):''));
    }
    function changeShape(){
      if(selected>=6)selected=shape.value!=='tall'?0:where.value==='region'?7:where.value==='adjust'?6:0;
      if(selected===5&&(where.value!=='lower'||shape.value!=='tall'))selected=0;
      if(selected===4&&(where.value!=='small'||shape.value!=='short'))selected=3;
      buttons.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.pose)===selected)));
      const p=data['nine-profile-link'].find(r=>r.shape===shape.value);
      const clear=!p.geometry.harness.length&&!p.geometry.gear.length;
      const summary=(shape.value==='tall'?[60,90,120]:[60,120]).map(kg=>{
        if(kg===90){
          const complete=data['nine-mid'].filter(r=>r.shape===p.shape&&r.endS===24&&r.minWallN>0).length===2;
          return `<tr><th scope="row">90 kg wearer</th><td>${complete?'Finished · motion only':'See motion check'}</td></tr>`;
        }
        const runs=p.runs.filter(r=>r.kg===kg);
        const result=runs.length!==2?'No paired runs':runs.every(r=>r.combined)?
          'Finished with wall support':runs.every(r=>r.endS===22)?'Stopped at 22 s':'Checks incomplete';
        return `<tr><th scope="row">${kg} kg wearer</th><td class="${runs.every(r=>r.combined)?'finished':'stopped'}">${result}</td></tr>`;
      }).join('');
      cut.parentElement.hidden=where.value!=='region';
      cut.disabled=!reserve.checked;
      if(where.value==='region'){
        notice.innerHTML=reserve.checked?
          `<strong>${data.trimLitres.toFixed(2)} litres per side in the drawing</strong><br>${cut.checked?'Orange restores the earlier '+data.regionLitres.toFixed(2)+' L outline.':'Only the smaller shape is visible.'} This is an estimate of available space. ${source('nine-region-trim.md','Why we trimmed it')}`:
          'Storage is hidden. The volume estimate does not count packaging or access.';
      }else if(where.value==='adjust'){
        const result=selected===6?
          '<strong>The left hand clips the blue box</strong><br>The entire hand is highlighted. The model overlap is less than half a millimetre at frame 3817.':
          '<strong>No overlap in this pose</strong><br>The boxes cleared 58 sample poses on 128 drawings. A later reach caught the left hand on two of three separate models.';
        notice.innerHTML=reserve.checked?
          result+' '+source('nine-band-replay.md','See the replay')+' '+source('nine-band-inset.md','Why reducing the size failed'):
          'Storage is hidden. The recorded hand conflict still counts.';
      }else if(where.value==='lower'){
        const result=selected===5?
          '<strong>The left thigh band crosses the gold box</strong><br>Frame 1318 shows the strongest overlap. The entire band is highlighted.':
          '<strong>Two boxes, 1.90 litres in total</strong><br>The boxes cleared the body, but a thigh band crossed the left box in seven frames on the tall drawing.';
        notice.innerHTML=reserve.checked?
          result+' '+source('nine-offset-guard.md','Check the seven frames'):
          'Storage is hidden. The thigh band conflict still counts.';
      }else if(where.value==='small'){
        const explanation=selected===4?
          '<strong>Right hand and thumb overlap the box</strong><br>Frame 790 fell between the original samples. The wall does not explain this overlap.':
          '<strong>No overlap in this pose</strong><br>On the short drawing, a reach between samples still rules out this placement.';
        notice.innerHTML=reserve.checked?
          explanation+' '+source('nine-box-frames.md','See the missed frames'):
          'Storage is hidden. The recorded conflict still counts.';
      }else{
        const result=data['nine-location-link'][p.shape][where.value],hits=result.hits[selected];
        const parts=[...new Set(hits.map(label=>{
          const [,kind,name]=label.split(' / ');
          if(kind==='gear')return 'equipment';
          if(kind==='harness')return 'harness';
          return name==='Trunk'?'torso':name.replace(/^L /,'left ').replace(/^R /,'right ');
        }))];
        const visible=parts.length?'Overlap with '+parts.join(', ')+'.':'No overlap in this pose.';
        const limit=result.minimumKg>60?' The standing test also failed at 60 kg.':
          result.frameMm!==null&&result.frameMm<=0?' The rigid frame also overlaps.':'';
        notice.innerHTML=reserve.checked?
          `<strong>Storage conflicts in ${result.poses} of 51 poses</strong><br>${esc(visible+limit)} ${source(where.value==='raised'?'nine-elevation.md':'nine-place.md','See test')}`:
          `Storage is hidden. The original tests counted the weight without reserving ${source('nine-volume.md','space for the line')}.`;
      }
      reading.innerHTML=`<h3>Without storage</h3>
        <p>${clear?'No crossings in 51 poses.':'Crossings found.'} ${p.minimumKg.both===60?'Standing balance passed from 60 to 120 kg at both equipment weights.':'Standing balance needs review.'}</p>
        ${p.runs.length?`<table aria-label="Return with 30.51 kg of equipment"><tbody>${summary}</tbody></table>
          <p class="turn-note">Separate motion model with 30.51 kg of equipment. The feet briefly left the floor after landing.</p>`:
          '<p>No matching return simulation for this drawing.</p>'}`;
      paint();
    }
    buttons.forEach(btn=>btn.onclick=()=>{
      selected=Number(btn.dataset.pose);
      if(selected===4){
        shape.value='short';
        where.value='small';
        reserve.checked=true;
        angle.value=160;
      }else if(selected>=6){
        shape.value='tall';
        where.value=selected===7?'region':'adjust';
        reserve.checked=true;
        angle.value=-20;
      }else if(selected===5){
        shape.value='tall';
        where.value='lower';
        reserve.checked=true;
        angle.value=30;
      }
      changeShape();
    });
    angle.oninput=gear.onchange=paint;
    where.onchange=()=>{
      angle.value=['region','adjust'].includes(where.value)?-20:where.value==='lower'?20:where.value.startsWith('rear')||where.value==='sides'?36:-140;
      reserve.checked=true;
      changeShape();
    };
    cut.onchange=shape.onchange=reserve.onchange=changeShape;
    changeShape();
    canvas.hidden=false;
    status.hidden=true;
  }catch{
    turnAssets=null;
    status.textContent='Model unavailable. The comparison is still shown.';
  }
}
function swayComparison(){
  const lines=data.sway.map(({points},i)=>`<polyline points="${points.map(([t,x])=>
    (t*50).toFixed(2)+','+(66-10*x).toFixed(2)).join(' ')}"
    fill="none" stroke="${i?'#d45216':'#245476'}" stroke-width="2" vector-effect="non-scaling-stroke"/>`).join('');
  return `<details class="source-list sway"><summary>How long does the model sway?</summary>
    <p>After a small sideways push, both models were still moving 12 seconds later. The curves track the midpoint between the line attachments.</p>
    <div class="compare-fit-key">${data.sway.map(r=>`<span>${r.kg} kg · ${r.energy}% of added energy left</span>`).join('')}</div>
    <div class="sway-plot"><div><span>+5 mm</span><span>0</span><span>−5 mm</span></div>
    <svg viewBox="0 0 600 132" width="100%" height="132" role="img" aria-label="Both models sway four times. Motion fades more slowly in the short 60 kg model." preserveAspectRatio="none">
      <path d="M0 16H600M0 116H600M150 0V132M300 0V132M450 0V132" stroke="#e1e8ef"/>
      <path d="M0 66H600" stroke="#99afc1"/>${lines}</svg>
    <div><span>0 s</span><span>3 s</span><span>6 s</span><span>9 s</span><span>12 s</span></div></div>
    <p>These are the short and tall models with 28.16 kg of equipment and the earlier storage shape. Without the assumed joint resistance, the models kept 99% and 97% of the added energy.</p>
    ${source('nine-hold-decay.md','3D hold test')} &middot; ${source('nine-decay-sensitivity.md','What if the joint offers less resistance?')}
  </details>`;
}
function fitComparison(){
  const d=data.freshFit,t=data.thirdFit;
  const draw=(label,before,after)=>`<div class="compare-fit-row">
    <div><b>${label}</b><span>${before} &rarr; <strong>${after}</strong> of 128</span></div>
    <svg width="100%" height="12" aria-hidden="true">
      <rect width="100%" height="12" fill="#e3eaf0"/>
      <rect width="${100*after/128}%" height="12" fill="#10998d"/>
      <rect width="${100*before/128}%" height="12" fill="#245476"/>
    </svg></div>`;
  return `<div class="compare-fit">
    <h3>How many drawings passed?</h3>
    <div class="compare-fit-key"><span>Earlier shape</span><span>Net gain after trimming</span></div>
    ${draw('Design group',data.regionFit.joint60,data.trimPass)}
    ${draw('Second group',d.before,d.after)}
    ${draw('Third group',t.before,t.after)}
    <details class="source-list"><summary>What did we test?</summary>
      <p>The first group helped shape the space around the hips. We kept the design fixed for the next two groups. Each group used the same 60 poses and a separate standing check for wearer weights from 60 to 120 kg.</p>
      <p>In the third group, the change gained ${t.gained} passes and lost ${t.lost}. Of the remaining failures, ${t.geometry} had a harness or equipment conflict. Storage ruled out ${t.storage} more, then standing balance ruled out ${t.standing}. These counts cannot predict how many people will fit.</p>
      ${source('nine-trim-stance.md','Design group')} &middot; ${source('nine-holdout-joint.md','Second group')} &middot; ${source('nine-third-group.md','Third group')}
    </details>
  </div>`;
}
function regionSurvey(){
  const d=data.regionFit;
  const stages=[['Harness and equipment',d.geometry60],['Also clear of storage',d.matched60],['Also balanced at every weight',d.joint60]];
  return `<details class="source-list" id="region-fit">
    <summary>Earlier shape &middot; where did ${d.drawings-d.joint60} drawings fail?</summary>
    <p>We checked the same ${d.drawings} drawings at each step. Each bar counts the drawings still in the running.</p>
    ${stages.map(([label,count])=>`<div class="fit-progress"><span>${label}</span>
      <progress aria-label="${label}" max="${d.drawings}" value="${count}"></progress><b>${count} / ${d.drawings}</b></div>`).join('')}
    <p>The first ${d.missGeometry} had a harness or equipment conflict. Storage ruled out another ${d.missStorage}. Standing balance ruled out the final ${d.missStanding} at the light end of the range.</p>
    <p>The survey covers 60 poses. Only three separate reference bodies had storage checked over 7,910 frames from one performer. The moving return used two of those bodies.</p>
    ${source('nine-region-joint.md','Matched drawings')} &middot; ${source('nine-region-stance.md','Balance by weight')}
  </details>`;
}
function regionReturns(){
  const rows=data.regionReturns;
  const reading=(x,k=2)=>x==null?'Unknown':x.toFixed(k);
  const cases=rows.map(r=>`<tr>
    <th scope="row">${esc(r.shape)} &middot; ${r.kg} kg<br>${reading(r.stepMs)} ms step</th>
    <td>${r.stop?'Stopped':r.endS===24?'Finished':'Incomplete'}<br>${reading(r.endS,1)} s</td>
    <td>${reading(r.beforeN)}<br>${reading(r.wallMinN)} N</td>
    <td>${r.gaps==null?'Unknown':r.gaps+' gaps'}<br>${reading(r.freeMs)} ms</td></tr>`).join('');
  return `<details class="source-list" id="region-returns">
    <summary>What changed with storage weight included?</summary>
    <p>The virtual trip covers half a metre with 10 m of line. It uses the earlier, larger shape. The earlier model counted the line. The new one moves the stored share behind the hips and adds 0.93 kg for two empty containers.</p>
    <table><thead><tr><th>Drawing</th><th>Return</th><th>Wall min.<br>Old / new</th><th>Time off<br>floor</th></tr></thead><tbody>${cases}</tbody></table>
    <p>Wall force is the lowest reading during the transfer to the floor. The last column totals interruptions after touchdown in the new run. A finished run can still lose contact.</p>
    <p>The model fixes the stored mass at one instant and assumes equal pulls. It leaves side-to-side movement and actual packing unresolved.</p>
    ${source('nine-region-motion.md','Compare returns')} &middot; ${source('nine-region-scope.md','Changing load')} &middot; ${source('nine-lateral-split.md','Side balance')}
  </details>`;
}
function reachTransfer(){
  const d=data.handTransfer,v=data.freeVolume;
  const bar=(label,value)=>`<div class="transfer-label"><span>${label}</span><b>${value} of ${d.drawings} clear</b></div>
    <svg width="100%" height="14" aria-hidden="true">
      <rect width="100%" height="14" rx="4" fill="#e1e7ed"/>
      <rect width="${100*value/d.drawings}%" height="14" rx="4" fill="#137669"/>
    </svg>`;
  return `<details class="source-list" id="hand-transfer">
    <summary>Earlier blue boxes &middot; what changed on one reach?</summary>
    <p>We took the ${d.drawings} drawings that had passed the earlier fit and balance checks. The blue storage boxes cleared all of them in 58 poses. Then we added the <a class="link" href="#turn-view">reach in frame 3817</a>.</p>
    ${bar('Before the reach',d.drawings)}
    ${bar('Choose by stature',d.nearest)}
    ${bar('Use the lowest setting',d.tall)}
    <p>The left hand crossed every setting on ${d.drawings-d.oracle} drawings. These counts measure interference in a model. They cannot tell someone how to adjust the rig.</p>
    <p>The earlier estimates varied from ${v.guarded.toFixed(2)} to ${v.surface.toFixed(2)} L per side depending on how we counted uncertain space. ${source('nine-direct-field.md','Testing those cells')} narrows the estimate. Actual packing remains unknown.</p>
    ${source('nine-band-transfer.md','Compare heights')} &middot; ${source('nine-free-frames.md','Check all available frames')}
  </details>`;
}
function transferView(){
  const row=r=>{
    const pos=t=>100*(t-650)/300;
    const id='zero-stripes-'+Math.round(r.stepMs*1000);
    const bars=r.gapsMs.map(([a,b])=>`<rect x="${pos(a)}%" width="${pos(b)-pos(a)}%" height="22" fill="url(#${id})"/>`).join('');
    const dots=[700,800,900].map(t=>`<circle cx="${pos(t)}%" cy="11" r="5" stroke="white" stroke-width="2" fill="#112b42"/>`).join('');
    return `<div class="transfer-label"><span>Step ${r.stepMs.toFixed(2)} ms</span><b>${r.zeroMs} ms at zero</b></div>
            <svg class="transfer-strip" width="100%" height="22" aria-hidden="true">
              <defs><pattern id="${id}" patternUnits="userSpaceOnUse" width="7" height="7" patternTransform="rotate(30)">
                <path fill="#a33536" d="M0 0h7v7H0z"/><path fill="#cf5752" d="M0 0h3v7H0z"/>
              </pattern></defs>${bars}${dots}</svg>`;
  };
  return `<details class="source-list" id="wall-transfer">
    <summary>How did the log miss a break in wall pressure?</summary>
    <p>In both 32 m runs, wall pressure fell to zero three times as the feet took the weight. The floor stayed loaded. Pressure returned before the final hold.</p>
    <div class="transfer-key"><span>Positive force</span><span>Zero force</span><span>Log sample</span></div>
    ${data.wallTransfer.map(row).join('')}
    <div class="transfer-axis"><span>22.7 s</span><span>22.8 s</span><span>22.9 s</span></div>
    <p>The log saved one reading every 100 ms. It caught the middle break in the first run at 22.8 s and missed all three in the second. Zero force alone does not tell us if a gap opened. In the ${source('nine-light-landing.md','10 m comparison')}, wall force stayed positive after landing.</p>
    ${source('nine-range-landing.md','Full replay')} · ${source('nine-wall-hold.md','Check the log')}
  </details>`;
}
function stockMotion(){
  const rows=data.stockMotion;
  const compact=run=>run.stop?'Stopped at '+run.endS+' s':'Finished at '+run.endS+' s';
  const pair=list=>list.every(r=>compact(r)===compact(list[0]))?compact(list[0]):'Steps disagree';
  const groups=[50,32,10].map(length=>rows.filter(r=>r.carriedM===length));
  const metric=list=>{
    const forces=list.map(r=>r.minWallN);
    const wall=forces.every(n=>n!==null)?' · '+Math.min(...forces).toFixed(2)+' N':'';
    return `<li><b>${list[0].carriedM} m · ${list[0].gearKg.toFixed(2)} kg of gear</b><span>${pair(list)}${wall}</span></li>`;
  };
  return `<details class="source-list" id="lighter-trip">
    <summary>What changed for the tall 120 kg model?</summary>
    <p>We ran the same half-metre climb twice at each equipment weight. For completed returns, the last number shows the lowest wall force in the final second.</p>
    <ul class="return-results">${groups.map(metric).join('')}</ul>
    <p>Finishing still included two brief losses of floor contact. These original runs keep the line weight in one place. ${source('nine-offset-motion.md','Compare the shifted weight')} for the boxes behind the hips.</p>
    ${source('nine-range-motion.md','32 m comparison')} · ${source('nine-stock-motion.md','10 m comparison')} · ${source('nine-stock-return.md','Landing check')}
  </details>`;
}
function returnMatrix(){
  const runs=[...data['nine-return-matrix'].rows,...data['nine-mid']];
  const line=(shape,kg,diagnostic=false)=>{
    const pair=runs.filter(r=>r.shape===shape&&r.kg===kg&&r.diagnostic===diagnostic);
    const label=shape==='short'?'Short':'Tall';
    const wall=pair.map(r=>r.minWallN);
    const result=pair.length!==2?'Incomplete pair':
      wall.every(n=>n===null)&&pair.every(r=>r.endS===22)?'Stopped at 22 s':
      wall.every(n=>n>0)?'Wall and floor':
      diagnostic&&wall.every(n=>n===0)?'Floor only':'Review runs';
    return `<li><b>${label} · ${kg} kg${diagnostic?' · Separate test':''}</b><span>${result}</span></li>`;
  };
  return `<details id="return-matrix" class="source-list">
    <summary>Which models finished with 30.51 kg of gear?</summary>
    <p>Each model carried 30.51 kg of equipment. We ran each case twice with different time steps. Both runs agreed on the final second.</p>
    <ul class="return-results">${line('short',60)}${line('short',120)}${line('tall',60)}${line('tall',90)}${line('tall',120)}${line('tall',120,true)}</ul>
    <p>The original check required the wall to keep supporting the model. We let the tall 120 kg model continue separately with its feet flat. It lost wall pressure while both edges of its feet stayed loaded in the final second. The earlier landing interruptions remain.</p>
    <div class="motion-links">${source('nine-return-matrix.md','Endpoint runs')}${source('nine-mid.md','90 kg check')}${source('nine-tall-flat.md','Last two seconds')}</div>
  </details>`;
}
function landingStudy(){
  const samples=data['nine-contact'];
  if(!samples)return '';
  const line=(kg,policy)=>{
    const group=samples.filter(r=>r.kg===kg&&r.policy===policy);
    const values=group.map(r=>r.free);
    const valid=values.length===2&&group.every(r=>!r.stop&&Number.isFinite(r.free));
    const label={matched:'Missed',slower:'Instant',sampled:'5 ms poll',delayed:'20 ms late'}[policy];
    if(!valid)return `<p>${label} · Incomplete</p>`;
    const low=Math.min(...values),high=Math.max(...values);
    return `<div class="landing-time"><span>${label}</span>
      <progress max="60" value="${high}" aria-label="${kg} kg, ${label}, longest time off floor in milliseconds"></progress>
      <b>${low}&ndash;${high} ms</b></div>`;
  };
  return `<details id="nine-contact" class="source-list">
    <summary>How long did the feet lose contact after landing?</summary>
    <p>The short model slowed after sensing contact. We compared a missed signal, immediate detection, checking every 5 ms and delivering the signal 20 ms late. Each bar shows the longer total from two time steps. Shorter is better.</p>
    ${[60,120].map(kg=>`<h3>${kg} kg wearer</h3>${line(kg,'matched')}${line(kg,'delayed')}${line(kg,'sampled')}${line(kg,'slower')}`).join('')}
    <p>Checking every 5 ms missed the first brief contact in all four simulations. The model reacted when the feet touched again. Real detection and landing forces remain unresolved.</p>
    ${source('nine-sample.md','Checking every 5 ms')} &middot; ${source('nine-delay.md','Delayed or missed signals')} &middot; ${source('nine-contact.md','Original comparison')}
  </details>`;
}
function rowMotion(){
  const d=data['nine-row-motion'];
  if(!d)return '';
  return `<details id="nine-row-motion" class="source-list">
    <summary>Does the frame hit the pack during the climb?</summary>
    <p>Both layouts stayed clear on the short model at both weights. Gear adds 30.51 kg. The gap allows for the ${d.radius} mm frame radius. Padding and flex remain unknown.</p>
    <div class="heel-select"><label>Wearer weight<select id="motion-weight"><option value="60">60 kg</option><option value="120">120 kg</option></select></label></div>
    <div class="comparison-card"><table>
      <thead><tr><th>Layout</th><th>Gap left</th><th>Off floor</th><th>Lowest support</th></tr></thead>
      <tbody id="motion-comparison" aria-live="polite">${motionRows(60)}</tbody></table></div>
    <p>We ran each layout twice at different time steps. Off floor counts the time the feet lost contact after landing. Support compares the last second with the starting foot load. Both layouts use the earlier simulated drive.</p>
    ${source('nine-row-motion.md','See the return and its limits')} &middot; ${source('nine-duty.md','Load at low speed')}
  </details>`;
}
function motionRows(kg){
  const d=data['nine-row-motion'];
  return d.rows.filter(r=>r.kg===kg).map(r=>`<tr><th scope="row">${r.case==='control'?'Old':'New'}<br>${(r.dt*1000).toFixed(2)} ms</th>
        <td>${(Math.floor((r.gap-d.radius)*10)/10).toFixed(1)} mm</td>
        <td>${r.free==null?'Unknown':r.free+' ms'}</td>
        <td>${r.stop?'Stopped':r.low.toFixed(1)+'%'}</td></tr>`).join('');
}
function combinedFit(){
  const d=data['nine-bands-together'];
  if(!d)return '';
  const labels=['Chest change alone','Also reshape waist','Also reshape thighs','All three changes'];
  return `<details id="nine-bands-together" class="source-list">
    <summary>Which harness changes helped?</summary>
    <p>We checked the same ${d.drawings} virtual bodies in 27 poses each. A body counts once if every pose clears the harness and gear on both meshes.</p>
    ${labels.map((name,i)=>`<div class="fit-progress"><span>${name}</span><progress aria-label="${name}" value="${d.drawings-d.misses[i]}" max="${d.drawings}"></progress><b>${d.drawings-d.misses[i]} / ${d.drawings}</b></div>`).join('')}
    <p>The new waist and thigh contours keep the panel joins in place. The thigh band loses about 7% of its drawn area. With arms five degrees closer, ${d.closer} bodies still have conflicts while standing.</p>
    ${source('nine-bands-together.md','Compare both changes')} · ${source('nine-remaining.md','Where the conflicts started')}
  </details>
  <details id="nine-row-choice" class="source-list">
    <summary>Does one adjustment work on different bodies?</summary>
    <p>We swapped the upper two rows of equipment and checked two positions while standing. When the closer position cleared the body and harness, it stayed there for the whole movement.</p>
    <div class="heel-select"><label>Wearer weight<select id="row-mass">
      <option value="paired">Survey weights</option><option value="60">All at 60 kg</option><option value="120">All at 120 kg</option>
    </select></label><label>Equipment estimate<select id="row-pack">
      <option value="nominal">30.51 kg</option><option value="allowance">31.56 kg</option>
    </select></label></div>
    <div id="row-result" aria-live="polite">${rowResult('nominal','paired')}</div>
    <p>Each group has 64 different virtual bodies. Balance uses a drawn foot at the start. These counts do not test powered motion or physical fit.</p>
    <p>With fixed equipment placement and finer checks at the thigh, curving the right hip panel raised the combined count from ${data['nine-hip-joint'].refined} to ${data['nine-hip-joint'].bow} of 128. ${source('nine-hip-joint.md','Compare both panels')}</p>
    <p>With the earlier panel and a choice of setting per drawing, ${data['nine-donning'].both} of ${data['nine-donning'].total} passed the static checks across 60&ndash;120 kg at both equipment estimates. ${data['nine-donning'].clear} cleared the sampled poses before the standing test.</p>
    ${source('nine-fit-misses.md','Where the harness crossed the body')} &middot; ${source('nine-donning.md','One setting across weights')} &middot; ${source('nine-row-choice.md','See the model and results')} · ${source('nine-system-gaps.md','Weight and cost limits')}
  </details>`;
}
function rowResult(pack,mass){
  const d=data['nine-row-choice'];
  const groups=[['First group',d.original.standing],['New group',d.next.standing]];
  return `<div class="comparison-card"><table>
    <thead><tr><th>Sample</th><th>Gear hits</th><th>Failed starts</th><th>Passed all three</th></tr></thead>
    <tbody>${groups.map(([name,g])=>`<tr><th scope="row">${name}</th><td>${g.gear}</td><td>${g.counts[pack][mass][0]}</td><td>${g.counts[pack][mass][1]}</td></tr>`).join('')}</tbody>
    </table></div>
    <p>Passing requires clear gear, a clear harness and standing balance together. Harness crossings affected ${groups[0][1].harness} bodies in the first group and ${groups[1][1].harness} in the new one.</p>`;
}
function armAngles(){
  const d=data['nine-remaining'];
  if(!d)return '';
  const angles=['5° closer','Original','5° wider'];
  return `<h3>What if the arms hang closer to the body?</h3>
    <p>We changed only the standing arm angle. Each column counts drawings where the chest band crossed the arms, out of 64.</p>
    <div class="comparison-card"><table>
      <thead><tr><th>Arms</th><th>Earlier</th><th>Lower sides</th></tr></thead>
      <tbody>${d.angles.map((r,i)=>`<tr><th scope="row">${angles[i]}</th><td>${r.chest[0]}</td><td>${r.chest[1]}</td></tr>`).join('')}</tbody>
    </table></div>
    <p>In the original movement sequence the arms crossed the waist on ${d.waist.total} drawings. That was the only issue on ${d.waist.alone}. Another ${d.overlap} drawings had conflicts only when the mannequin’s own thighs overlapped.</p>
    ${source('nine-remaining.md','Where the conflicts remained')}`;
}
function sideDip(){
  const d=data['nine-chest-dip'];
  if(!d)return '';
  // Unroll the right half of the chest band by angle. Vertical coordinates
  // follow the same smooth transition as the virtual chest comparison.
  const edge=(dip,base)=>Array.from({length:101},(_,i)=>{
    const t=Math.max(0,Math.min(1,(Math.sin(Math.PI*i/100)-.8)/.2));
    return (12+i*3)+','+(base+2*dip*t*t*(3-2*t)).toFixed(2);
  });
  const rows=[['Chest and arm',d.arm],['Gear crossings',d.gear],['Any issue',d.issues],['Bodies affected',d.affected]];
  return `<details id="nine-chest-dip" class="source-list">
    <summary>What changed under the arms?</summary>
    <p>We lowered both edges at the sides of the chest band. The joins at the front and back stayed put.</p>
    <svg role="img" aria-label="One side of the chest band laid flat. The dotted orange lines show the earlier shape above the new teal edges under the arm." viewBox="0 0 324 102" class="chest-curve">
      <g fill="#38556b" font-size="11"><text x="12" y="18">Front</text><text text-anchor="middle" x="162" y="18">Under the arm</text><text text-anchor="end" x="312" y="18">Back</text></g>
      <polygon fill="#bde2df" stroke="#117671" stroke-width="1.8" points="${edge(d.dips[1],28).concat(edge(d.dips[1],70).reverse()).join(' ')}"/>
      ${[28,70].map(y=>`<polyline fill="none" stroke="#a9471e" stroke-width="2" stroke-dasharray="4 3" points="${edge(d.dips[0],y).slice(29,72).join(' ')}"/>`).join('')}
    </svg>
    <p>The dotted line shows the earlier shape. The first three rows count poses out of ${d.samples.toLocaleString('en-US')}. The last counts bodies out of ${d.drawings}.</p>
    <div class="comparison-card"><table>
      <thead><tr><th>Check</th><th>Earlier</th><th>Lower sides</th></tr></thead>
      <tbody>${rows.map(([name,pair])=>`<tr><th scope="row">${name}</th><td>${pair[0]}</td><td>${pair[1]}</td></tr>`).join('')}</tbody>
    </table></div>
    <p>In ${d.overlap} of the ${d.arm[0]} original arm conflicts, the mannequin’s arm also crossed its torso at the height of the band. Those poses need a separate check.</p>
    ${source('nine-chest-dip.md','How we checked the band')}
    ${armAngles()}
  </details>`;
}
function stanceResult(pack,mass){
  const d=data['nine-depth-stance'],c=d.cases[pack][mass],last=c.rows.at(-1);
  return `<p>With the pack 10 mm farther back, <strong>${last.clear} of ${d.drawings} drawings</strong> cleared the equipment, harness and standing checks together. ${mass==='paired'?'Each drawing keeps its survey weight.':'We gave every drawing the same weight to test the end of the range.'}</p>
    <div class="comparison-card"><table>
      <thead><tr><th>Extra space</th><th>Gear hits</th><th>Failed starts</th><th>Passed all three</th></tr></thead>
      <tbody>${c.rows.map(r=>`<tr><th scope="row">${r.mm} mm</th><td>${r.gear}</td><td>${r.failed}</td><td>${r.clear}</td></tr>`).join('')}</tbody>
    </table></div>
    <p>Counts are out of ${d.drawings} drawings. Harness crossings can still rule out a drawing when the gear clears and the feet stay flat.</p>
    <p>At 10 mm, the smallest balance margin was ${last.heel.toFixed(2)} mm.${last.heel<0?' The required support point fell behind the heel.':''} Moving the drawn heel forward ${d.shift.toFixed(2)} mm changes the number of failed starts from ${last.failed} to ${c.forward}. Actual heel contact is unknown.</p>`;
}
function depthStance(){
  const d=data['nine-depth-stance'];
  if(!d)return '';
  return `<details id="nine-depth-stance" class="source-list">
    <summary>Can the pack clear the body and still balance? · Earlier band</summary>
    <p>This comparison uses the earlier chest band. Each virtual body got its own pack position while standing. We tried three amounts of extra space behind it. We checked for crossings during movement and balance only while standing with no line pull.</p>
    <div class="heel-select"><label>Wearer weight<select id="stance-mass">
      <option value="paired">Survey weights</option><option value="60">All at 60 kg</option><option value="120">All at 120 kg</option>
    </select></label><label>Carried equipment<select id="stance-pack">
      <option value="nominal">${d.gear.nominal.toFixed(2)} kg</option><option value="allowance">${d.gear.allowance.toFixed(2)} kg</option>
    </select></label></div>
    <div id="stance-result" aria-live="polite">${stanceResult('nominal','paired')}</div>
    ${source('nine-depth-stance.md','See the comparison')} · ${source('nine-heel-evidence.md','What the survey tells us')}
  </details>`;
}
function depthFit(){
  const d=data['nine-depth-fit'];
  if(!d)return '';
  const names=['Fixed gear','Adjusted gear','Adjusted gear and lower thigh bands'];
  return `<details id="nine-depth-fit" class="source-list">
    <summary>Can one adjustment keep the gear clear?</summary>
    <p>Yes, on these ${d.drawings} virtual bodies. We set the pack once while standing and left it there through a step and a turn. The harness still crossed the body or itself.</p>
    <div class="comparison-card"><table>
      <thead><tr><th>Setup</th><th>Gear issues</th><th>Any issue</th><th>Bodies affected</th></tr></thead>
      <tbody>${d.options.map((r,i)=>`<tr><th scope="row">${names[i]}</th><td>${r.gear}</td><td>${r.scenes}</td><td>${r.builds}</td></tr>`).join('')}</tbody>
    </table></div>
    <p>Each issue column counts poses out of ${d.samples.toLocaleString('en-US')}. Lowering the bands helped overall but added a hip crossing in ${d.newPairs} turns that already had problems. Balance on these bodies remains untested.</p>
    ${source('nine-depth-fit.md','Pack adjustment')} · ${source('nine-depth-lower.md','Thigh band comparison')}
  </details>`;
}
function depthBalance(){
  const rows=data['nine-depth'];
  if(!rows?.length)return '';
  const signed=x=>(x<0?'−':'+')+Math.abs(x).toFixed(2)+' mm';
  return `<details id="nine-depth" class="source-list">
    <summary>How does moving the pack affect standing balance?</summary>
    <p>We kept the short 60 kg model and its 30.51 kg of equipment the same. Only the position of the nine boxes changed. Each setting comes from an earlier body drawing.</p>
    <div class="comparison-card"><table>
      <thead><tr><th>Position</th><th>No pull</th><th>With tension</th></tr></thead>
      <tbody>${rows.map(r=>`<tr><th scope="row">${r.back} mm${r.back===155?' · Original':''}</th>
        <td class="${r.heel<0?'tilted':''}">${signed(r.heel)}</td><td>${signed(r.loaded)}</td></tr>`).join('')}</tbody>
    </table></div>
    <p>A larger position moves the boxes farther back. Negative numbers mean the floor would need to push behind the heel. The model cannot stand flat in those cases without help. The tensioned poses were checked separately.</p>
    ${source('nine-depth.md','Compare the seven drawings')}
  </details>`;
}
function nearReturn(){
  const rows=data['nine-near'];
  if(!Array.isArray(rows)||rows.length!==16)return '';
  const groups=[1,2,3,4].map(k=>rows.filter(r=>r.k===k));
  if(groups.some(g=>g.length!==4||g.some(r=>!Number.isFinite(r.deltaMm))))return '';
  const finished=r=>r.stop==null&&Number.isFinite(r.finalPercent);
  const count=rows.filter(finished).length;
  const reasons=r=>r.stop==='No stationary contact'&&r.mode==='slide'?'Feet still sliding':
    r.stop==='No stationary contact'?'No steady foot contact':r.stop||'Missing final reading';
  const row=(g,i)=>{
    const done=g.filter(finished);
    const stops=g.filter(r=>!finished(r)).map(reasons);
    const note=[...new Set(stops)].map(s=>esc(s)+' ('+stops.filter(x=>x===s).length+')').join(' · ');
    const change=g.reduce((sum,r)=>sum+r.deltaMm,0)/g.length;
    const low=done.length&&done.every(r=>Number.isFinite(r.lowPercent))?
      Math.min(...done.map(r=>r.lowPercent)).toFixed(2)+'%':'—';
    const off=done.length&&done.every(r=>Number.isFinite(r.freeMs))?
      Math.max(...done.map(r=>r.freeMs)).toFixed(2)+' ms':'—';
    return `<tr><th scope="row">${['Half','Original','1.5×','Double'][i]}<br>+${change.toFixed(3)} mm</th>
      <td><strong>${done.length} of 4</strong></td><td>${low}</td><td>${off}</td></tr>
      ${note?`<tr><td colspan="4"><b>Stopped</b> · ${note}</td></tr>`:''}`;
  };
  return `<details id="nine-near" class="source-list">
    <summary>How much does the return depend on the requested line length?</summary>
    <p><strong>${count} of 16 simulations finished.</strong> For the short 60 kg model, we varied the extra line length requested during descent. Each change covers two gear weights and two time steps.</p>
    <div class="comparison-card"><table>
      <thead><tr><th>Added length</th><th>Finished</th><th>Lowest foot load</th><th>Most time off floor</th></tr></thead>
      <tbody>${groups.map(row).join('')}</tbody>
    </table></div>
    <p>Added lengths are averages. For completed runs, we show the lowest foot load in the last second as a percentage of starting load, and the longest total time without contact after touchdown.</p>
    ${source('nine-near.md','Compare the returns')} · ${source('nine-return-review.md','What else changed the result?')}
  </details>`;
}
function reverseReturn(){
  const rows=data['nine-reverse'];
  if(!Array.isArray(rows)||rows.length!==4)return '';
  const finished=rows.filter(r=>Number.isFinite(r.finalPercent)).length;
  const row=r=>`<tr><th scope="row">${r.gearKg.toFixed(2)} kg</th><td>${(1000*r.dt).toFixed(2)} ms</td>
    <td>${Number.isFinite(r.footN)?r.footN.toFixed(2)+' N':'—'}</td>
    <td>${Number.isFinite(r.finalPercent)?r.finalPercent.toFixed(2)+'%':'Stopped'}</td></tr>`;
  return `<details id="nine-reverse" class="source-list">
    <summary>Can the short 60 kg model take its weight back?</summary>
    <p>Moving the heel in the drawing left the same three interruptions after landing. Waiting for the feet to settle left almost no weight on them.</p>
    <p>We changed the last part of the simulated return to aim for a little weight on the feet before estimating position. <strong>${finished} of 4 runs finished.</strong></p>
    <div class="comparison-card"><table>
      <thead><tr><th>Gear</th><th>Time step</th><th>Foot load at 22 s</th><th>At end</th></tr></thead>
      <tbody>${rows.map(row).join('')}</tbody>
    </table></div>
    <p>The last column compares the final load on the feet with the starting load. All four runs still lost contact twice after landing. The simulated request changed by only 0.028 mm. The priced drive remains untested.</p>
    ${source('nine-reverse.md','Return comparison')} · ${source('nine-dwell.md','Waiting longer')} · ${source('nine-heel.md','Heel position')}
  </details>`;
}
function weightedReturn(){
  const rows=data['nine-weighted'];
  if(!Array.isArray(rows)||rows.length!==4)return '';
  const groups=['control','revised'].map(key=>rows.filter(r=>r.case===key).sort((a,b)=>a.dt-b.dt));
  if(!groups.every(g=>g.length===2&&g[0].dt===.00025&&g[1].dt===.0005&&
    Number.isFinite(g[0].gearKg)&&g[0].gearKg===g[1].gearKg))return '';
  const value=(x,n,suffix)=>Number.isFinite(x)?x.toFixed(n)+suffix:'—';
  const count=rows.filter(r=>r.stop===null&&Number.isFinite(r.finalPercent)).length;
  const sliding=rows.every(r=>r.stage==='reading'&&r.mode==='slide'&&r.stop==='No stationary contact');
  const run=r=>`<tr><th scope="row">${(r.dt*1000).toFixed(2)} ms</th><td>${value(r.riseMm,1,' mm')}</td>
    <td>${value(r.footN,3,' N')}</td>${sliding?'':`<td>${value(r.finalPercent,2,'%')}</td>`}</tr>
    ${r.stop&&!sliding?`<tr><td colspan="4"><strong>Stopped during ${esc(r.stage)}</strong> · ${esc(r.stop)}</td></tr>`:''}`;
  return `<details id="nine-weighted" class="source-list">
    <summary>How did the short 60 kg model climb and return with the original approach?</summary>
    <p><strong>${count} of 4 simulations finished.</strong> We compared heavier brakes and a lighter battery against the original estimates, using the same virtual drive and two time steps.</p>
    <div class="comparison-card"><table>
      <thead><tr><th>Time step</th><th>Rise</th><th>Foot load at 22 s</th>${sliding?'':'<th>Final load</th>'}</tr></thead>
      ${groups.map((group,i)=>`<tbody><tr><th colspan="${sliding?3:4}" scope="rowgroup">${i?'Revised':'Original'} gear · ${group[0].gearKg.toFixed(2)} kg</th></tr>
        ${group.map(run).join('')}</tbody>`).join('')}
    </table></div>
    <p>${sliding?'The feet were still sliding when the model needed a steady reading. The return stopped before the feet took the weight back. The same check stopped the run with the exact foot position.':'Final load compares the force on the feet at the end with the starting force. A dash means the run stopped before that measurement.'}</p>
    ${source('nine-weighted.md','Motion results')} · ${source('nine-foot.md','How the heel is drawn')}
  </details>`;
}
function brakeBalance(){
  if(!heelCases('nine-load').length)return '';
  const compare=heelCases('nine-pack').length>0;
  return `<details id="nine-load" class="source-list">
    <summary>How do ${compare?'brake and battery weights':'heavier brakes'} affect standing balance?</summary>
    <p>All gear includes both brakes and the battery. The wearer’s weight is separate.</p>
    ${compare?`<div class="heel-select"><label>Battery pack estimate<select id="heel-pack">
      <option value="nine-load">2.50 kg · Original model</option>
      <option value="nine-pack">1.45 kg · Nominal pack</option>
    </select></label></div>`:''}
    <div class="heel-select">
      <label>Wearer<select id="heel-kg"><option value="60">60 kg</option><option value="90">90 kg</option><option value="120">120 kg</option></select></label>
      <label>Body shape<select id="heel-shape"><option value="short">Short</option><option value="middle">Middle</option><option value="tall">Tall</option></select></label>
    </div>
    <p>With no line tension, a positive margin puts the required floor support ahead of the heel. A negative margin puts it behind the heel, so the model cannot stand flat in that pose.</p>
    <div id="heel-result" aria-live="polite">${heelComparison(60,'short')}</div>
    ${source('nine-load.md','Brake comparison')}${compare?' · '+source('nine-pack.md','Battery comparison'):''}
  </details>`;
}
function returnPower(){
  const d=data['nine-power'];
  if(!d)return '';
  const desc=r=>r.kg+' kg, '+r.seconds.toFixed(2)+' seconds, peak '+r.peakW.toFixed(1)+' watts';
  const rows=d.rows.map((r,i)=>{
    const y=43+31*i;
    return `<text x="3" y="${y}">${r.kg} kg</text>
      <rect x="76" y="${y-11}" width="103" height="12" rx="2" fill="#e6eef5"/>
      <rect x="76" y="${y-11}" width="${103*r.seconds/12}" height="12" rx="2" fill="#147869"/>
      <text x="231" y="${y}" text-anchor="end">${r.seconds.toFixed(2)} s</text>
      <text x="328" y="${y}" text-anchor="end" font-weight="bold">${r.peakW.toFixed(1)} W</text>`;
  }).join('');
  return `<details id="nine-power" class="source-list">
    <summary>Where does the energy go on the way down?</summary>
    <p>In all six simulations, power flowed back toward the battery for part of the descent. The priced battery has no confirmed limit for this in the available records.</p>
    <figure class="twist-chart">
      <figcaption>Time with power flowing back and the highest reverse power</figcaption>
      <svg viewBox="0 0 332 117" role="img" aria-label="${d.rows.map(desc).join('. ')}">
        <g font-weight="bold"><text x="3" y="16">Wearer</text><text x="76" y="16">Time out of 12 s</text>
        <text x="328" y="16" text-anchor="end">Peak</text></g>
        <path d="M2 24H330" stroke="#d9e2ea"/>${rows}
      </svg>
    </figure>
    <p>The model uses a ${d.ratio} to 1 reduction. The priced drive uses ${d.pricedRatio} to 1 and includes its own control electronics. The old ${d.combined} kg allowance also covers cooling, so we kept it in the estimate.</p>
    ${source('nine-power.md','See the six checks and the equipment differences')}
  </details>`;
}
function brakeWeights(){
  const d=data['nine-weights'];
  if(!d)return '';
  const room=x=>Math.abs(x).toFixed(2)+' kg '+(x<0?'over':'left');
  const rows=[d.reference,...d.alternatives];
  return `<details id="nine-weights" class="source-list">
    <summary>What do the brakes weigh without packaging?</summary>
    <p>The seller lists ${d.shipping} kg for shipping two brakes. The weight that travels with the wearer is still unknown.</p>
    <p><strong>Room within 30 kg</strong> with the revised frame, replacement drives and one 1.725 kg reference harness, before other missing items.</p>
    ${rows.map((r,i)=>`<div class="line fine"><span>${i?'Parts':'Catalogue'} · ${r.pairKg} kg</span><b>${room(r.withReferenceLeftKg[0])}</b></div>`).join('')}
    <p>The parts estimates add up the seller’s technical weights for two different hubs. We could not verify what the catalogue weight includes.</p>
    ${source('nine-weights.md','Check the figures and their sources')}
  </details>`;
}
function rigLedger(){
  const d=data['nine-ledger'];
  if(!d)return '';
  const [base,reuse]=d.rows;
  const left=base.beforeHarnessRoomKg[0];
  const share=100*d.allowance/left;
  return `<details id="nine-ledger" class="source-list">
    <summary>What still fits within 30 kg?</summary>
    <p>With the 7 kg catalogue assumption, <strong>${left.toFixed(2)} kg</strong> is available for the harness and everything missing. Adding up the listed parts leaves less than 0.86 kg.</p>
    <figure class="twist-chart">
      <figcaption>Where the ${left.toFixed(2)} kg comes from</figcaption>
      <svg viewBox="0 0 330 27" role="img" aria-label="${d.allowance} kg reserved for harness plus ${d.unassigned.toFixed(2)} kg unassigned">
        <rect x="0" y="4" width="330" height="18" fill="#dc8235"/>
        <rect x="0" y="4" width="${3.3*share}" height="18" fill="#147869"/>
      </svg>
      <div class="line fine"><span>Harness already reserved</span><b>${d.allowance.toFixed(2)} kg</b></div>
      <div class="line fine"><span>Still unassigned</span><b>${d.unassigned.toFixed(2)} kg</b></div>
    </figure>
    <p>The motion uses a Flipsky motor model and ${d.motionAh} Ah battery. The price comparison uses RobStride drives and a ${d.pricedAh} Ah battery. Neither combination has been verified.</p>
    <div class="line fine"><span>Replacement drives</span><b>${money(base.withPaidUsd)}</b></div>
    <div class="line fine"><span>Reuse with separate gears</span><b>${money(reuse.withPaidUsd)}</b></div>
    <p>Both subtotals include previous spending and regular line pricing. The harness, frame and other costs are missing. The replacement comparison leaves ${money(base.stretchLeftUsd)} to the stretch figure.</p>
    ${source('nine-ledger.md','See the cost and weight breakdown')}
  </details>`;
}
function expandedReturn(){
  const d=data['nine-expand'];
  if(!d)return '';
  const pct=x=>x==null?'Stopped':(100*x).toFixed(2)+'%';
  const name=v=>v.shape[0].toUpperCase()+v.shape.slice(1)+' '+v.kg+' kg';
  const gap=v=>v.lateMs==null?'Unknown':Number(v.lateMs.toFixed(2))+' ms';
  const rows=d.map((v,i)=>{
    const y=44+i*28;
    return `<text x="3" y="${y}">${name(v)}</text>
      <text x="212" y="${y}" text-anchor="end">${gap(v)}</text>
      <text x="325" y="${y}" text-anchor="end" font-weight="bold">${pct(v.final)}</text>`;
  }).join('');
  return `<details id="nine-expand" class="source-list">
    <summary>Do the feet take the weight back?</summary>
    <p>In three simulations the feet briefly lost contact after landing. By the end they carried nearly the same load as at the start.</p>
    <figure class="twist-chart">
      <figcaption>Time off the floor after the first 50 ms of landing and final foot support</figcaption>
      <svg viewBox="0 0 332 115" role="img" aria-label="${d.map(v=>name(v)+', off floor '+gap(v)+', final support '+pct(v.final)).join('. ')}">
        <g font-weight="bold"><text x="3" y="16">Model</text><text x="212" y="16" text-anchor="end">Off floor</text><text x="325" y="16" text-anchor="end">Support</text></g>
        <path d="M2 25H330M2 53H330M2 81H330" stroke="#d9e2ea"/>${rows}
      </svg>
    </figure>
    <p>All three assumed 30 kg of gear and ideal line readings. The force at touchdown changed with the simulation time step. Fit and landing forces remain unverified.</p>
    ${source('nine-expand.md','See both time steps and the limits of the test')}
  </details>`;
}

function pullWarning(){
  const d=data['nine-warning'];
  if(!d)return '';
  const labels=['Original','Earlier','Revised','Tall model'];
  const pct=x=>(100*x).toFixed(1)+'%';
  const rows=d.map(({drops,final,stop},i)=>{
    const y=43+i*29;
    return `<text x="3" y="${y}">${labels[i]}</text>
      <text x="156" y="${y}" text-anchor="end">${pct(drops[0])}</text>
      <text x="232" y="${y}" text-anchor="end">${pct(drops[1])}</text>
      <text x="326" y="${y}" text-anchor="end" font-weight="bold">${stop?'Stopped':pct(final)}</text>`;
  }).join('');
  return `<details id="nine-warning" class="source-list">
    <summary>Can line pull warn us before a return stops?</summary>
    <p>The first three simulations asked for the same change in line length on the short 120 kg model. The pull readings looked similar at first, then diverged.</p>
    <figure class="twist-chart">
      <figcaption>Drop in line pull since 22 seconds and final foot support</figcaption>
      <svg viewBox="0 0 332 145" role="img" aria-label="${d.map((v,i)=>labels[i]+' pull dropped '+v.drops.map(pct).join(' then ')+', '+(v.stop?'stopped':pct(v.final)+' foot support')).join('. ')}">
        <g text-anchor="end" font-weight="bold"><text x="156" y="16">22.6 s</text><text x="232" y="16">22.7 s</text><text x="326" y="16">Support</text></g>
        <path d="M2 25H330M2 54H330M2 83H330" stroke="#d9e2ea"/>${rows}
      </svg>
    </figure>
    <p>The tall 60 kg comparison finished with nearly all its starting foot support despite a sharp drop in pull. A single cutoff would misclassify some runs.</p>
    ${source('nine-warning.md','See the timing and counterexamples')}
  </details>`;
}

function estimatedReturn(){
  const d=data['nine-observe'];
  if(!d)return '';
  const e=d.estimates;
  const pct=x=>x==null?'Stopped':(100*x).toFixed(1)+'%';
  const labels=['Body balance','Floor reading'];
  const values=[e.pitch,e.floor];
  const rows=values.map((v,i)=>{
    const y=45+i*33;
    return `<text x="3" y="${y}">${labels[i]}</text>
      <text x="221" y="${y}" text-anchor="end">${v.error.toFixed(3)} mm</text>
      <text x="320" y="${y}" text-anchor="end" font-weight="bold">${pct(v.final)}</text>`;
  }).join('');
  return `<details id="nine-observe" class="source-list">
    <summary>Can the simulation find the feet without measuring them?</summary>
    <p>Force readings alone gave no consistent resting pose at 22 seconds. We added line length and compared two ways of estimating foot position on the short 120 kg model.</p>
    <figure class="twist-chart">
      <figcaption>Position error and final share of starting foot support</figcaption>
      <svg viewBox="0 0 332 92" role="img" aria-label="${values.map((v,i)=>labels[i]+' '+v.error.toFixed(3)+' mm, '+pct(v.final)).join('. ')}">
        <g font-weight="bold"><text x="3" y="16">Estimate</text><text x="221" y="16" text-anchor="end">Error</text><text x="320" y="16" text-anchor="end">Support</text></g>
        <path d="M2 25H330M2 58H330" stroke="#d9e2ea"/>${rows}
      </svg>
    </figure>
    <p>The better result used simulated body balance, line length and tension. Changing the length reading by just 0.3 mm shifted the foot estimate by over 2 mm. Real measurement accuracy is unknown.</p>
    ${source('nine-observe.md','See the comparisons and where they fail')}
  </details>`;
}

function revisedReturn(){
  const d=data['nine-revised'];
  if(!d)return '';
  const label=x=>x.bias===0?'Exact':(x.bias>0?'+':'')+x.bias+' mm';
  const result=x=>x.stop?'Stopped':(100*x.final).toFixed(1)+'%';
  const rows=d.map((x,i)=>{
    const y=44+i*32;
    return `<text x="3" y="${y}">${label(x)}</text>
      <text x="192" y="${y}" text-anchor="end">${x.end.toFixed(2)} s</text>
      <text x="322" y="${y}" text-anchor="end" font-weight="bold">${result(x)}</text>`;
  }).join('');
  return `<details id="nine-revised" class="source-list">
    <summary>Can the revised frame return weight to the feet?</summary>
    <p>We repeated the short 120 kg model's return with 30 kg of simulated gear. At 22 seconds we varied what the model thought the foot position was.</p>
    <figure class="twist-chart">
      <figcaption>Final foot support compared with the starting load</figcaption>
      <svg viewBox="0 0 332 117" role="img" aria-label="${d.map(x=>label(x)+' '+result(x)).join('. ')}">
        <g font-weight="bold"><text x="3" y="16">Reading</text><text x="192" y="16" text-anchor="end">Ended</text><text x="322" y="16" text-anchor="end">Support</text></g>
        <path d="M2 25H330M2 57H330M2 89H330" stroke="#d9e2ea"/>${rows}
      </svg>
    </figure>
    <p>Line tension fell below the model's limit before the final hold. Both simulation time steps gave the same pattern. The actual measurement error is unknown.</p>
    ${source('nine-revised.md','See both time steps and the earlier frame')}
  </details>`;
}

function bothHands(){
  const d=data['nine-both'];
  if(!d)return '';
  const labels=['Original','Turn hand only','Move wrist only','Both changes'];
  const rows=d.map(({blocked,after},i)=>{
    const y=43+i*29;
    return `<text x="3" y="${y}">${labels[i]}</text>
      <text x="220" y="${y}" text-anchor="end">${blocked}</text>
      <text x="318" y="${y}" text-anchor="end" font-weight="bold">${after}</text>`;
  }).join('');
  return `<details id="nine-both" class="source-list">
    <summary>What if both hands stay in place?</summary>
    <p>We held both hands in place for every reach as the simulated torso moved. Previously we only adjusted arms that crossed the wall.</p>
    <figure class="twist-chart">
      <figcaption>Blocked positions out of 46,311 at full support</figcaption>
      <svg viewBox="0 0 332 145" role="img" aria-label="${labels.map((s,i)=>s+' from '+d[i].blocked+' to '+d[i].after).join('. ')}">
        <g text-anchor="end" font-weight="bold"><text x="220" y="16">Selective</text><text x="318" y="16">All reaches</text></g>
        <path d="M2 25H330M2 54H330M2 83H330M2 112H330" stroke="#d9e2ea"/>${rows}
      </svg>
    </figure>
    <p>One new reach failure appeared in the same frame in both wrist variants. The model still has hand conflicts with the frame.</p>
    ${source('nine-both.md','See new failures and cleared positions')}
  </details>`;
}

function stanceLevels(){
  const d=data['nine-levels'];
  if(!d)return '';
  const labels=['Original','Turn hand only','Move wrist only','Both changes'];
  const rows=d.map(({blocked,remaining},i)=>{
    const y=43+i*29;
    return `<text x="3" y="${y}">${labels[i]}</text>
      <text x="224" y="${y}" text-anchor="end">${blocked}</text>
      <text x="318" y="${y}" text-anchor="end" font-weight="bold">${remaining}</text>`;
  }).join('');
  return `<details id="nine-levels" class="source-list">
    <summary>Why did the hands go through the wall?</summary>
    <p>As the torso moved, the drawing carried the hands with it. For arms that newly crossed the wall, we held the hands at their earlier positions and let the elbows move.</p>
    <figure class="twist-chart">
      <figcaption>Blocked positions at full simulated support</figcaption>
      <svg viewBox="0 0 332 145" role="img" aria-label="${labels.map((s,i)=>s+' from '+d[i].blocked+' to '+d[i].remaining).join('. ')}">
        <g text-anchor="end" font-weight="bold"><text x="224" y="16">Before</text><text x="318" y="16">After</text></g>
        <path d="M2 25H330M2 54H330M2 83H330M2 112H330" stroke="#d9e2ea"/>${rows}
      </svg>
    </figure>
    <p>The frame stayed the same. This check only revisited positions lost to the wall. In the last row, 20 right-hand conflicts with a lower support persisted across all five stances.</p>
    ${source('nine-levels.md','See the five stances and remaining conflicts')}
  </details>`;
}

function supportRadii(){
  const d=data['nine-radii'];
  if(!d)return '';
  const rows=d.rows.map(({radius,worst},i)=>{
    const y=17+i*26;
    return `<text x="0" y="${y}">${radius} mm</text>
      <rect x="65" y="${y-11}" width="${200*worst/d.rows.at(-1).worst}" height="12"
        rx="2" fill="${radius>=d.margin?'#a84a24':'#147268'}"/>
      <text x="320" y="${y}" text-anchor="end">${worst}</text>`;
  }).join('');
  return `<details id="nine-radii" class="source-list">
    <summary>What happens when the supports have thickness?</summary>
    <p>We drew a tube around each support and varied its radius. Each row shows the most blocked positions in any of four ways of drawing the hands, out of ${d.positions.toLocaleString('en-US')} positions across two climbs.</p>
    <figure class="twist-chart">
      <figcaption>Simulated radius and blocked positions</figcaption>
      <svg viewBox="0 0 326 156" role="img" aria-label="${d.rows.map(v=>v.radius+' mm, '+v.worst+' blocked').join('. ')}">${rows}</svg>
    </figure>
    <p>At 10 mm, the worst case has 22 right-hand conflicts near the lower wall contact and two wall crossings. The two largest radii also put a bend through the wall. These are virtual comparisons only.</p>
    ${source('nine-radii.md','See the hand positions, wall checks and limits')}
  </details>`;
}

function spansReplay(){
  const d=data['nine-spans'];
  if(!d)return '';
  const [moved,kept]=d.options;
  const labels=['Earlier drawing','Hand turns only','Wrist midpoint only','Both changes'];
  const rows=labels.map((s,i)=>{
    const y=44+i*29;
    return `<text x="3" y="${y}">${s}</text>
      <text x="224" y="${y}" text-anchor="end">${d.before[i]}</text>
      <text x="319" y="${y}" text-anchor="end" font-weight="bold">${kept.totals[i]}</text>`;
  }).join('');
  return `<details id="nine-spans" class="source-list">
    <summary>How many positions are still blocked?</summary>
    <p>We tested ${d.candidates.toLocaleString('en-US')} combinations of upper and lower paths. Changing both helped more than changing either one alone.</p>
    <figure class="twist-chart">
      <figcaption>Blocked positions across two climbs, including wall crossings</figcaption>
      <svg viewBox="0 0 332 145" role="img" aria-label="${labels.map((s,i)=>s+' from '+d.before[i]+' to '+kept.totals[i]).join('. ')}">
        <g text-anchor="end" font-weight="bold"><text x="224" y="16">Before</text><text x="319" y="16">Revised</text></g>
        <path d="M2 25H330M2 54H330M2 83H330M2 112H330" stroke="#d9e2ea"/>${rows}
      </svg>
    </figure>
    <p>We kept the upper connection in place. Moving it gave a lower count but put a bend ${(-moved.margin).toFixed(1)} mm through the virtual wall in one case.</p>
    <p>This earlier comparison treated each support as a line with no thickness.</p>
    ${source('nine-spans.md','See both alternatives and their limits')}
  </details>`;
}

function bendsReplay(){
  const d=data['nine-bends'];
  if(!d)return '';
  const labels=['Earlier path','Shorter path','Longer path'];
  const worst=d.totals.map(x=>Math.max(...x)),peak=Math.max(...worst);
  const rows=worst.map((n,i)=>{
    const y=4+33*i;
    return `<text x="1" y="${y+15}">${labels[i]}</text>
      <rect x="113" y="${y}" width="173" height="19" rx="2" fill="#dce8ed"/>
      <rect x="113" y="${y}" width="${173*n/peak}" height="19" rx="2" fill="${i===2?'#11645a':'#486a83'}"/>
      <text x="330" y="${y+15}" text-anchor="end">${n}</text>`;
  }).join('');
  return `<details id="nine-bends" class="source-list">
    <summary>What changed when the lower supports moved?</summary>
    <p>The hands and arms crossed the spans between the ends. We compared ${d.options} paths, then recalculated balance for two alternatives.</p>
    <figure class="twist-chart">
      <figcaption>Blocked positions across two climbs · worst of four ways to draw the hands</figcaption>
      <svg viewBox="0 0 332 100" role="img" aria-label="${labels.map((s,i)=>s+' '+worst[i]).join('. ')}">${rows}</svg>
    </figure>
    <p>Lower is better. With both wrist markers and the recorded hand direction, the longer path left ${d.both[1][0]} conflicts on the first climb and ${d.both[1][1]} on the second, including one wall crossing.</p>
    <p>The longer option adds about 50 g in the model. Neither option clears both recordings.</p>
    ${source('nine-bends.md','See the comparisons and remaining conflicts')}
  </details>`;
}

function gripReplay(){
  const d=data['nine-grip'];
  if(!d)return '';
  const labels=['Earlier drawing','Hand turns only','Wrist midpoint only','Both changes'];
  const peak=Math.max(...d.lower);
  const rows=d.lower.map((n,i)=>{
    const y=6+31*i;
    return `<text x="2" y="${y+14}">${labels[i]}</text>
      <rect x="154" y="${y}" width="133" height="18" rx="2" fill="#e0e9ee"/>
      <rect x="154" y="${y}" width="${133*n/peak}" height="18" rx="2" fill="#9b4728"/>
      <text x="330" y="${y+14}" text-anchor="end">${n}</text>`;
  }).join('');
  return `<details id="nine-grip" class="source-list">
    <summary>Where does the frame get in the way?</summary>
    <p>We replayed the same ${d.clips[1].shared.toLocaleString('en-US')} positions from the second climb. We changed how the drawing locates the wrist and where it points the hand.</p>
    <figure class="twist-chart">
      <figcaption>Positions hitting the lower support in all nine layouts</figcaption>
      <svg viewBox="0 0 332 126" role="img" aria-label="${labels.map((s,i)=>s+' '+d.lower[i]).join('. ')}">${rows}</svg>
    </figure>
    <p>The earlier elbow result also depended on the wrist estimate. With both changes, ${d.clear} of ${d.old} previously blocked positions had a clear pose. One crossed the wall and one remained unresolved.</p>
    <p>These drawings cannot confirm the actual grip. The lower support comparison follows up on these crossings.</p>
    ${source('nine-grip.md','Compare both climbs and the missing observations')}
  </details>`;
}

function elbowReplay(){
  const d=data['nine-elbow'];
  if(!d)return '';
  const rows=d.layouts.map(({branch,blocked,fixed,turned},i)=>{
    const y=17+i*92;
    return `<text x="2" y="${y}" font-weight="bold">${branch?'Near wall':'Original'} · ${blocked} blocked positions</text>
      ${[['Hand fixed',fixed],['Hand turns',turned]].map(([label,n],j)=>{
        const top=y+12+j*26;
        return `<text x="2" y="${top+13}">${label}</text>
          <rect x="104" y="${top}" width="178" height="16" rx="2" fill="#e0e9ee"/>
          <rect x="104" y="${top}" width="${178*n/blocked}" height="16" rx="2" fill="${j?'#496b86':'#12665b'}"/>
          <text x="328" y="${top+13}" text-anchor="end">${n}</text>`;
      }).join('')}`;
  }).join('');
  return `<details id="nine-elbow" class="source-list">
    <summary>Would moving the elbows help?</summary>
    <p>We kept each shoulder and wrist in place. The first test held the hand still. The second let the hand turn with the arm, which could change the grip.</p>
    <figure class="twist-chart">
      <figcaption>Blocked positions that cleared in each test</figcaption>
      <svg viewBox="0 0 332 172" role="img" aria-label="Moving the elbow with the hand fixed cleared 71 of 261 original positions and none of 209 near the wall. Turning the hand too cleared 231 and 209 respectively.">${rows}</svg>
    </figure>
    <p>In ${d.forced} original configurations across ${d.frames} frames, the support cuts through the virtual forearm at every elbow angle. The two tests check individual poses. Neither establishes a usable climbing motion.</p>
    ${source('nine-elbow.md','See why some positions stay blocked')}
  </details>`;
}

function biasReplay(){
  const cases=data['nine-bias'];
  if(!cases)return '';
  const rows=cases.map(({kg,readings},i)=>{
    const y=39+66*i;
    return `<text x="2" y="${y}" font-weight="bold">${kg===60?'Tall 60 kg · original':'Short 120 kg · near wall, earlier lift'}</text>
      ${readings.map(({stop,support},j)=>{
        const x=9+j*111;
        const label=stop?'Stopped':(100*support).toFixed(1)+'%';
        return `<text x="${x+44}" y="${y+23}" fill="${stop?'#a2381e':'#183853'}" text-anchor="middle">${label}</text>
          ${stop?'':`<rect x="${x}" y="${y+32}" width="88" height="6" fill="#e1eaf0"/>
            <rect x="${x}" y="${y+32}" width="${80*support}" height="6" fill="${j===1?'#11645a':'#496b86'}"/>
            <path d="M${x+80} ${y+29}v12" stroke="#102839" stroke-width="2"/>`}`;
      }).join('')}`;
  }).join('');
  return `<details id="nine-bias" class="source-list">
    <summary>What if the foot reading is off by 2 mm?</summary>
    <p>We changed only the reported position. The model followed the same approach to the floor in each comparison.</p>
    <figure class="twist-chart">
      <figcaption>Final foot support compared with the start</figcaption>
      <svg viewBox="0 0 332 156" role="img" aria-label="The tall model finished all three runs. The short model stopped with a negative error and recovered less support with a positive error.">
        <g text-anchor="middle" font-weight="bold"><text x="53" y="15">−2 mm</text><text x="164" y="15">Exact</text><text x="275" y="15">+2 mm</text></g>
        ${rows}
      </svg>
    </figure>
    <p>Each tick marks 100%. The stopped run lost too much line tension in the simulation. These two examples use different layouts and timing.</p>
    ${source('nine-bias.md','See the comparison and its limits')}
  </details>`;
}

function recoveryReplay(){
  const d=data['nine-recovery'];
  if(!d)return '';
  const points=curve=>curve.map(([ms,n])=>((ms-22000)*.128+60).toFixed(2)+','+(156-118*n/d.initial).toFixed(2)).join(' ');
  return `<details id="nine-recovery" class="source-list">
    <summary>What changed when we used foot position?</summary>
    <p>The earlier estimates were ${d.minShort.toFixed(2)} to ${d.maxShort.toFixed(2)} mm short of the line length needed for balance in the model. We tested a new estimate that assumes we know exactly where the feet are.</p>
    <figure class="twist-chart">
      <figcaption>Tall 60 kg model · foot support relative to the start</figcaption>
      <svg viewBox="0 0 332 185" role="img" aria-label="The green line uses exact foot position. The dashed line uses a single line reading. Both follow the same simulated approach.">
        <text x="60" y="17">Final two seconds</text>
        <path d="M60 38H316M60 97H316M60 156H316" stroke="#bacbd3"/>
        <text x="50" y="42" text-anchor="end">100%</text>
        <text x="50" y="101" text-anchor="end">50%</text>
        <text x="50" y="160" text-anchor="end">0%</text>
        <polyline points="${points(d.curves[0])}" stroke="#aa4624" stroke-width="3" stroke-dasharray="6 3" fill="none"/>
        <polyline points="${points(d.curves[1])}" stroke="#11645a" stroke-width="3" stroke-linejoin="round" fill="none"/>
        <text x="60" y="177">22 s</text>
        <text x="188" y="177" text-anchor="middle">23 s</text>
        <text x="316" y="177" text-anchor="end">24 s</text>
      </svg>
    </figure>
    <p><strong>Solid</strong> uses the simulated foot position. <strong>Dashed</strong> uses a single reading of line length and tension at the same time.</p>
    <p>With foot position known, support dipped to ${(100*d.low).toFixed(1)}% during the final second in the worst case. All runs in that comparison finished above 99%. This still assumes perfect measurements.</p>
    ${source('nine-recovery.md','Check the comparison and its limits')}
  </details>`;
}

function floorReplay(){
  const d=data['nine-floor'];
  if(!d)return '';
  const bars=d.examples.map(({kg,old,wide},i)=>{
    const y=16+i*89;
    return `<text x="6" y="${y}" font-weight="bold">${kg===60?'Tall':'Short'} model · ${kg} kg</text>
      ${[['Earlier',old,'#647987'],['Wider',wide,'#ac4824']].map(([name,value,color],j)=>{
        const top=y+10+26*j;
        return `<text x="6" y="${top+13}">${name}</text>
          <rect x="65" y="${top}" width="193" height="16" fill="#edf2f5"/>
          <rect x="65" y="${top}" width="${value*1.93}" height="16" fill="${color}"/>
          <text x="323" y="${top+13}" text-anchor="end">${value.toFixed(1)}%</text>`;
      }).join('')}`;
  }).join('');
  return `<details id="nine-floor" class="source-list">
    <summary>How much weight did the earlier estimates put back on the feet?</summary>
    <p>The lines carried most of the weight even after the feet touched down. This floor simulation uses a different movement model from the earlier height check.</p>
    <figure class="twist-chart">
      <figcaption>Foot support at the end, as a share of its starting value</figcaption>
      <svg viewBox="0 0 332 171" role="img" aria-label="${d.examples.map(r=>r.kg+' kg, earlier '+r.old.toFixed(1)+'%, wider '+r.wide.toFixed(1)+'%').join('. ')}">${bars}</svg>
    </figure>
    <p>The chart uses the wider frame with its original upper connection. Moving that connection closer to the wall caused the short model to touch down again during lift-off.</p>
    <p>${d.earlier==null?'Removing a pause still left the trip incomplete.':'Removing a pause let that model finish the trip. Its feet regained '+d.earlier.toFixed(1)+'% of their starting support.'}</p>
    ${source('nine-floor.md','Compare the floor and line loads')}
  </details>`;
}

function tripReplay(){
  const d=data['nine-trip'];
  if(!d)return '';
  const start=d.trace[0][0],end=d.trace.at(-1)[0];
  const x=t=>12+306*(t-start)/(end-start),y=h=>139-h;
  const points=i=>d.trace.map(r=>x(r[0]).toFixed(2)+','+y(r[i]).toFixed(2)).join(' ');
  return `<details id="nine-trip" class="source-list">
    <summary>Why does leg position change the return?</summary>
    <p><strong>${d.passed} of ${d.total} return comparisons passed.</strong> The body ended within ${Math.ceil(d.maxError)} mm of its starting height. The floor exerted no force in these runs.</p>
    <figure class="twist-chart">
      <figcaption>Lowest foot on the way down · ${d.shape} model, ${d.kg} kg · ${d.branch?'near wall':'original'}</figcaption>
      <svg viewBox="0 0 332 186" role="img" aria-label="The standing drawing crosses the floor. With the step pose held, the feet remain above it on the same trajectory.">
        <rect x="12" y="139" width="306" height="20" fill="#f2eae1"/>
        <path d="M12 139H318" stroke="#526171" stroke-width="1.5"/>
        <text x="12" y="17">Height above the starting floor</text>
        <text x="12" y="134">Floor</text>
        <polyline points="${points(2)}" fill="none" stroke="#11645a" stroke-dasharray="6 3" stroke-width="2.5"/>
        <polyline points="${points(1)}" fill="none" stroke="#aa4624" stroke-width="2.5"/>
        <text x="12" y="177">${(start/1000).toFixed(2)} s</text>
        <text x="318" y="177" text-anchor="end">${(end/1000).toFixed(2)} s</text>
      </svg>
    </figure>
    <p><strong>Standing (solid)</strong><br>The drawing passed ${(-d.low).toFixed(1)} mm below the starting floor.</p>
    <p><strong>Step held (dashed)</strong><br>The smallest gap above it was ${d.step.toFixed(1)} mm. Only the leg drawing changed. Neither result tells us when the feet take weight.</p>
    ${source('nine-trip.md','Inspect the return and both leg poses')}
  </details>`;
}

function riseReplay(){
  const d=data['nine-rise'];
  if(!d)return '';
  const seconds=Math.ceil(d.trace.at(-1)[0]/1000);
  const x=t=>13+305*t/(seconds*1000),y=h=>151-h*.21;
  const line=d.trace.map(([t,h])=>x(t)+','+y(h)).join(' ');
  const cm=v=>(v/10).toFixed(1);
  return `<details id="nine-rise" class="source-list">
    <summary>What happened on the half-metre climb?</summary>
    <p><strong>${d.passed} of ${d.total} comparisons passed.</strong> We tried two layouts on two virtual bodies, repeating each with smaller time steps.</p>
    <figure class="twist-chart">
      <figcaption>Largest overshoot · ${d.shape} model, ${d.kg} kg · ${d.branch?'near wall':'original'}</figcaption>
      <svg viewBox="0 0 332 179" role="img" aria-label="The body rose beyond the 50 cm target to ${cm(d.peak)} cm, then settled at ${cm(d.final)} cm.">
        <text x="13" y="18">Height gained</text>
        <path d="M13 151H318" stroke="#8498a7"/>
        <path d="M13 ${y(500)}H318" stroke="#a14c25" stroke-dasharray="5 3" stroke-width="2"/>
        <text x="13" y="38">50 cm target</text>
        <polyline points="${line}" fill="none" stroke="#11645a" stroke-linejoin="round" stroke-width="3"/>
        <text x="13" y="170">0 s</text>
        <text x="318" y="170" text-anchor="end">${seconds} s</text>
      </svg>
    </figure>
    <p>In this run the body rose ${cm(d.peak)} cm and settled at ${cm(d.final)} cm. The simulation assumes 30 kg of gear and does not move the arms.</p>
    ${source('nine-rise.md','See all four comparisons')}
  </details>`;
}

function holdReplay(){
  const d=data['nine-hold'];
  if(!d)return '';
  return `<details id="nine-hold" class="source-list">
    <summary>Does the simulation start in balance?</summary>
    <p><strong>${d.passed} of ${d.runs} runs passed.</strong> We checked ${d.layouts} support layouts on ${d.cases} combinations of body shape and weight, then repeated four runs with smaller time steps.</p>
    <p>The virtual body started at rest and stayed in place for ${d.seconds} seconds. This tells us we can compare movement from the same starting conditions. Recovery from a push and room for the arms are separate questions.</p>
    ${source('nine-hold.md','Check the starting balance')}
  </details>`;
}

function branchReplay(){
  const d=data['nine-branch'];
  if(!d)return '';
  const [first,second]=d.clips;
  return `<details id="nine-branch" class="source-list">
    <summary>Would moving the upper supports help?</summary>
    <p>We tried ${d.count} places to connect each upper support. Moving the connection closest to the wall helped on one climb and got in the way on the other.</p>
    <p><strong>First climb</strong><br>Blocked positions fell from ${first[0]} to ${first[1]}.</p>
    <p><strong>Second climb</strong><br>Blocked positions rose from ${second[0]} to ${second[1]}.</p>
    <p>Each comparison uses the same arm positions across nine virtual body and weight combinations. No layout cleared both climbs for everyone.</p>
    ${source('nine-branch.md','Compare the two climbs')}
  </details>`;
}

function endsReplay(){
  const d=data['nine-ends'];
  if(!d)return '';
  const [selection,check]=d.clips;
  return `<details id="nine-ends" class="source-list">
    <summary>Why does a wider frame still get in the way?</summary>
    <p>The previous pull point sat inside the virtual arm in ${d.occupied} positions. We moved the points apart, then tested ${(d.width/1000).toFixed(2)} m wide supports that bend around the arms.</p>
    <p><strong>Climb used to choose the shape</strong><br>Conflicts fell from ${selection[0]} to ${selection[1]}.</p>
    <p><strong>Other climb by the same person</strong><br>Conflicts fell from ${check[0]} to ${check[1]}. These counts compare the same arm positions on the tall 120 kg model.</p>
    <p>In all ${d.affected} body and weight combinations, some reaches hit the upper supports at every load level we checked.</p>
    ${source('nine-ends.md','See which reaches were blocked')}
  </details>`;
}

function spacingReplay(){
  const d=data['nine-spacing'];
  if(!d||!d.eligible.every(v=>v===d.common))return '';
  const bars=[['Original gap',d.lines[0]],['Wider gap',d.lines[1]],['Lower supports',d.lower]];
  return `<details id="nine-spacing" class="source-list">
    <summary>What happens when the arms move?</summary>
    <p>Wider spacing cleared the four original arm poses in all ${d.baseline} cases with line width included. More arm positions from the climbs exposed a problem.</p>
    <p><strong>Arm positions with a conflict</strong><br>Out of ${d.common.toLocaleString('en-US')} from the second climb on the tall model</p>
    <svg viewBox="0 0 312 104" role="img" aria-label="Original spacing, ${d.lines[0]}. Wider spacing, ${d.lines[1]}. Lower supports with wider spacing, ${d.lower}.">
      ${bars.map(([label,count],i)=>`<g transform="translate(0,${i*34})">
        <text x="1" y="19" font-size="13" fill="#32485c">${label}</text>
        <rect x="111" y="6" width="153" height="16" rx="3" fill="#e8eef2"/>
        <rect x="111" y="6" width="${count*153/500}" height="16" rx="3" fill="${i===1?'#087362':'#ae4828'}"/>
        <text x="309" y="19" text-anchor="end" font-size="13" fill="#253f56">${count}</text>
      </g>`).join('')}
    </svg>
    <p>The last bar shows the lower supports with wider spacing. Counts can overlap. We held the torso still and excluded arms that passed through the wall. Both climbs came from one person.</p>
    ${source('nine-spacing.md','See the comparisons and limits')}
  </details>`;
}

function detourReplay(){
  const d=data['nine-detour'];
  if(!d||!d.preview)return '';
  const picture=(x,label,points,color)=>`<g transform="translate(${x},0)">
    <text x="74" y="15" font-weight="600" font-size="13" text-anchor="middle" fill="#253f56">${label}</text>
    <rect x="3" y="25" width="142" height="161" rx="6" fill="#edf3f6"/>
    <g transform="translate(161,160) scale(.29,-.29)">
      ${d.preview.boxes.map(({centre:[z,y],size:[w,h]})=>`<rect x="${z-w/2}" y="${y-h/2}" width="${w}" height="${h}" rx="5" fill="#bed0dd" stroke="#54728a" stroke-width="3"/>`).join('')}
      <polyline points="${points.map(v=>v.join(',')).join(' ')}" fill="none" stroke="${color}" stroke-width="10" stroke-linejoin="round"/>
      ${points.map(([z,y])=>`<circle cx="${z}" cy="${y}" r="12" fill="${color}"/>`).join('')}
    </g>
  </g>`;
  return `<details id="nine-detour" class="source-list">
    <summary>How did the rear support change?</summary>
    <svg viewBox="0 0 300 192" role="img" aria-label="Side view. The old path went through the lowest box. The revised path passes below it.">
      ${picture(0,'Old path',d.preview.old,'#b84622')}${picture(152,'Revised path',d.preview.new,'#087362')}
    </svg>
    <p>Side view of one support and three boxes on the short virtual body. The simulation checked all nine boxes.</p>
    <p>${d.clear} of 9 baseline cases balanced and cleared the sampled poses. Moving the remaining ${d.room.toFixed(2)} kg behind the torso left ${d.rear} of 9. These supports have no thickness yet.</p>
    <p>With elbows raised, the line passed just ${d.gap.toFixed(2)} mm from the right forearm on the tall model. That gap could disappear once we include the line’s width.</p>
    ${source('nine-detour.md','See the frame and balance checks')}
  </details>`;
}

function pullReplay(){
  const p=data['nine-pull'];
  if(!p||p.flat.clear||p.stack.clear)return '';
  return `<details id="nine-pull" class="source-list">
    <summary>What changed when the lines pulled farther back?</summary>
    <p>We tested three body shapes at 60, 90 and 120 kg each. Both rear layouts could balance with the lines carrying all the weight. Starting with the feet flat made a difference.</p>
    <p><strong>Flat</strong> balanced through the transfer in ${p.flat.paths} of 9 cases. <strong>Stack</strong> managed ${p.stack.paths} of 9. These are stationary poses, with 30 kg of equipment.</p>
    <p>The closest Flat case had just ${p.flat.margin.toFixed(1)} mm to spare at the heel. Putting the unplaced 3.69 kg farther back left only ${p.flat.rear} of 9 cases.</p>
    <p>In both layouts the rear supports pass through equipment. We need a new path around the boxes.</p>
    ${source('nine-pull.md','See the results and limits')}
  </details>`;
}

function divideReplay(){
  const d=data['nine-divide'];
  if(!d||!d.excluded||d.upper>=75||d.mirrored>=27)return '';
  return `<details id="nine-divide" class="source-list">
    <summary>Why does one brake still get in the way?</summary>
    <p>Moving one brake down let the model balance in all nine baseline cases. But the other brake still needs room in front of the torso.</p>
    <p>On the short virtual body, the centre of the brake could get at most ${Math.ceil(d.upper)} mm from the battery outline during the recorded movements. It needs 75 mm.</p>
    <p>Moving the battery might help for those recordings alone. When we also reversed left and right, even a movable upright battery allowed less than ${Math.ceil(d.mirrored)} mm. A sideways battery had no common position.</p>
    ${source('nine-divide.md','See the balance and clearance checks')}
  </details>`;
}

function pairReplay(){
  const p=data['nine-pair'];
  if(!p||p.hit||p.mirrored>=150)return '';
  const diagram=(shift,label,hits)=>`<g transform="translate(${shift},0)">
    <text x="72" y="15" text-anchor="middle" fill="#32485c" font-size="13" font-weight="600">${label}</text>
    <rect x="12" y="24" width="120" height="166" rx="4" fill="#edf2f6"/>
    <path d="M72 25V189" stroke="#8195a6" stroke-dasharray="4 4"/>
    ${p.trial.map(([x,y],i)=>`<g transform="translate(${72+x*.396},${190-(y-10)*.396})">
      <circle r="29.7" fill="${hits[i]?'#fce7df':'#d2ece7'}" stroke="${hits[i]?'#a04220':'#22615c'}"/>
      <text y="4" text-anchor="middle" font-size="12" fill="${hits[i]?'#913711':'#164c49'}">${hits[i]?'Hit':'Clear'}</text>
    </g>`).join('')}
  </g>`;
  return `<details id="nine-pair" class="source-list">
    <summary>Would moving the battery free enough space?</summary>
    <p>We left the battery out of the front space. The two circles show the brake estimates. Both cleared ${p.moments.toLocaleString('en-US')} moments on the short virtual body.</p>
    <svg viewBox="0 0 300 200" role="img" aria-label="The upper brake intersects the mirrored movement. Both brakes stay fixed.">
      ${diagram(0,'Recorded',[false,false])}${diagram(156,'Mirrored',p.hits)}
    </svg>
    <p>Both climbs came from one person. We reversed left and right as an extra test. That left less than ${Math.ceil(p.mirrored)} mm between possible centre positions. The two circles need 150 mm.</p>
    <p>Battery placement and balance remain open.</p>
    ${source('nine-pair.md','See the geometry checks')}
  </details>`;
}
function smallerStop(){
  const rows=data['small-stop'];
  if(!rows)return '';
  const ink=['#176256','#954c0d','#96395c'];
  const lines=rows.map(({limitNm,dropSeriesMm:v},i)=>{
    const points=v.map((d,j)=>[14+j*9.5,20+d*.85].join(',')).join(' ');
    const end=20+v.at(-1)*.85;
    return `<g fill="${ink[i]}">
      <polyline points="${points}" stroke="${ink[i]}" stroke-width="2.5" fill="none"/>
      <circle cx="242" cy="${end}" r="3"/>
      <text x="251" y="${end+4}" font-size="13" font-weight="600">${limitNm} Nm</text>
    </g>`;
  }).join('');
  return `<details id="small-stop" class="source-list">
    <summary>How far did the virtual wearer drop?</summary>
    <p>We interrupted both drives during descent. All three runs start with the same 120 kg virtual wearer and 30 kg of equipment.</p>
    <svg viewBox="0 0 304 217" role="img" aria-label="Drop over the first 600 milliseconds. The 16 and 20 Nm curves cross the 150 mm limit.">
      <g fill="#425665" font-size="12">
        <path d="M14 20H242M14 147.5H242" stroke="#718594" stroke-dasharray="4 3"/>
        <text x="14" y="14">0 mm</text>
        <text x="14" y="141">150 mm limit</text>
        <text x="14" y="207">Start</text><text x="242" y="207" text-anchor="end">0.60 s</text>
      </g>
      ${lines}
    </svg>
    <div class="stock-check">
      <table aria-label="Drop at 600 milliseconds and time past the limit">
        <thead><tr><th scope="col">Ceiling</th><th scope="col">Drop</th><th scope="col">Past limit</th></tr></thead>
        <tbody>${rows.map(r=>`<tr><th scope="row">${r.limitNm} Nm</th><td>${r.dropSeriesMm.at(-1).toFixed(1)} mm</td><td>${r.over150S==null?'Never':r.over150S*1000+' ms'}</td></tr>`).join('')}</tbody>
      </table>
    </div>
    <p>The 16 Nm run later failed its energy check and ended early. The graph covers only the common first 0.60 seconds. Hardware performance remains unknown.</p>
    ${source('small-stop.md','See the checks and the incomplete run')}
  </details>`;
}
function smallerBrakes(){
  const d=data['small-brake'];
  if(!d)return '';
  return `<details id="small-brake" class="source-list">
    <summary>What would smaller brakes save?</summary>
    <p>The smaller priced pair saves ${money(d[0].pair-d[1].pair)} but halves the operating rating. We found a third option with a 20 Nm rating and no confirmed price.</p>
    <div class="stock-check">
      <table aria-label="Regular rope comparison before harness and missing costs">
        <thead><tr><th scope="col">Rating</th><th scope="col">Gear</th><th scope="col">Subtotal</th></tr></thead>
        <tbody>${d.map(r=>`<tr><th scope="row">${r.nm} Nm</th><td>${r.kg.toFixed(2)} kg</td><td>${money(r.total)}</td></tr>`).join('')}</tbody>
      </table>
    </div>
    <p>Subtotals include past spending and regular rope. Weights use catalogue figures. The seller reports shipping weights. All three omit the harness and unfinished work.</p>
    ${source('small-brake.md','Compare listings and missing costs')}
  </details>`;
}
function pelvisReplay(){
  const d=data['nine-pelvis'];
  if(!d?.ruledOut)return '';
  return `<details id="nine-pelvis" class="source-list">
    <summary>What happened when we moved the brakes lower?</summary>
    <p>Moving 7 kg near the pelvis kept the total equipment weight at 30 kg. Balance depended on where the remaining 3.69 kg of upper equipment sat.</p>
    <div class="stock-check">
      <table aria-label="Static balance before checking body clearance">
        <thead><tr><th scope="col">Remaining weight</th><th scope="col">Balanced</th></tr></thead>
        <tbody>${['Centred','Rearward','Forward'].map((label,i)=>`<tr><th scope="row">${label}</th><td>${d.counts[i]} of 9</td></tr>`).join('')}</tbody>
      </table>
    </div>
    <p>Leaning forward put the hands in the way. Adding ${d.moments} recorded moments ruled out all remaining side-by-side positions we checked on the short 60 kg virtual body.</p>
    ${source('nine-pelvis.md','Check the balance and motion results')}
  </details>`;
}
function staggerReplay(){
  const d=data['nine-stagger'];
  if(!d?.excluded)return '';
  return `<details id="nine-stagger" class="source-list">
    <summary>Could the brakes and battery fit side by side?</summary>
    <p>We gave all three pieces freedom to slide sideways, up, down and as much as 30 mm forward. Each setting had to stay fixed through ${d.moments.toLocaleString('en-US')} moments from two climbs on the short virtual body.</p>
    <p>All ${d.checks} checks ruled out fitting the three together, even with no gaps. This covers both battery orientations, two estimates of waist position and two levels of body detail.</p>
    <p>The brakes alone might still fit in this space.</p>
    ${source('nine-stagger.md','See how the available space was checked')}
  </details>`;
}
function columnReplay(){
  const d=data['nine-column'],h=data['nine-height'];
  if(!d||!h)return '';
  const fmt=n=>n.toLocaleString('en-US');
  const slots=[['bottom','Below'],['middle','Between'],['top','Above']];
  return `<details id="nine-column" class="source-list">
    <summary>Did stacking the front boxes help?</summary>
    <p>All six stacks still got in the way. We rechecked only the ${fmt(d.base)} drawings where the original layout had problems. Other positions could have new conflicts.</p>
    <div class="stock-check">
      <table aria-label="Previously affected drawings still showing a crossing">
        <thead><tr><th scope="col">Battery</th><th scope="col">Low stack</th><th scope="col">Raised</th></tr></thead>
        <tbody>${slots.map(([key,label])=>`<tr><th scope="row">${label}</th><td>${fmt(d[key+'10'])}</td><td>${fmt(d[key+'45'])}</td></tr>`).join('')}</tbody>
      </table>
      <p>Raising the stack 35 mm cleared the waist band in the reference poses. The arms still crossed the brake boxes during both climbs.</p>
    </div>
    <p>On the short virtual body, two round brakes down the middle need ${h.requiredMm} mm between their centres. The recorded arm motion leaves less than ${Math.ceil(h.boundMm)} mm. Sliding them up or down cannot resolve that gap.</p>
    ${source('nine-column.md','Check the six layouts and height limit')}
  </details>`;
}
function splitReplay(){
  const clips=data['nine-replay'];
  if(!clips)return '';
  const fmt=n=>n.toLocaleString('en-US');
  const total=k=>fmt(clips.reduce((sum,r)=>sum+r[k],0));
  return `<details id="nine-replay" class="source-list">
    <summary>Where did the front boxes get in the way?</summary>
    <p>The original split cleared all 221 reference drawings. We then replayed two climbs on 13 virtual bodies. A drawing counts once if any check found a crossing at that moment.</p>
    <div class="stock-check">
      <table aria-label="Drawings with crossings in the split equipment layouts">
        <thead><tr><th scope="col">Clip</th><th scope="col">Checked</th><th scope="col">Split</th><th scope="col">+30 mm</th></tr></thead>
        <tbody>${clips.map((r,i)=>`<tr><th scope="row">${i+1}</th>
          <td>${fmt(r.drawings)}</td><td>${fmt(r.split)}</td><td>${fmt(r.extra)}</td></tr>`).join('')}</tbody>
      </table>
      <p>Of ${total('split')} affected drawings in the original split, ${total('every')} showed a crossing in every available check. The brake boxes were involved in ${total('brakes')} and the battery in ${total('battery')}. A drawing can involve both.</p>
      <p>Moving the front group 30 mm farther out cleared ${total('cleared')} earlier cases and added ${total('added')} new ones. Both recordings are from one performer. We excluded 734 incomplete moments.</p>
    </div>
    <p>We also checked smaller shapes entirely inside the round brake outlines. Even those crossed an arm or hand in ${fmt(data['nine-core'])} drawings. Rounding the corners alone cannot resolve the problem.</p>
    ${source('nine-replay.md','Compare both replays')}
  </details>`;
}
function frontRear(){
  const d=data['nine-front'];
  if(!d)return '';
  const [first,second]=d.results;
  return `<details id="nine-front" class="source-list">
    <summary>Where did the weight go?</summary>
    <p>One of ${d.total} arrangements passed the first comparison. It split the same nine boxes between the front and back. The side positions we tried got in the way of the arms or harness.</p>
    <div class="stock-check">
      <svg viewBox="0 0 460 172" role="img" aria-label="Schematic side view with 9.8 kilograms behind the torso and 9.5 in front">
        <rect width="460" height="172" rx="14" fill="#f1f6fa"/>
        <path d="M199 27 Q230 15 261 27 L273 54 L258 139 Q230 150 202 139 L187 54 Z" fill="#c2d1e1"/>
        <rect x="151" y="75" width="31" height="36" rx="4" fill="#3669a3"/>
        <rect x="142" y="114" width="40" height="31" rx="4" fill="#3669a3"/>
        <rect x="278" y="23" width="29" height="43" rx="4" fill="#148878"/>
        <rect x="278" y="69" width="37" height="42" rx="4" fill="#148878"/>
        <g font-size="19" fill="#153454" text-anchor="middle"><text x="74" y="59">Back</text><text x="383" y="59">Front</text>
          <text font-size="24" font-weight="700" x="74" y="93">9.8 kg</text>
          <text font-size="24" font-weight="700" x="383" y="93">9.5 kg</text>
          <text x="230" y="89" font-size="17">Torso</text></g>
      </svg>
      <p>Side view, schematic. The brake pair and battery are in front. The drives, limiters and electronics stay behind. Another 3.69 kg above the waist still has no fixed position.</p>
      <table aria-label="Static balance and crossing tradeoff">
        <thead><tr><th scope="col">Check</th><th scope="col">Split</th><th scope="col">Front +${second.extraMm} mm</th></tr></thead>
        <tbody>${[['Centred',r=>r.balanced.centred+' / 9'],['Rear weight',r=>r.balanced.rear+' / 9'],
          ['Crossings',r=>r.affected+' / 221']].map(([name,value])=>`<tr><th scope="row">${name}</th>
          <td>${value(first)}</td><td>${value(second)}</td></tr>`).join('')}</tbody>
      </table>
      <p>The first two rows count balanced cases with the 3.69 kg centred or behind the torso. Moving the front boxes farther out helped balance but put a box through the virtual left forearm in four drawings.</p>
    </div>
    ${source('nine-groups.md','See the tradeoff and limits')}
  </details>`;
}
function nineBalance(){
  const rows=data['nine-balance'];
  if(!rows)return '';
  return `<details id="nine-balance" class="source-list">
    <summary>Why did both layouts fail the balance check?</summary>
    <p>The earlier simulation kept the weight centred. Here the nine boxes weigh 19.3 kg and sit behind the torso. We checked the moment the feet stop carrying weight while still touching the floor.</p>
    <div class="stock-check">
      <h3>Excess distance behind the wearer</h3>
      <p>Each range covers three body shapes. It shows how far the boxes’ combined centre of mass sits beyond the last balanced position we found at that height.</p>
      <table aria-label="Excess rear offset of the nine boxes in millimetres">
        <thead><tr><th scope="col">Wearer</th><th scope="col">Flat</th><th scope="col">Stack</th></tr></thead>
        <tbody>${[60,90,120].map(kg=>{
          const cases=rows.filter(r=>r.kg===kg);
          const cell=key=>{
            const gaps=cases.map(r=>r[key]);
            return `<td>${Math.round(Math.min(...gaps))}–${Math.round(Math.max(...gaps))} mm</td>`;
          };
          return `<tr><th scope="row">${kg} kg</th>${cell('flat')}${cell('stack')}</tr>`;
        }).join('')}</tbody>
      </table>
    </div>
    <p>Both layouts still missed balance when we let one wall contact lose all its load. We need to compare ways of distributing the weight around the wearer. This test covers one static transition.</p>
    ${source('nine-balance.md','View the balance calculations')}
  </details>`;
}
function boxShift(){
  const rows=data['nine-shift'];
  if(!rows)return '';
  const labels={base:'Unchanged',up5:'Up 5 mm',back5:'Back 5 mm',up10:'Up 10 mm',back10:'Back 10 mm'};
  return `<details id="nine-shift" class="source-list">
    <summary>What difference did 10 mm make?</summary>
    <p>We revisited five moments when the boxes caught the harness. Each moment was tested on 13 virtual body shapes. We counted a drawing if either waist estimate or mesh showed a crossing.</p>
    <div class="stock-check">
      <table aria-label="Drawings with equipment crossings by position">
        <thead><tr><th scope="col">Move</th><th scope="col">5 moments</th><th scope="col">17 poses</th></tr></thead>
        <tbody>${rows.map(({key,recorded,reference})=>`<tr><th scope="row">${labels[key]}</th>
          <td>${recorded} / 65</td><td>${reference} / 221</td></tr>`).join('')}</tbody>
      </table>
    </div>
    <p>Flat and Stack gave identical counts. Moving back shifts the mass of all nine boxes farther behind the wearer. These selected moments alone cannot establish clearance through a whole climb.</p>
    ${source('nine-shift.md','Compare the positions and tradeoffs')}
    <h3>Both recordings</h3>
    <p>Each drawing is one virtual body at one moment. We counted it once if either layout crossed a modelled surface on any mesh or waist estimate.</p>
    <div class="stock-check">
      <table id="nine-regression" aria-label="Equipment crossings before and after moving back 10 mm">
        <thead><tr><th scope="col">Clip</th><th scope="col">Drawings</th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
        <tbody>${data['nine-regression'].map((r,i)=>`<tr><th scope="row">${i+1}</th>
          <td>${r.drawings.toLocaleString('en-US')}</td><td>${r.original}</td><td>${r.original-r.cleared+r.newEither}</td></tr>`).join('')}</tbody>
      </table>
    </div>
    <p>We excluded 734 incomplete moments. The boxes leave out the frame, rollers and line. This replay cannot show how a loaded harness fits or balances.</p>
    ${source('nine-regression.md','See the full replay')} · ${source('nine-recheck.md','Earlier conflicts')}
  </details>`;
}
function secondRecording(){
  const r=data['nine-second'];
  if(!r)return '';
  const {card}=nineDrawings();
  const rows=[['Every twelfth frame','sampled'],['Between samples','between'],['Unique to this layout','exclusive']];
  return `<details id="nine-second" class="source-list">
    <summary>Which boxes caught the harness?</summary>
    <p>Orange marks the two boxes that crossed the waist belt in the second recording. The right box crossed it in all 127 affected drawings. The left box crossed it in ten. Both views are from behind at the same scale.</p>
    <div class="box-faces nine-layouts">${card('flat','Flat',r.flat)}${card('stack','Stack',r.stack)}</div>
    <div class="stock-check">
      <p>We checked 4,182 instants on 13 virtual shapes. Each drawing counts once when both meshes show a crossing.</p>
      <table aria-label="Drawings with crossings in the second recording">
        <thead><tr><th scope="col">Selection</th><th scope="col">Flat</th><th scope="col">Stack</th></tr></thead>
        <tbody>${rows.map(([label,k])=>`<tr><th scope="row">${label}</th>
          <td>${r.flat[k]}</td><td>${r.stack[k]}</td></tr>`).join('')}</tbody>
      </table>
    </div>
    <p>We excluded 116 incomplete instants. This recording supports only one estimate of waist movement. The first recording showed how much that estimate matters.</p>
    ${source('nine-second.md','See the second recording')} · ${source('nine-clip.md','Compare the first')}
  </details>`;
}
function nineBoxes(example){
  if(example.name!==data['box-audit'].brake)return '';
  const {card,palette}=nineDrawings(),motion=data['nine-motion'],axes=data['nine-axes'];
  const checks=[['Scheduled','scheduled'],['Of those, left turns','turn'],['Earlier misses','missed']];
  return `<details id="nine-boxes">
    <summary>How much space do the two layouts take?</summary>
    <p>Same nine boxes, shown from behind at the same scale. The stack is narrower and sticks out farther.</p>
    <div class="box-key">${Object.values(palette).map(([label,color])=>`<span><svg viewBox="0 0 12 12" aria-hidden="true"><rect width="12" height="12" rx="3" fill="${color}"/></svg>${label}</span>`).join('')}</div>
    <div class="box-faces nine-layouts">${card('flat','Flat')}${card('stack','Stack')}</div>
    <p>The counts compare one fixed position with an adjustment made once while standing. We checked 13 body shapes in 17 poses each. With the adjustment, both layouts still crossed the waist belt in one left turn.</p>
    ${nineClip()}
    <div class="stock-check" id="nine-motion">
      <h3>Earlier sample from both recordings</h3>
      <p>Both layouts crossed the same harness surfaces at the same times. Each count pairs one body shape with one recorded instant.</p>
      <table aria-label="Equipment crossings on both meshes">
        <thead><tr><th scope="col">Selection</th><th scope="col">Flat</th><th scope="col">Stack</th></tr></thead>
        <tbody>${checks.map(([label,key])=>`<tr><th scope="row">${label}</th>
          ${['flat','stack'].map(k=>`<td>${motion[key][k].both} / ${motion[key].samples.toLocaleString('en-US')}</td>`).join('')}</tr>`).join('')}
        </tbody>
      </table>
      <p>We separately checked three instants that an earlier sample missed. Using a fourth waist marker to estimate the pose changed the count from ${axes.missed.original} to ${axes.missed.alternative}. The crossings depend on how we reconstruct the movement.</p>
      ${source('nine-motion.md','Check the recordings and their limits')}
    </div>
    <p>The harness is a thin surface here. The frame, rollers and line still need space. Loaded motion remains untested.</p>
    ${source('nine-boxes.md','See the adjustment and weight comparison')}
  </details>`;
}
function boxAudit(example){
  const audit=data['box-audit'];
  if(example.name!==audit.brake)return '';
  const face=mm=>mm.slice().sort((a,b)=>b-a);
  const outline=(mm,style)=>{
    const [w,h]=face(mm);
    return `<rect x="${(180-w)/2}" y="${(166-h)/2}" width="${w}" height="${h}" ${style}/>`;
  };
  const cards=[['Drive','drive','gear','gearbox'],['Brake body','brake','brake','brake'],['Battery','power','power','battery']];
  return `<details id="box-audit">
    <summary>Can we keep the old equipment layout?</summary>
    <p><strong>The two brake boxes need new space.</strong> Each has a 150 mm square face. The old brake space was 120 mm across. The drives could use those old slots individually.</p>
    <p>Dashed outlines show the old spaces. Solid outlines show the new boxes at the same scale, largest face forward. The fit check compares all three dimensions.</p>
    <div class="box-faces">${cards.map(([label,k,slot,old])=>{
      const box=audit.boxes[k],fits=box.oldFits.includes(slot),color=fits?'#137462':'#ab4516';
      return `<div><strong>${label}</strong>
        <svg viewBox="0 0 180 166" aria-hidden="true">
          ${outline(box.mm,`fill="${color}" fill-opacity=".14" stroke="${color}" stroke-width="2.5"`)}
          ${outline(audit.oldSlots[slot],'fill="none" stroke="#243f57" stroke-width="2" stroke-dasharray="6 4"')}
        </svg>
        <b>${fits?'Fits':'Too large for'} old ${old} slot</b>
        <span>${face(box.mm).join(' × ')} mm</span>
      </div>`;
    }).join('')}</div>
    <p>${audit.boxCount} boxes total ${audit.boxLitres.toFixed(2)} L, down from ${audit.oldLitres.toFixed(2)} L. Of that, ${audit.assumedLitres.toFixed(2)} L still uses assumed sizes for the limiters and electronics. The frame, rollers, line and harness are outside these boxes.</p>
    ${source('box-audit.md','Check sources and what is missing')}
  </details>`;
}
function layoutSplit(example,room){
  const {ledger,trials}=data['layout-split'];
  const rows=ledger.cases.filter(r=>r.name===example.name &&
    (r.source!=='listing'||!data['nine-weights'].excluded.includes(example.name)));
  if(!rows.length)return '';
  const short=trials.filter(r=>r.kg===120&&r.profile==='short');
  const motion=data['split-motion'].runs.filter(r=>r.dt===.00025);
  return `<details id="layout-split">
    <summary>What changes with a ${ledger.wornKg} kg full-body reference?</summary>
    <p>One TECHNIC M/L is counted below the waist as a weight comparison. Custom weight and fit remain unknown. Prices above still exclude the harness.</p>
    ${rows.map(r=>`<div class="line fine"><span>${r.source==='catalogue'?'Catalogue':'Seller'} · overall</span><b>${room(r.wornRoomKg)}</b></div>`).join('')}
    ${example.name===ledger.cases[0].name?`<h3>Which edge of the foot stays down?</h3>
      <p>Shorter drawing, 120 kg wearer. Without friction, the feet here carry just ${short[0].floor995N.toFixed(2)} N. Only the split of the same 30 kg of gear changes.</p>
      ${short.map(r=>`<div class="line fine"><span>${Number(r.lowerGearKg.toFixed(3))} kg below</span><b>${esc(r.edge995)} edge</b></div>`).join('')}
      <p>With simulated friction, both the 7.01 and 8.041 kg cases still use the front edge here. They differ when only ${short[0].floor999N.toFixed(2)} N remains on the feet.</p>
      <h3>In motion, both leave from the front</h3>
      <p>First sample with no floor support for each adjusted start, measured in milliseconds on the finer grid.</p>
      ${motion.map(r=>`<div class="line fine"><span>${Number(r.lowerKg.toFixed(3))} kg below</span><b>${r.releaseMs} ms</b></div>`).join('')}
      <p>The difference is one time step. The coarser grid shows no difference. Neither result establishes a better fit.</p>
      ${source('split-motion.md','Compare the moving starts')} · `:''}
    ${source('layout-split.md','See the full-body weight comparison')}
  </details>`;
}
function harnessRoom(key,index){
  const study=data['harness-room'],example=roomExamples()[index],row=example.costs[key],base=study.base[key];
  const room=kg=>Math.abs(kg).toFixed(2)+' kg '+(kg<0?'over':'left');
  const label=example.role==='holding'?'Holding only. This price does not cover stopping a moving load.':'Service example. Performance in this design is unknown.';
  const gap=row.withPaidUsd==null?null:budgetPosition(row.withPaidUsd);
  const width=amount=>600*amount/Math.max(study.stretchUsd,row.withPaidUsd);
  const amounts=[study.paidUsd,base.newUsd,example.pairUsd];
  const colors=['#657d93','#1b5377','#147869'];
  let start=0;
  return `<div id="harness-room" class="system-screen">
    <div class="room-grid"><div><h3>Before adding a custom harness</h3>
    <p>${label} ${example.sellerUnitKg!=null?'Both new listings show zero stock. Prices are indicative. The Basic listing also conflicts on size.':''}</p>
    ${gap?`<div class="room-summary">
      <div><b>${money(row.withPaidUsd)}</b> subtotal</div>
      <div><b>${gap.stretch}</b> ${money(study.stretchUsd)} stretch</div>
      <svg viewBox="0 0 600 24" aria-hidden="true">
        <rect x="0" y="3" width="600" height="18" fill="#dbe4e9"/>
        ${amounts.map((amount,i)=>{
          const left=start;
          start+=width(amount);
          return `<rect x="${left}" y="3" width="${width(amount)}" height="18" fill="${colors[i]}"/>`;
        }).join('')}
        <rect x="${width(study.preferredUsd)-2}" y="0" width="4" height="24" fill="#ff692e"/>
      </svg>
      <span>Orange mark · ${money(study.preferredUsd)} preferred</span><strong>${gap.preferred}</strong>
    </div>`:`<p><strong>Subtotal unknown.</strong> The pair has no recorded price. The other priced items already come to ${money(base.withPaidUsd)} including prior spending.</p>`}
    <div class="line fine"><span class="room-paid">Already spent</span><b>${money(study.paidUsd)}</b></div>
    <div class="line fine"><span class="room-base">Drives, pack, limiters and line</span><b>${money(base.newUsd)}</b></div>
    <div class="line fine"><span class="room-pair">Brake pair</span><b>${money(example.pairUsd)}</b></div>
    <div class="line fine"><span>New costs before harness</span><b>${money(row.newUsd)}</b></div>
    <p>The harness, integration, independent protection, review and other gaps must share any money left.</p>
    </div><div><h3>Earlier frame · ${study.trialKg} kg gear assumption</h3>
    <p>This comparison uses the earlier 2.66 kg frame. The revised frame weighs about ${data['nine-ledger'].frame.toFixed(2)} kg in the model. ${source('nine-ledger.md','See revised figures')}</p>
    <p>Both brakes count above the waist. The same ${study.carriedM} m of line counts below it. The wearer’s mass is separate.</p>
    ${Object.entries(example.weights).filter(([source])=>source!=='listing'||!data['nine-weights'].excluded.includes(example.name)).map(([source,w])=>`<div class="room-mass">
      <div class="line"><strong>${source==='catalogue'?'Catalogue':'Seller'} weight</strong><b>${w.partialKg.toFixed(2)} kg</b></div>
      <div class="line fine"><span>Above waist</span><b>${room(w.upperRoomKg)}</b></div>
      <div class="line fine"><span>Below waist</span><b>${room(w.lowerRoomKg)}</b></div>
      <div class="line fine"><span>Overall</span><b>${room(w.roomKg)}</b></div>
    </div>`).join('')}
    <p>These are partial weights. ${data['nine-weights'].excluded.includes(example.name)?'Shipping weight excluded. ':example.weights.listing?'The two sources may weigh different parts of the assembly. ':''}Remaining space must also cover unmeasured equipment.</p>
    </div></div>
    ${example.sellerUnitKg!=null?`<p>Compared with ${esc(data['brake-options'].reference)}, this pair lists for ${money(example.savingUsd)} less and adds ${example.extraKg.toFixed(2)} kg by catalogue weight. The seller’s ${example.sellerUnitKg} kg per brake conflicts with the manufacturer’s table.</p>`:
      index===0?'<p>Two cheaper listings exceed the weight allowance above the waist before adding a harness. Select a BFK457 example to compare.</p>':''}
    ${nineBoxes(example)}
    ${boxAudit(example)}
    ${layoutSplit(example,room)}
    ${source('small-brake.md','Smaller brake comparison')} · ${source('brake-options.md','Compare the cheaper listings')} · ${source('harness-room.md','Cost and weight assumptions')}
  </div>`;
}
function jointPanel(){
  const j=data['joint-cost'];
  return `<section class="card inset wide" id="joint-study">
    <div class="line"><h2>What would the whole project cost?</h2>${source('joint-cost.md','Sources')}</div>
    <p><strong>Prefer ${money(c.target)} or less.</strong> Consider up to about ${money(data['budget-preferences'].stretchTotal)} only for clear benefits. Both figures include ${money(c.paid)} already spent. The full cost is unknown.</p>
    ${returnPower()}
    ${brakeWeights()}
    ${rigLedger()}
    <p>Two robot actuators and one battery cost <strong>${money(j.pairUsd+j.packUsd)}</strong> at listed prices. Neither the drive nor the battery has been verified for this use.</p>
    <div class="room-picks"><div><label for="joint-harness">Full-body harness reference</label>
    <select id="joint-harness"><option value="CUSTOM">Custom · cost unknown</option><option value="TECHNIC">TECHNIC standard</option><option value="EXPERT">EXPERT 3D standard</option></select>
    </div><div><label for="joint-price">Rope price for the same 50 m inventory</label>
    <select id="joint-price"><option value="regular">200 ft · regular</option><option value="sale">200 ft · sale</option><option value="twoShort">2 × 150 ft · earlier</option></select>
    </div><div id="room-choice"><label for="room-brake">Brake comparison</label>
      <select id="room-brake">${roomExamples().map((item,i)=>`<option value="${i}">${esc(item.name)} · ${item.role==='holding'?'holding only':'service'}</option>`).join('')}</select></div>
    </div><div id="joint-result" aria-live="polite">${harnessRoom('regular',0)}</div>
    <p>Stopping performance, cooling, integration, protection and review remain open. No purchase proposed.</p>
    ${source('stop-cost.md','Why holding and stopping differ')}
  </section>`;
}
function fitBudget(rows){
  const family=rows[0].family;
  const stretch=money(data['budget-preferences'].stretchTotal);
  return `<div class="system-screen" id="fit-budget">
    <h3>What if we need more sizes?</h3>
    <p>The ${esc(family)} harnesses share one drive pair and battery. Prices exclude brakes. “Outside” counts how many of the 5,428 measured heights fall outside all sizes in that row.</p>
    <table><thead><tr><th>Sizes</th><th>Outside</th><th>New</th><th>With paid</th></tr></thead>
    <tbody>${rows.map(r=>`<tr><th scope="row">${r.count}</th><td>${r.outside.toLocaleString('en-US')}</td><td>${money(r.listedNewUsd)}</td><td>${money(r.listedWithPaidUsd)}</td></tr>`).join('')}</tbody></table>
    <h3>Including the holding pair and past spending</h3>
    <table id="stretch-costs"><thead><tr><th>Sizes</th><th>Subtotal</th><th>vs ${money(c.target)}</th><th>To ${stretch}</th></tr></thead>
    <tbody>${rows.map(r=>{
      const gap=budgetPosition(r.withHoldingPaidUsd);
      return `<tr><th scope="row">${r.count}</th><td>${money(r.withHoldingPaidUsd)}</td><td>${gap.preferred}</td><td>${gap.stretch}</td></tr>`;
    }).join('')}</tbody></table>
    <p>Any room left must cover all unpriced work. The extra sizes reduce height exclusions. Fit under load and stopping remain unverified.</p>
    ${source('technic-budget.md','Compare TECHNIC and EXPERT')}
    ${source('fit-budget.md','See the earlier cost assumptions')}
  </div>`;
}
function stopRoom(key){
  const study=data['stop-room'];
  const [lighter,heavier]=study.examples;
  const stock=data['technic-budget'].rows.find(r=>r.rope===key&&r.count===3);
  const summary=example=>example.costs.find(r=>r.rope===key&&r.count===3);
  const gap=budgetPosition(summary(lighter).totalUsd);
  const mass=example=>example.weights.catalogue.partialKg.toFixed(2);
  return `<div class="system-screen" id="stop-room">
    <h3>Three TECHNIC sizes with service brakes</h3>
    <p>We have ${money(data['budget-preferences'].stretchTotal-stock.listedWithPaidUsd)} and ${study.baseRoomKg.toFixed(2)} kg left for brakes and every other gap in the 30 kg example. Each row replaces the holding pair.</p>
    <table><thead><tr><th>Pair</th><th>New</th><th>With paid</th></tr></thead>
    <tbody>${study.examples.map(x=>`<tr><th scope="row">${esc(x.name.split('-').pop())}</th><td>${money(summary(x).newUsd)}</td><td>${money(summary(x).totalUsd)}</td></tr>`).join('')}</tbody></table>
    <p><strong>The 12N example is ${gap.preferred} the preferred total.</strong> Compared with about ${money(data['budget-preferences'].stretchTotal)}, that’s ${gap.stretch}. Prices are for businesses and exclude shipping.</p>
    <p>Using catalogue weights and one M/L worn, partial gear comes to <strong>${mass(lighter)} kg</strong> for 12N and ${mass(heavier)} kg for 14N. Neither stop has been verified.</p>
    ${source('stop-room.md','Check the weight and price differences')}
  </div>`;
}
function jointResult(key,family='TECHNIC'){
  const j=data['joint-cost'],price=data['stop-cost'].options.staticExample.prices[key];
  const examples=data['stop-cost'].options,hold=examples.staticExample;
  const select=name=>data[name].rows.filter(r=>r.rope===key);
  const expert=select('fit-budget').filter(r=>r.family==='EXPERT'),tech=select('technic-budget');
  const rows=family==='TECHNIC'?tech:expert;
  const [r]=rows,kg=j.partialOverKg+(r.wornGrams['M/L']-expert[0].wornGrams['M/L'])/1000;
  const difference=expert[1].withHoldingPaidUsd-tech[2].withHoldingPaidUsd;
  return `<p><strong>Three TECHNIC sizes cost ${money(difference)} less than two EXPERT sizes.</strong> They exclude 11 surveyed heights instead of 403. Actual fit is unknown.</p>
    ${family==='TECHNIC'?stopRoom(key):''}
    <h3>One ${esc(family)} M/L harness</h3>
    <div class="line fine"><span>Rope included below</span><b>${money(j.rows[key].ropeUsd)}</b></div>
    <div class="line fine"><span>Listed new costs</span><b>${money(r.listedNewUsd)}</b></div>
    <div class="line fine"><span>Including ${money(j.paidUsd)} paid</span><b>${money(r.listedWithPaidUsd)}</b></div>
    <p><strong>${budgetPosition(r.listedWithPaidUsd).preferred} the preferred total. ${budgetPosition(r.listedWithPaidUsd).stretch} to the stretch figure.</strong> Counts one harness and two limiter allowances. Partial weight above ${(Math.floor(kg*100)/100).toFixed(2)} kg.</p>
    <h3>What if we add two holding brakes?</h3>
    <div class="line fine"><span>Pair at listed prices</span><b>+${money(price.pairUsd)}</b></div>
    <div class="line fine"><span>Revised new costs</span><b>${money(r.withHoldingNewUsd)}</b></div>
    <div class="line fine"><span>Including prior spending</span><b>${money(r.withHoldingPaidUsd)}</b></div>
    <p><strong>${budgetPosition(r.withHoldingPaidUsd).preferred} the preferred total. ${budgetPosition(r.withHoldingPaidUsd).stretch} to the stretch figure.</strong> This adds ${hold.pairKg} kg. The price covers a static rating only. A separate example with a moving load rating adds ${examples.serviceExample.pairKg} kg instead. Its price is unknown.</p>
    ${fitBudget(rows)}`;
}
function budget(){
  const options=data['cost-options'];
  const bridge=data['mass-bridge'],weights=data['mass-evidence'];
  const scope=data['climb-scope'];
  return `<div class="columns">${jointPanel()}${gearedPanel()}${driveBasket()}<section class="card inset"><div class="line"><h2>Separate bench study costs</h2>${source('cost-options.md','Cost review')}</div>
   <p>${esc(options.recommendation)} Prices from ${date(options.asOf)} include the same optional $155 measurement example. Fabrication, testing, delivery and the rest of the wearable remain unpriced.</p>
   ${options.options.map(o=>`<details><summary>${esc(o.name)} <span>+${money(o.subtotal)}</span></summary><p>${esc(o.note)}</p>
   <div class="line fine"><span>Already paid plus listed items</span><b>${money(c.paid+o.subtotal)}</b></div>
   <div class="line fine"><span>Gap to old target before missing costs</span><b>${money(c.headroom-o.subtotal)}</b></div>
   ${o.items.map(x=>`<div class="line fine">${link(x.source,x.name)}<b>${x.qty} × ${x.unit.toLocaleString('en-GB',{style:'currency',currency:o.currency})}</b></div>`).join('')}</details>`).join('')}
   </section><aside class="card">${spend()}<div class="inset"><h3>${money(c.headroom)} to the preferred total after recorded purchases</h3><p>This excludes unrecorded costs. The apparent $98 advantage of controller reuse could disappear with extra interface or testing costs.</p></div></aside>
   <section class="card inset"><div class="line"><h2>What makes up ${bridge.totalKg.toFixed(3)} kg?</h2>${source('mass-bridge.md','Mass audit')}</div>
   <p>The ${bridge.rows} archived entries exceed the 40 kg trial by ${bridge.gapTo40Kg.toFixed(3)} kg. Setting aside four entries for the earlier stage still leaves ${scope.retainedKg.toFixed(3)} kg. The amount actually carried and the cost of fixed supports remain unknown. ${source('climb-scope.md','Climb-only comparison')}</p>
   ${bridge.basis.map(r=>`<div class="line fine"><span>${esc(r.name)}</span><b>${r.kg.toFixed(3)} kg</b></div>`).join('')}</section>
   <aside class="card inset"><div class="eyebrow">Optional parts</div><h2 class="big">${weights.referenceCount} of ${weights.unitCount} have listed weights</h2>
   <p>Only the ${weights.modelMotorPairKg} kg motor pair matches a separate model entry. No owned part has a measured mass on file.</p>${source('mass-evidence.md','Supplier weights')}</aside>
   ${carriedMass()}
   <section class="card inset wide"><div class="line"><h2>Optional inventory</h2>${source('cost-review.md','Purchase review')}</div><p>${esc(c.paidBasis)}</p>
   ${c.inventory.map(x=>`<div class="item"><div class="line">${link(x.source,x.qty+' × '+x.name)}<b>${money(x.paid)}</b></div><p>${esc(x.note)}</p></div>`).join('')}</section>
   <section class="card inset wide"><h2>Future costs</h2><p>Open a line for the missing information. Unknown amounts stay out of estimates.</p>
   ${c.costs.map(x=>`<details><summary>${esc(x.name)} <span>${money(x.estimate)}</span></summary><p>${esc(x.phase)} · ${esc(x.note)}</p></details>`).join('')}</section></div>`;
}
function team(){
  const queue=sorted();
  const department=i=>{
    const role=b.roles[i],work=queue.filter(t=>t.owner===i);
    const task=work.find(t=>['Active','Next'].includes(t.state))
      || b.tasks.find(t=>t.owner===i&&t.state!=='Parked');
    return `<article class="card inset department">
      <div class="department-head">${avatar(i)}<h3>${esc(role.name)}</h3>${task?state(task.state):''}</div>
      ${task?`<button class="department-task" data-id="${task.id}">${esc(task.title)} ${icon('right')}</button>
      <p>${esc(task.state==='Done'?task.finding:task.next||task.finding)}</p>`:`<p>${esc(role.brief)}</p>`}
      <div class="department-links"><button class="link" data-role="${i}">All work (${work.length})</button>
      ${task?.source?source(task.source,'Evidence'):''}</div></article>`;
  };
  return `<div class="line"><h2>Design responsibilities</h2>${source('operating-model.md','How we work')}</div>
    <p>One agent works on one assembly decision per run. These roles show responsibility and past results. Scheduled work stops after three attempts or sooner if blocked.</p>
    <div class="departments">${[4,1,3,5].map(department).join('')}</div>
    <section class="card inset"><h2>Direction and review</h2>
    ${[0,2].map(i=>`<button data-role="${i}" class="role">${avatar(i)}<span><b>${esc(b.roles[i].name)}</b><span class="role-brief">${esc(b.roles[i].brief)}</span></span>${icon('right')}</button>`).join('')}
    </section>`;
}
let releaseMotion;
function render(){
  releaseMotion?.();
  releaseMotion=null;
  page=['#legs','#tracking','#choice','#shoulders','#width','#rims','#joins','#torso'].includes(location.hash)?'Evidence':location.hash==='#carried'?'Budget':['#controls','#vest'].includes(location.hash)?'Fit':pages.find(p=>p.toLowerCase()===location.hash.slice(1))||'Overview';
  $('nav').innerHTML=pages.map(p=>`<a href="#${p.toLowerCase()}" ${page===p?'aria-current="page"':''}>${icon(p)}${p}</a>`).join('');
  const title={Overview:'Project overview',Work:'All work',Fit:'Fit and adjustment',Evidence:'Evidence',Budget:'Budget',Team:'Team'};
  document.title='ODM · '+title[page];
  main.innerHTML=`<div class="heading"><div><h1>${title[page]}</h1><div class="sub">${esc(b.mission)} <span>·</span> Updated ${date(b.updated)}</div></div>
    ${page==='Overview'||page==='Work'?button:''}</div>`+({Overview:overview,Work:work,Fit:fit,Evidence:evidence,Budget:budget,Team:team}[page])();
  if(page==='Overview'){
    mountTurnPreview();
    mountChestSpace();
    drawRoutes();
    mountEqual();
    mountReturn();
    mountStop();
    guidedView.mount($('.guided-panel'),data);
    const sizing=location.hash==='#sizing',panels=location.hash==='#panels';
    if(location.hash==='#packsize'){
      packView.mount($('#packsize'),data);
      requestAnimationFrame(()=>$('#packsize')?.scrollIntoView({block:'start'}));
    }
    if(location.hash==='#beltfront'){
      frontView.mount($('#beltfront'),data);
      requestAnimationFrame(()=>$('#beltfront')?.scrollIntoView({block:'start'}));
    }
    if(location.hash==='#chestjoin'){
      const options=main.querySelectorAll('[data-join-case]');
      for(const button of options)button.onclick=()=>{
        for(const choice of options)choice.setAttribute('aria-pressed',choice===button);
        $('#chestjoin .join-result').innerHTML=joinResult(button.dataset.joinCase);
      };
      requestAnimationFrame(()=>$('#chestjoin')?.scrollIntoView({block:'start'}));
    }
    if(location.hash==='#sharing'){
      const options=main.querySelectorAll('[data-share]');
      for(const button of options)button.onclick=()=>{
        for(const choice of options)choice.setAttribute('aria-pressed',choice===button);
        $('#sharing .share-counts').innerHTML=shareResult(button.dataset.share);
      };
      requestAnimationFrame(()=>$('#sharing')?.scrollIntoView({block:'start'}));
    }
    if(location.hash==='#sizes'){
      const options=main.querySelectorAll('[data-size-case]');
      for(const button of options)button.onclick=()=>{
        for(const choice of options)choice.setAttribute('aria-pressed',choice===button);
        $('#sizes .size-counts').innerHTML=sizeResult(button.dataset.sizeCase);
      };
      requestAnimationFrame(()=>$('#sizes')?.scrollIntoView({block:'start'}));
    }
    if(location.hash==='#range'){
      const buttons=main.querySelectorAll('#range [data-grid]');
      for(const button of buttons)button.onclick=()=>{
        for(const other of buttons)other.setAttribute('aria-pressed',other===button);
        $('#range .survey-chart').innerHTML=surveyChart(button.dataset.grid);
      };
      requestAnimationFrame(()=>$('#range')?.scrollIntoView({block:'start'}));
    }
    const belt=location.hash==='#belt';
    const releaseRig=rigView.mount($('#rig-view'),data,sizing,panels,belt);
    if(location.hash==='#thighs'){
      const study=$('.thigh-study');
      study.open=true;
      requestAnimationFrame(()=>study.scrollIntoView({block:'start'}));
    }
    if(belt)requestAnimationFrame(()=>$('#rig-view')?.scrollIntoView({block:'start'}));
    if(sizing||panels)requestAnimationFrame(()=>$(panels?'#panels':'#sizing')?.scrollIntoView({block:'center'}));
    const releaseMap=systemView.mount($('#system-view'),data);
    const releaseClimb=climbPlayer.mount($('#motion'));
    if(['#motion','#rig-view','#turn-view','#chest-space'].includes(location.hash)){
      const target=$(location.hash);
      requestAnimationFrame(()=>target?.scrollIntoView({block:'start'}));
    }
    releaseMotion=()=>{releaseMap();releaseClimb();releaseRig()};
  }
  if(page==='Fit'){
    systemView.measures(main,data['harness-omit']);
    releaseMotion=fitView.mount($('#fit-model'),data);
    if(location.hash==='#vest')requestAnimationFrame(()=>$('#fit-model')?.scrollIntoView());
    mountAdjustment($('#adjustment'),data.adjustment,data['adjustment-shortcuts'].exampleLabels.slice(0,3));
  }
  if(page==='Evidence'){
    torsoView.mount($('#torso'),data);
    joinView.mount($('#joins'),data);
    legChoiceView.mount($('#legs'),data);
    headView.mount($('#tracking'),data);
    settingView.mount($('#choice'),data);
    shoulderView.mount($('#shoulders'),data);
    rimView.mount($('#rims')||$('#width'),data);
    if(['#legs','#tracking','#choice','#shoulders','#torso','#joins','#rims','#width'].includes(location.hash)){
      const section=$(location.hash);
      requestAnimationFrame(()=>section.scrollIntoView({block:'start'}));
    }
    chooseScene=mountClearance($('#clearance'),data.clearance,trialKg,kg=>{
      trialKg=kg;
      $('#mass-view').innerHTML=massView();
    });
  }
  if(location.hash==='#controls')requestAnimationFrame(()=>$('#adjustment')?.scrollIntoView());
  if(page==='Budget'){
    $('#load-person').onchange=e=>$('#load-result').innerHTML=gearLoads(e.target.value);
    const refreshWindow=()=>{
      if($('#window-result'))$('#window-result').innerHTML=driveWindow($('#geared-choice').value,$('#window-share').value);
    };
    if($('#window-share'))$('#window-share').onchange=refreshWindow;
    $('#joint-price').onchange=$('#joint-harness').onchange=$('#room-brake').onchange=()=>{
      const key=$('#joint-price').value,family=$('#joint-harness').value;
      $('#room-choice').hidden=family!=='CUSTOM';
      $('#joint-result').innerHTML=family==='CUSTOM'?harnessRoom(key,$('#room-brake').value):jointResult(key,family);
    };
    $('#geared-choice').onchange=e=>{
      $('#geared-result').innerHTML=gearedResult(e.target.value);
      refreshWindow();
    };
    const stock=$('#basket-choice'),pairs=$('#pair-choice');
    const updateLimits=()=>$('#pair-result').innerHTML=pairLimits(stock.value,pairs.value);
    stock.onchange=()=>{
      $('#basket-result').innerHTML=basketResult(stock.value);
      updateLimits();
    };
    pairs.onchange=updateLimits;
    const filters=main.querySelectorAll('[data-range-case]');
    for(const selected of filters)selected.onclick=()=>{
      for(const entry of filters)entry.setAttribute('aria-pressed',entry===selected);
      const key=selected.dataset.rangeCase;
      $('#range-check tbody').innerHTML=rangeRows(key);
      $('#range-check [aria-live]').textContent=key==='all'?
        'Worst shows the highest rise and lowest contact share separately across all directions.':
        selected.textContent+' shows the more demanding value from two simulation time steps.';
    };
    const approach=$('#approach-check');
    approach.onclick=e=>{
      const button=e.target.closest('[data-approach]');
      if(!button)return;
      approach.innerHTML=approachResult(Number(button.dataset.approach));
      approach.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
    };
    const weights=main.querySelectorAll('[data-gear-trial]');
    for(const choice of weights)choice.onclick=()=>{
      weights.forEach(el=>el.setAttribute('aria-pressed',String(el===choice)));
      $('#gear-trial').innerHTML=gearTrial(Number(choice.dataset.gearTrial));
    };
    const trials=main.querySelectorAll('[data-trial]');
    for(const button of trials)button.onclick=()=>{
      for(const option of trials)option.setAttribute('aria-pressed',option===button);
      $('#trial-check .trial-bars').innerHTML=tractionBars(Number(button.dataset.trial));
      $('#trial-check .trial-outcome').innerHTML=trialHeight(Number(button.dataset.trial));
    };
    balanceView.mount($('#balance-study'),data);
    postureView.mount($('#posture-check'),data);
    dividedView.mount($('#slide-check'),data,true,'slide-ranges');
    dividedView.mount($('#light-check'),data,true,'light-balance');
    dividedView.mount($('#packed-check'),data,true,'packed-results');
    dividedView.mount($('#adjust-check'),data,true,'adjust-results');
    dividedView.mount($('#rear-check'),data,true,'rear-results');
    dividedView.mount($('#front-check'),data,true,'front-recheck');
    dividedView.mount($('#cargo-check'),data,true);
    dividedView.mount($('#divided-check'),data);
  }
  if(location.hash==='#carried')requestAnimationFrame(()=>$('#carried')?.scrollIntoView({block:'start'}));
}
function drawer(title,html){
  modal.innerHTML=`<div class="head"><h2 id="drawerTitle">${title}</h2><button aria-label="Close" data-close>${icon('close')}</button></div>${html}`;
  if(!modal.open)modal.showModal();
  modal.scrollTop=0;
}
function historyPanel(){drawer('Change history',activity(b.history))}
const ownerOptions = selected=>b.roles.map((r,i)=>`<option value="${i}" ${i===+selected?'selected':''}>${esc(r.name)}</option>`).join('');
function edit(id){
  const t = b.tasks.find(t=>t.id===id)||{id:null,title:'',owner:0,state:'Next',finding:'',next:'',ask:'',source:''};
  const options=(keys,selected)=>keys.map(s=>`<option ${s===selected?'selected':''}>${esc(s)}</option>`).join('');
  drawer(id?'Task '+String(id).padStart(2,'0'):'New task',`<form class="inset">
    <label>Task<input name="title" required maxlength="100" value="${esc(t.title)}"></label>
    <div class="pair"><label>Owner<select name="owner">${ownerOptions(t.owner)}</select></label>
    <label>Status<select name="state">${options(data.states,t.state)}</select></label></div>
    <label>Finding or blocker<textarea rows="4" maxlength="1200" name="finding">${esc(t.finding)}</textarea></label>
    <label>Next step or reopening condition<textarea required rows="3" maxlength="800" name="next">${esc(t.next)}</textarea></label>
    <label>Evidence<select name="source"><option value="">No source yet</option>${options(data.sources,t.source)}</select></label>
    <div id="read">${t.source?source(t.source):''}</div>
    <label>Decision needed from you <small>Optional</small><textarea rows="2" maxlength="500" name="ask" placeholder="Only for a decision that needs your input">${esc(t.ask)}</textarea></label>
    <div role="alert"></div><div class="line"><button type="button" data-close>Cancel</button><button class="primary" type="submit">${id?'Save changes':'Create task'}</button></div>
  </form>`);
  const form=modal.querySelector('form');
  form.elements.source.onchange=e=>$('#read').innerHTML=e.target.value?source(e.target.value):'';
  form.onsubmit=async e=>{
    e.preventDefault();
    const task=Object.fromEntries(new FormData(form));
    task.id=t.id;
    task.owner=Number(task.owner);
    const save=form.querySelector('[type=submit]');
    save.disabled=true;
    try{
      const res=await fetch('/api/task',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({revision:data.revision,task})});
      if(!res.ok)throw Error((await res.json()).error||'Save refused. Refresh the page.');
      modal.close();
      if(page==='Work'){filter='All';owner='All'}
      await loadBoard();
      toast('Task saved');
    }catch(err){form.querySelector('[role=alert]').textContent=err.message;save.disabled=false}
  };
}
function toast(text){
  $('#toast').textContent=text; $('#toast').hidden=false;
  clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').hidden=true,3000);
}
$('#log').innerHTML=icon('history')+' History';
$('#log').onclick=()=>{if(b)historyPanel()};
document.addEventListener('change',e=>{
  if(e.target.id==='motion-weight')$('#motion-comparison').innerHTML=motionRows(Number(e.target.value));
  if(['row-pack','row-mass'].includes(e.target.id))
    $('#row-result').innerHTML=rowResult($('#row-pack').value,$('#row-mass').value);
  if(['stance-pack','stance-mass'].includes(e.target.id))
    $('#stance-result').innerHTML=stanceResult($('#stance-pack').value,$('#stance-mass').value);
  if(['heel-kg','heel-shape','heel-pack'].includes(e.target.id))
    $('#heel-result').innerHTML=heelComparison(Number($('#heel-kg').value),$('#heel-shape').value,$('#heel-pack')?.value);
  if(e.target.id==='route-probe')$('#route-gap-result').innerHTML=routeGapResult(Number(e.target.value));
  if(['point-height','point-probe'].includes(e.target.id))
    $('#point-result').innerHTML=locationResult(Number($('#point-height').value),$('#point-probe').value);
  if(['bend-height','bend-option'].includes(e.target.id)){
    $('#bend-result').innerHTML=bendResult(Number($('#bend-option').value),Number($('#bend-height').value));
  }
  if(e.target.id==='waist-option')$('#waist-result').innerHTML=waistDrawing(Number(e.target.value));
  if(e.target.id==='shoulder-start')$('#shoulder-result').innerHTML=shoulderResult(e.target.value);
  if(e.target.id==='reach-kg')$('#reach-result').innerHTML=reachResult(e.target.value);
  if(['gap-person','gap-probe'].includes(e.target.id))
    $('#gap-result').innerHTML=clearanceResult($('#gap-person').value,Number($('#gap-probe').value));
  if(['slip-mass','slip-mu'].includes(e.target.id))$('#slip-result').innerHTML=slipResult($('#slip-mass').value,$('#slip-mu').value);
  if(['transfer-mass','transfer-shape'].includes(e.target.id))$('#transfer-bars').innerHTML=transferResult($('#transfer-mass').value,$('#transfer-shape').value);
  if(e.target.id==='floor-kg')$('#floor-bars').innerHTML=startGaps(e.target.value);
  if(e.target.id==='chest-turn-choice')$('#chest-turn-result').innerHTML=turnResult(e.target.value);
  if(e.target.id==='chest-entry-choice')$('#chest-entry-result').innerHTML=chestEntryResult(Number(e.target.value));
  if(e.target.id==='panel-chest-mesh')$('#panel-chest-result').innerHTML=chestResult(e.target.value);
  if(e.target.id==='ends-drawing')$('#ends-result').innerHTML=panelEndResult(e.target.value);
  if(e.target.id==='entry-layout')$('#entry-result').innerHTML=entryResult(e.target.value);
  if(e.target.id==='lift-metric')$('#lift-bars').innerHTML=climbLengthBars(e.target.value);
  if(e.target.id==='panel-metric')$('#panel-bars').innerHTML=panelBars(e.target.value);
  if(e.target.id==='span-error')$('#span-results').innerHTML=spanResults(Number(e.target.value));
  if(e.target.id==='lower-split')$('#lower-results').innerHTML=lowerResults(e.target.value);
  if(['fixed-person','fixed-load','frame-pose'].includes(e.target.id))
    $('#frame-result').innerHTML=frameFit($('#fixed-person').value,$('#fixed-load').value,$('#frame-pose').value);
  if(['fixed-person','fixed-load'].includes(e.target.id))
    $('#fixed-result').innerHTML=fixedRise($('#fixed-person').value,$('#fixed-load').value);
  if(['depth-person','depth-load'].includes(e.target.id))
    $('#depth-result').innerHTML=depthResult($('#depth-person').value,$('#depth-load').value);
  if(e.target.id==='shift-person')$('#shift-result').innerHTML=shiftTable(Number(e.target.value));
  if(['roll-person','roll-mode'].includes(e.target.id))
    $('#roll-result').innerHTML=rollResult(Number($('#roll-person').value),$('#roll-mode').value);
  if(e.target.id==='turn-case')$('#turn-result').innerHTML=turnChart(e.target.value);
  if(['turn-case','split-case'].includes(e.target.id))
    $('#moment-result').innerHTML=momentResult($('#turn-case').value,$('#split-case').value);
  if(e.target.matches('[data-frame],[data-rope]'))
    $('#screen-result').innerHTML=screenResult($('[data-frame]').checked,$('[data-rope]').checked);
});
document.addEventListener('click',e=>{
  const btn=e.target.closest('button');
  if(!btn)return;
  const d=btn.dataset;
  if('moment' in d){updateSequence(Number(d.moment));return}
  if(d.kg){
    trialKg=Number(d.kg);
    chooseScene(trialKg);
    $('#mass-view').innerHTML=massView();
    $('#mass-view [aria-pressed="true"]').focus({preventScroll:true});
  }
  if('close'in d)modal.close();
  if('new'in d)edit(null);
  if(d.id)edit(+d.id);
  if('log'in d)historyPanel();
  if('asks'in d)drawer('Your decisions',b.tasks.filter(t=>t.ask).map(t=>`<button class="role" data-id="${t.id}"><div><b>${esc(t.title)}</b><p>${esc(t.ask)}</p></div>${icon('right')}</button>`).join(''));
  if(d.filter){filter=d.filter;render()}
  if(d.split){split=d.split;render()}
  if('role'in d){owner=d.role;filter='All';location.hash='work'}
});
main.addEventListener('input',e=>{
  if(['sequence-index','sequence-mass'].includes(e.target.id)){
    const slider=$('#sequence-index');
    updateSequence(e.target.id==='sequence-mass'&&slider.value===slider.max?-1:slider.valueAsNumber);
  }
  if(['timed-index','timed-mass'].includes(e.target.id)){
    const slider=$('#timed-index'),time=(slider.valueAsNumber*.025).toFixed(3);
    $('#timed-result').innerHTML=timedResult($('#timed-mass').value,slider.valueAsNumber);
    $('#timed-time').textContent=time+' s';
    slider.setAttribute('aria-valuetext',time+' seconds');
  }
  if(e.target.id!=='pose-angle')return;
  const angle=e.target.valueAsNumber;
  for(const el of main.querySelectorAll('[data-diagram]')){
    el.innerHTML=drawPosture(data.posture.plot,el.dataset.diagram,angle);
  }
  $('.pose-turn output').textContent=angle+'°';
});
main.onchange=e=>{if(e.target.id==='owner'){owner=e.target.value;render()}};
window.onhashchange=()=>{modal.close();if(page==='Work'){filter='All';owner='All'}if(b)render();window.scrollTo(0,0)};
async function loadBoard(){
  const response=await fetch('/api/board');
  if(!response.ok)throw Error('Unable to load the project files.');
  const fresh=await response.json();
  if(data && !modal.open && JSON.stringify(data)===JSON.stringify(fresh))return;
  data=fresh; b=data.board; c=data.budget; f=data.fit;
  render();
}
function offline(){main.innerHTML='<h2>Project unavailable</h2><p>Reopen Open ODM.cmd and check the files in project/.</p><a href="/">Retry</a>'}
loadBoard().catch(offline);
window.addEventListener('focus',()=>{if(b&&!modal.open)loadBoard().catch(()=>toast('Offline. Showing the last loaded board.'))});
