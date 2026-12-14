// Compare virtual band positions in the same section, then show the paired survey results.
const legChoiceView=(()=>{
  const options=[['closer','Closer stance'],['baseline','Original stance'],['wider','Wider stance'],
    ['round','Round thighs'],['narrow','Narrow thighs']];
  function panel(data,source){
    const report=data['thigh-choice'],survey=report.survey;
    return `<section id="legs" class="card inset wide comparison-card">
      <div class="line"><h2>When does lowering the thigh bands help?</h2>${source('hip-origin.md','Study')}</div>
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
