// Overview and Fit use the same aggregate chart data.
const systemView=(()=>{
  let saved=null;
  const number=n=>n.toLocaleString('en-GB');
  const views=[['Front',Math.PI],['Side',Math.PI/2],['Back',0]];
  function sizing(study,sizes,chart,omit){
    const d=chart.summary;
    const metrics=[['waistcircumference','Waist'],['thighcircumference','Thigh'],
      ['waistbacklength','Back length'],['chestdepth','Chest depth']];
    const modes=[['mass','Mass'],['basic','Height + mass'],['remaining','All other fields']];
    const smaller=sizes.profiles.find(p=>p.id==='smaller-thigh');
    const larger=sizes.profiles.find(p=>p.id==='larger-thigh');
    return `<section class="card wide inset harness-study">
      <div class="eyebrow">Full-body sizing · ${number(d.n)} survey records</div>
      <h2>Which measurements can we skip?</h2>
      <p>For a first size estimate, mass alone changed ${d.min_changed}–${d.max_changed} labels compared with a published height and mass chart. In the same middle size, the central 80% of recorded waists still spanned ${chart.files.FEMALE.regions.M.span_mm.waistcircumference/10}–${chart.files.MALE.regions.M.span_mm.waistcircumference/10} cm across the two survey groups.</p>
      <div class="measure-panel">
        <div class="measure-top"><b>How far off were the estimates?</b>
        <label>Inputs <select id="measure-mode">${modes.map(([id,label])=>`<option value="${id}" ${id==='basic'?'selected':''}>${label}</option>`).join('')}</select></label></div>
        <div id="measure-results" aria-live="polite">${metrics.map(([key,label])=>`<div class="measure-row"><span>${label}</span><meter data-key="${key}" aria-label="${label} error in centimetres" min="0" max="10" value="${omit.results[key].basic.overall.p90/10}"></meter><b>${(omit.results[key].basic.overall.p90/10).toFixed(1)} cm</b></div>`).join('')}</div>
        <small>About one in ten estimates missed by more than the amount shown. “All other fields” uses height, mass and the other three measurements. These errors say nothing about acceptable fit.</small>
      </div>
      <div class="motion-links">${source('harness-chart.md','Chart and calculations')}${source('harness-measurements.md','Manufacturer guides')}${source('harness-design-sources.md','Design files and licences')}</div>
    </section>
    <section class="card wide inset harness-study">
      <div class="eyebrow">Design choice · Putting it on</div>
      <h2>Keep the waist, thighs and back separate</h2>
      <p>Two groups had the same median height of ${number(smaller.stature)} mm and similar waist sizes. Their median thigh measurements differed by ${larger.thigh-smaller.thigh} mm. We selected these groups to show the contrast.</p>
      <p>Even the best lookup by height matched all three size labels in only ${number(sizes.controls.height_lookup_exact_n)} of ${number(sizes.sample_n)} records. These are survey labels. Actual adjustment ranges are still unknown.</p>
      <div class="motion-links">${source('body-sizes.md','Adjustment options')}${source('harness-shoulders.md','Shoulder movement')}${source('harness-motion-sources.md','Pressure and slip')}</div>
    </section>
    <section class="card wide inset harness-study">
      <div class="eyebrow">Full-body harnesses · height only</div>
      <h2>How many heights fall outside the chart?</h2>
      <p>We checked ${number(study.sample_n)} survey records in the ${study.mass_kg.join('–')} kg range. Each column shows the fewest people excluded when we compare every choice of that many sizes within one family.</p>
      <table><thead><tr><th>Published chart</th><th>1 size</th><th>2 sizes</th><th>3 sizes</th></tr></thead>
        <tbody>${Object.entries(study.charts).map(([id,c])=>`<tr><th>${id==='avao'?'Petzl AVAO / ASTRO EU':'Singing Rock EXPERT 3D STANDARD'}</th>
          ${[1,2,3].map(k=>`<td>${number(c.best[k].excluded_n)}</td>`).join('')}</tr>`).join('')}</tbody></table>
      <p><b>Inside a height range still means fit is unknown.</b> Waist and thigh measurements may be taken at different points. Adjustability, reach and comfort under movement remain unverified.</p>
      <div class="motion-links">${source('harness-height.md','Sizes and assumptions')}${source('full-body-catalogue.md','Manufacturer evidence')}</div>
    </section>`;
  }
  function measures(root,omit){
    const input=root.querySelector('#measure-mode');
    input.onchange=()=>{
      root.querySelectorAll('.measure-row').forEach(row=>{
        const meter=row.querySelector('meter'),value=omit.results[meter.dataset.key][input.value].overall.p90/10;
        meter.value=value;
        row.querySelector('b').textContent=value.toFixed(1)+' cm';
      });
    };
  }
  function mount(root,data){
    const study=data['harness-height'],board=data.board,motion=data['body-motion'];
    const profiles=data['body-sizes'].profiles,panels=data['body-panels'];
    const heavy=data['body-balance'].rows.find(r=>r.kg===120&&r.sign===1);
    const find=q=>root.querySelector(q);
    const least=Math.min(...Object.values(study.charts).map(c=>c.best[3].excluded_n));
    const sections=[
      ['Body support','Sizing open',`Even the broadest three-size height chart we checked excludes ${number(least)} of ${number(study.sample_n)} survey records. A height match alone cannot confirm fit.`,'#fit','Compare sizes'],
      ['Climb and balance','120 kg unresolved',`A disturbance tilted the original 110 and 120 kg models. Changing the mass split and rebalancing prevented those tilt faults. At 120 kg one contact carried only ${(100*heavy.changed.support.minimum_share).toFixed(2)}% of the wall reaction at its lowest point. Our simulation check requires 10%.`,'/docs/body-balance.md','Compare the two simulations'],
      ['Protection and recovery','Unassessed','No independent assessment covers a loss of support, interruption, descent or recovery. A simulated hold cannot resolve these questions.','/docs/system-scope.md','Review scope'],
      ['Site and equipment','Cost unknown','The study assumes a prepared site. We have estimates for moving equipment, but the actual weight worn by the person and the full cost remain unknown.','#budget','Review budget']
    ];
    root.innerHTML=`<div class="system-stage">
      <div class="sv-tools"><div class="fv-group">${views.map(([label],i)=>`<button data-view="${i}">${label}</button>`).join('')}</div>
      <button class="sv-reset">Reset view</button></div>
      <canvas tabindex="0" aria-label="Schematic full-body mannequin. Drag or use left and right arrows to rotate."></canvas>
      <div class="sv-controls">
        <div><button class="sv-play">Play</button><input type="range" min="0" max="${motion.frames-1}" value="40" aria-label="Movement frame"><output></output></div>
        <small>Drag to rotate · Posed model · No forces</small>
      </div>
      <div class="sv-readout" aria-label="Thigh band check"></div></div>
      <div class="sv-info">
        <div class="eyebrow">Full-body design · Movement study</div>
        <h2>What moves when a leg lifts?</h2>
        <p>Watch the orange chest band and green thigh bands move around the pelvis as the knee lifts.</p>
        <div class="sv-options">
          <label>Layout<select class="sv-layout">${['free','fixed','half','linked','fit'].map(id=>`<option value="${id}">${bodyMotion.layouts[id]}</option>`).join('')}</select></label>
          <label>Body proportions<select class="sv-profile">${profiles.map((p,i)=>`<option value="${i}">${esc(p.label)}</option>`).join('')}</select></label>
        </div>
        <div class="sv-step"><b>Knee motion</b><div class="fv-group">
          <button data-step="-10">Inward</button><button data-step="0">Straight</button><button data-step="10">Outward</button>
        </div></div>
        <p class="sv-result" aria-live="polite"></p>
        <div class="sv-states">${sections.map(([title,status,copy,href,label])=>`<details><summary>${title}<span>${status}</span></summary>
          <p>${copy}</p><a class="link" href="${href}" ${href.startsWith('/')?'target="_blank" rel="noopener"':''}>${label} →</a></details>`).join('')}</div>
        <div class="motion-links">${source('body-motion.md','Layout study')}${source('body-lateral.md','Recorded climbs')}${source('system-scope.md','Whole project')}</div>
      </div>`;
    const canvas=find('canvas'),ctx=canvas.getContext('2d'),slider=find('input'),play=find('.sv-play');
    const layout=find('.sv-layout'),profile=find('.sv-profile');
    const start=2.26;
    let yaw=saved?.yaw??start,drag=null,frame=0,playing=false,started=0,disposed=false,spread=saved?.spread??0;
    if(saved){slider.value=saved.pose;profile.value=saved.profile;layout.value=saved.layout}
    function explain(){
      find('.sv-step').hidden=layout.value!=='free';
      find('.sv-readout').hidden=layout.value!=='free';
      root.querySelectorAll('[data-step]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.step===spread));
      const counts=panels.straight[layout.value];
      const meaning={free:'Each band follows its body part. This leaves a gap at the pelvis.',
        fixed:'All bands stay with the pelvis. Watch the raised thigh move out of its band.',
        half:'Each moving band turns half as far as the body part.',
        linked:'Each band follows a fixed fraction of the bend, chosen in one pose.',
        fit:'The software repositions every band for each pose.'};
      const variant=data['body-step'].variants.find(v=>v.degrees===spread);
      find('.sv-result').textContent=layout.value==='free'?
        `The bands follow each leg, but their connection to the pelvis is unresolved. The two thigh bands touched or crossed in ${variant.counts.bands} of ${variant.samples} poses across all seven builds.`:
        meaning[layout.value]+' A band cut through its own body part in '+counts.any+' of '+counts.samples+' checks across all builds. Other overlaps remain.';
    }
    root.querySelectorAll('[data-step]').forEach(b=>b.onclick=()=>{spread=+b.dataset.step;explain();paint()});
    function pause(){playing=false;play.textContent='Play'}
    play.onclick=()=>{
      if(playing)pause();
      else{
        if(+slider.value===+slider.max)slider.value=0;
        playing=true;play.textContent='Pause';started=performance.now()-slider.value*85;
      }
      paint();
    };
    slider.oninput=()=>{pause();paint()};
    layout.onchange=()=>{explain();paint()};
    profile.onchange=paint;
    explain();
    function paint(){
      if(frame||disposed)return;
      frame=requestAnimationFrame(now=>{
        frame=0;
        if(playing){
          slider.value=Math.round((now-started)/85);
          if(+slider.value>=+slider.max)pause();
        }
        const pose=bodyMotion.pose(motion.plan,+slider.value);
        const size=bodyMotion.proportions(profiles[+profile.value],profiles[0]);
        const parts=layout.value==='free'?bodyMotion.step(pose,size,spread):
          bodyMotion.scene(pose,size,bodyMotion.evaluate(pose,size,layout.value,motion.ratios),'straight');
        if(layout.value==='free'){
          const variant=data['body-step'].variants.find(v=>v.degrees===spread);
          const flags=variant.rows.find(r=>r.profile===profiles[+profile.value].id).flags[+slider.value];
          const contact=k=>flags[data['body-step'].types.indexOf(k)]==='1';
          const label=contact('opposite')?'Band meets opposite thigh':contact('bands')?'Thigh bands meet':'No contact between bands';
          const note=find('.sv-readout');
          if(note.textContent!==label)note.textContent=label;
          note.classList.toggle('hit',contact('opposite')||contact('bands'));
        }
        find('output').textContent=pose.label;
        slider.setAttribute('aria-valuetext',pose.label+', frame '+slider.value);
        const dpi=drag||playing?1:Math.min(2,Math.max(1.5,devicePixelRatio));
        const w=Math.round(canvas.clientWidth*dpi),h=Math.round(canvas.clientHeight*dpi);
        if(!w||!h)return;
        if(canvas.width!==w)canvas.width=w;
        if(canvas.height!==h)canvas.height=h;
        ctx.putImageData(new ImageData(fitRender.draw(parts,w,h,yaw,.045),w,h),0,0);
        root.querySelectorAll('[data-view]').forEach((b,i)=>b.setAttribute('aria-pressed',Math.cos(yaw-views[i][1])>.99999));
        if(playing)paint();
      });
    }
    root.querySelectorAll('[data-view]').forEach((b,i)=>b.onclick=()=>{yaw=views[i][1];paint()});
    find('.sv-reset').onclick=()=>{yaw=start;paint()};
    canvas.onkeydown=e=>{
      if(e.key!=='ArrowLeft'&&e.key!=='ArrowRight')return;
      e.preventDefault();yaw+=e.key==='ArrowLeft'?-.2:.2;paint();
    };
    canvas.onpointerdown=e=>{
      if(!e.isPrimary||e.button!==0)return;
      canvas.setPointerCapture(e.pointerId);drag=e;
    };
    canvas.onpointermove=e=>{
      if(drag?.pointerId!==e.pointerId)return;
      yaw+=(e.clientX-drag.clientX)*.015;drag=e;paint();
    };
    canvas.onlostpointercapture=()=>{drag=null;paint()};
    const observer=new ResizeObserver(paint);
    observer.observe(canvas);paint();
    return ()=>{
      saved={yaw,pose:slider.value,profile:profile.value,layout:layout.value,spread};
      disposed=true;observer.disconnect();cancelAnimationFrame(frame);
    };
  }
  return {mount,sizing,measures};
})();
