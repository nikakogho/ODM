// Overview and Fit use the same aggregate chart data.
const systemView=(()=>{
  const number=n=>n.toLocaleString('en-GB');
  const views=[['Front',Math.PI],['Side',Math.PI/2],['Back',0]];
  function sizing(study,sizes){
    const smaller=sizes.profiles.find(p=>p.id==='smaller-thigh');
    const larger=sizes.profiles.find(p=>p.id==='larger-thigh');
    return `<section class="card wide inset harness-study">
      <div class="eyebrow">Design choice · Putting it on</div>
      <h2>Adjust the waist, thighs and back separately</h2>
      <p>Two groups had the same median height of ${number(smaller.stature)} mm and similar waist sizes. Their median thigh measurements differed by ${larger.thigh-smaller.thigh} mm. We selected these groups to show the contrast.</p>
      <p>Even the best lookup by height matched all three size labels in only ${number(sizes.controls.height_lookup_exact_n)} of ${number(sizes.sample_n)} records. These are survey labels. Actual adjustment ranges are still unknown.</p>
      ${source('body-sizes.md','Compare adjustment options')}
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
  function mount(root,study,board){
    const find=q=>root.querySelector(q);
    const least=Math.min(...Object.values(study.charts).map(c=>c.best[3].excluded_n));
    const sections=[
      ['Body support','Sizing open',`Even the broadest three-size height chart we checked excludes ${number(least)} of ${number(study.sample_n)} survey records. A height match alone cannot confirm fit.`,'#fit','Compare sizes'],
      ['Climb and balance','Tilt observed','Seven prepared climbs worked in simulation. When balance changed, the 110 and 120 kg cases tilted. The model assumed an already attached, supported start.','#evidence','Review the failures'],
      ['Protection and recovery','Unassessed','No independent assessment covers a loss of support, interruption, descent or recovery. A simulated hold cannot resolve these questions.','/docs/system-scope.md','Review scope'],
      ['Site and equipment','Cost unknown','The study assumes a prepared site. We have estimates for moving equipment, but the actual weight worn by the person and the full cost remain unknown.','#budget','Review budget']
    ];
    root.innerHTML=`<div class="system-stage">
      <div class="sv-tools"><div class="fv-group">${views.map(([label],i)=>`<button data-view="${i}">${label}</button>`).join('')}</div>
      <button class="sv-reset">Reset view</button></div>
      <canvas tabindex="0" aria-label="Schematic full-body mannequin. Drag or use left and right arrows to rotate."></canvas>
      <div class="sv-key"><span>Upper body</span><span>Pelvis &amp; thighs</span></div>
      <div class="sv-caption">Drag to rotate · Illustration only</div></div>
      <div class="sv-info">
        <div class="eyebrow">Full system · Research stage</div>
        <h2>Full-body climbing assistance</h2>
        <p>${esc(board.brief)}</p>
        <div class="sv-states">${sections.map(([title,status,copy,href,label],i)=>`<details ${i===0?'open':''}><summary>${title}<span>${status}</span></summary>
          <p>${copy}</p><a class="link" href="${href}" ${href.startsWith('/')?'target="_blank" rel="noopener"':''}>${label} →</a></details>`).join('')}</div>
        <div class="motion-links">${source('system-scope.md','Whole project')}${source('full-body-evidence.md','Earlier simulations')}</div>
      </div>`;
    const canvas=find('canvas'),ctx=canvas.getContext('2d'),parts=bodyMap.scene();
    const start=Math.PI-.38;
    let yaw=start,drag=null,frame=0;
    function paint(){
      if(frame)return;
      frame=requestAnimationFrame(()=>{
        frame=0;
        const dpi=drag?1:Math.min(2,Math.max(1.5,devicePixelRatio));
        const w=Math.round(canvas.clientWidth*dpi),h=Math.round(canvas.clientHeight*dpi);
        if(!w||!h)return;
        if(canvas.width!==w)canvas.width=w;
        if(canvas.height!==h)canvas.height=h;
        ctx.putImageData(new ImageData(fitRender.draw(parts,w,h,yaw,.045),w,h),0,0);
        root.querySelectorAll('[data-view]').forEach((b,i)=>b.setAttribute('aria-pressed',Math.cos(yaw-views[i][1])>.99999));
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
    return ()=>{observer.disconnect();cancelAnimationFrame(frame)};
  }
  return {mount,sizing};
})();
