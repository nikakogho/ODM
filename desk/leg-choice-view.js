// Compare virtual band positions in the same section, then show the paired survey results.
const legChoiceView=(()=>{
  const options=[['closer','Closer stance'],['baseline','Original stance'],['wider','Wider stance'],
    ['round','Round thighs'],['narrow','Narrow thighs']];
  function panel(data,source){
    const report=data['thigh-choice'],survey=report.survey;
    return `<section id="legs" class="card inset wide comparison-card">
      <div class="line"><h2>What a left turn revealed</h2>${source('turn-check.md','Turn study')}</div>
      <p>We lowered the bands on ${data['turn-check']['28'].n} models where the bands crossed while standing. During a turn, fewer models had problems overall. The right hip panel started crossing the thigh on some models that already had another problem.</p>
      <div class="filters" role="group" aria-label="Surface detail">
        <button type="button" data-turn-grid="28" aria-pressed="true">Original mesh</button>
        <button type="button" data-turn-grid="56" aria-pressed="false">Finer mesh</button>
      </div>
      <div class="turn-results" aria-live="polite"></div>
      <p class="mass-note warn">The model’s own thighs overlapped in all 228 drawings at that moment. We kept those cases separate in the wider replay.</p>
      <p>In the ${data['step-replay'].leftTurns.full.bothApart.toLocaleString('en-GB')} turn drawings where the thighs stayed apart on both grids, the larger change cleared ${data['step-replay'].leftTurns.full.harnessClearedBoth} harness flags on both. The smaller change cleared ${data['step-replay'].leftTurns.small.harnessClearedBoth}. The smaller change also added a hip panel fold in a drawing where the grids disagreed about the thigh overlap. ${source('step-replay.md','Full comparison')}</p>
      <div class="line"><h3>How the standing adjustment works</h3>${source('hip-origin.md','Standing study')}</div>
      <p>Compare the same model with two band positions. The lines show the inner edges of the bands. Orange means the bands cross each other.</p>
      <div class="filters" role="group" aria-label="Standing example">${options.map(([key,label])=>
        `<button type="button" data-leg-example="${key}" aria-pressed="${key==='closer'}">${label}</button>`).join('')}</div>
      <div class="rim-pair"></div>
      <p class="fine leg-example"></p>
      <h3>Across ${report.n.toLocaleString('en-GB')} virtual builds</h3>
      <div class="leg-totals" aria-live="polite"></div>
      <p class="fine">We switch only if the bands cross, the thighs stay apart and the second position clears both bands. Position changes are simulated. These counts cannot establish physical fit.</p>
      <p>With the original stance and shape, the switch reduced builds with a harness issue from <b>${survey.before} to ${survey.after}</b> across standing and a right step. The affected builds changed when we changed the assumed leg shape or stance.</p>
      <a class="link" href="#thighs">Explore the heavier example</a>
    </section>`;
  }
  function mount(root,data){
    const p=data['rig-profiles'].profiles.find(v=>v.id==='middle');
    const grids=root.querySelectorAll('[data-turn-grid]');
    function showTurn(n){
      const {harness,newHip,smaller}=data['turn-check'][n];
      for(const b of grids)b.setAttribute('aria-pressed',b.dataset.turnGrid===n);
      root.querySelector('.turn-results').innerHTML=`<div class="turn-totals">
        <div><b>${harness.before}</b>Flagged before</div>
        <div><b>${harness.after}</b>Flagged after</div>
        <div><b>${newHip}</b>New hip crossings</div></div>
        <p>A smaller adjustment cleared the standing band crossings too. It cut new hip crossings from <b>${newHip} to ${smaller}</b> in this turn.</p>`;
    }
    for(const b of grids)b.onclick=()=>showTurn(b.dataset.turnGrid);
    showTurn('28');
    const buttons=root.querySelectorAll('[data-leg-example]');
    function update(key){
      const stance=key==='closer'||key==='wider'?key:'standing';
      const ratio=key==='round'?1:key==='narrow'?1.3:1.2;
      const row=data['thigh-choice'].selection[key];
      for(const b of buttons)b.setAttribute('aria-pressed',b.dataset.legExample===key);
      root.querySelector('.rim-pair').innerHTML=[.25,.5].map((drop,i)=>
        `<div><b>${i?'Lower option':'Current position'}</b>${thighView.figure(p,stance,ratio,drop)}</div>`).join('');
      const angle=stance==='standing'?'original angle':stance==='closer'?'2° closer per leg':'2° wider per leg';
      root.querySelector('.leg-example').textContent='Middle example, '+angle+', thigh depth divided by width '+ratio.toFixed(1)+'. Horizontal gaps are magnified twofold.';
      root.querySelector('.leg-totals').innerHTML=[[row.bands,'Bands cross'],[row.bandsOnly,'Bands cross with thighs apart'],
        [row.switches,'Switch to lower option']].map(([n,label])=>`<div><b>${n.toLocaleString('en-GB')}</b>${label}</div>`).join('');
    }
    for(const b of buttons)b.onclick=()=>update(b.dataset.legExample);
    update('closer');
  }
  return {mount,panel};
})();
