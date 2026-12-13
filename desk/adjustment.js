/* Synthetic labels only. No measurements or user responses are recorded. */
function mountAdjustment(container,report,shortcuts){
  const grid=report.comparisons.find(g=>g.levels===9);
  const letters='ABCDEFGHI';
  const code=([x,y])=>letters[x]+(y+1);
  const modes=[
    {title:'Separate',covered:report.n,labels:null,
      detail:'One letter for waist and one number for back length. All 54 observed pairs are available by construction.'},
    {title:'Linked',covered:grid.linked,labels:grid.linked_path,
      detail:'One selector with 17 stops. Neither label can go backwards as the other increases. This is the best such path for this sample.'},
    {title:'Presets',covered:grid.preset_n,labels:grid.presets,
      detail:'One selector with the 17 most frequent pairs. The two labels can change in any order.'}
  ];
  let mode=0, target='D5', x=0,y=0,stop=0;
  const keys=[];
  const number=n=>n.toLocaleString('en-US');
  container.innerHTML=`<div class="line"><h2>One control or two?</h2>
    <div class="sheet-links">${source('adjustment.md','Method')} ${link('/adjustment-sheet.svg','A4 paper trial')}</div></div>
    <p>Choose a square, then try to reach its letter and number. Darker squares group more survey records. The outline shows what the selected controls can reach.</p>
    <div class="try-grid"><div class="map"><div class="pair-grid" aria-label="Waist and back labels"></div>
      <div class="fine">Waist → &nbsp; · &nbsp; Back length ↑</div></div>
      <div class="prototype"><div class="filters">${modes.map((m,i)=>`<button data-mode="${i}">${m.title}</button>`).join('')}</div>
      <div class="readout"><div><small>Target</small><strong id="goal"></strong></div><div><small>Selected</small><strong id="actual"></strong></div><button class="link" id="restart">Reset</button></div>
      <div id="quick"></div><div id="axes"></div><div id="response" role="status"></div>
      <div id="pair-summary"></div></div></div>
    <p class="fine">The square counts represent measurement labels, not wearable fit. No physical tolerances have been established.</p>`;
  const el=s=>container.querySelector(s);
  const lattice=el('.pair-grid');
  const axisLabel=text=>{
    const label=document.createElement('span'); label.textContent=text;lattice.append(label);
  };
  for(let b=8;b>=0;b--){
    axisLabel(b+1);
    grid.counts[b].forEach((n,a)=>{
      const pair=code([a,b]), cell=document.createElement('button');
      cell.textContent=n||'';
      cell.title=pair+' · '+n+' records';
      cell.setAttribute('aria-label',cell.title);
      cell.dataset.density=[0,5,35,100,250].filter(k=>n>k).length;
      cell.disabled=!n;
      cell.onclick=()=>{target=pair;draw()};
      keys.push({cell,pair,n});
      lattice.append(cell);
    });
  }
  axisLabel('');for(const letter of letters)axisLabel(letter);
  const range=(name,max,value)=>`<label>${name}<input type="range" min="0" max="${max}" value="${value}"></label>`;
  function draw(){
    const m=modes[mode], list=m.labels?.map(code);
    const pair=code(m.labels?m.labels[stop]:[x,y]);
    const reachable=!list||list.includes(target);
    for(const key of keys){
      key.cell.classList.toggle('possible',!list||list.includes(key.pair));
      key.cell.classList.toggle('selected',key.pair===pair);
      key.cell.setAttribute('aria-pressed',String(key.pair===target));
    }
    el('#goal').textContent=target;
    el('#actual').textContent=pair;
    el('#quick').querySelectorAll('button').forEach(btn=>btn.setAttribute('aria-pressed',btn.textContent===pair));
    const n=keys.find(k=>k.pair===target).n;
    el('#response').textContent=`${n} records · ${!reachable?'Target unavailable in this layout':pair===target?'Exact label match':'Target available' }`;
    el('#response').className=!reachable?'unavailable':pair===target?'matched':'';
    el('#pair-summary').innerHTML=`<b>${number(m.covered)} of ${number(report.n)} records represented</b><p class="fine">${m.detail}</p>`;
    el('#axes').querySelectorAll('input').forEach((slider,i)=>{
      slider.setAttribute('aria-valuetext',m.labels?pair:i?String(y+1):letters[x]);
    });
  }
  function setup(){
    const m=modes[mode];x=0;y=0;stop=0;
    el('#quick').innerHTML=m.labels?'':`<span>Quick pairs</span>${shortcuts.map(pair=>`<button>${pair}</button>`).join('')}`;
    el('#quick').querySelectorAll('button').forEach(btn=>btn.onclick=()=>{
      x=letters.indexOf(btn.textContent[0]);y=Number(btn.textContent[1])-1;
      el('#axes').querySelectorAll('input').forEach((slider,i)=>{slider.value=i?y:x});
      draw();
    });
    container.querySelectorAll('[data-mode]').forEach(btn=>btn.setAttribute('aria-pressed',String(+btn.dataset.mode===mode)));
    el('#axes').innerHTML=m.labels?range('Pair selector',m.labels.length-1,0):range('Waist',8,0)+range('Back length',8,0);
    el('#axes').querySelectorAll('input').forEach((slider,i)=>{
      slider.oninput=()=>{if(m.labels)stop=+slider.value;else if(i)y=+slider.value;else x=+slider.value;draw()};
    });
    draw();
  }
  el('#restart').onclick=setup;
  container.querySelectorAll('[data-mode]').forEach(btn=>btn.onclick=()=>{mode=+btn.dataset.mode;setup()});
  setup();
}
