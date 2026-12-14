// An independent scene per pose. There is no integration across time.
const rigView=(()=>{
  const model=typeof module==='undefined'?rigModel:require('./rig-model');
  let saved;
  const views=[['Front',Math.PI],['Side',Math.PI/2],['Back',0]];
  const copy={
    separate:'Only the bands are shown. There are no connecting panels to assess.',
    direct:'Each row follows a blend of the two ends.',
    whole:'The mesh tries to keep its standing lengths as the body bends.',
    split:'Two halves move separately. They can open up or overlap.',
    guided:'The inner rows follow the torso. Both ends stay fixed.',
    floating:'The waist ends can move away from their original positions.',
    arc:'Each column follows a curve between the waist and chest bands.',
    wrap:'The back panels curve around the waist earlier in the bend. Both ends stay fixed.'
  };
  function blend(q,t){
    const a=model.standing();
    if(!t)return a;
    if(t===1)return q;
    const interpolate=(p,r)=>model.unit(model.mix(p,r,t));
    for(const key of ['torsoUp','torsoRight'])a[key]=interpolate(a[key],q[key]);
    for(const side of ['left','right']){
      for(const key of Object.keys(a[side]))a[side][key]=interpolate(a[side][key],q[side][key]);
    }
    return a;
  }
  function mount(root,data){
    const profiles=data['rig-profiles'].profiles,poses=data['rig-poses'].poses;
    const pooled=data['rig-comparison'].pooled;
    const options=items=>items.map(({id,label})=>`<option value="${esc(id)}">${esc(label)}</option>`).join('');
    const layouts=Object.entries(rigPanels.layouts).reverse().map(([id,label])=>({id,label}));
    root.innerHTML=`<div class="system-stage">
      <div class="sv-tools"><div class="fv-group">${views.map(([title],i)=>`<button data-camera="${i}">${title}</button>`).join('')}</div>
      <button class="rig-zoom" aria-pressed="false">Zoom in</button></div>
      <canvas tabindex="0" aria-label="Full-body model. Drag sideways or use the arrow keys to turn."></canvas>
      <div class="sv-controls"><div><button class="sv-play">Play</button>
      <input aria-label="Movement from standing to selected pose" type="range" min="0" max="100" value="100"><output></output></div></div>
    </div>
    <div class="sv-info"><div class="eyebrow">Virtual prototype · Full body</div>
      <h2>Where does it bend?</h2>
      <p>Drag to turn the model. Red marks panels that cut through the body or another surface. Play shows an imagined move from standing.</p>
      <div class="sv-options">
        <label>Pose<select id="rig-pose">${options(poses)}</select></label>
        <label>Build <span class="rig-mass"></span><select id="rig-profile">${options(profiles)}</select></label>
        <label>Design<select id="rig-design">${options(layouts)}</select></label>
        <div class="rig-note"></div>
      </div>
      <div class="sv-result" role="status"></div>
      <div class="rig-replay"></div>
      <details><summary>Compare designs <span>${pooled.n} cases</span></summary>
      <p>How often did at least one panel cross the body or fold through itself? Each row covers 13 builds in 16 typical poses. Select a row to see that design.</p>
      <div class="rig-list"><div><b>Design</b><b>Body</b><b>Fold</b></div>${layouts.filter(l=>pooled[l.id]).map(l=>`<button data-choice="${l.id}"><b>${l.label}</b><span>${pooled[l.id].body}</span><span>${pooled[l.id].self}</span></button>`).join('')}</div>
      <p>Split halves also intersect each other in ${pooled.split.other} cases. Moving ends shift in ${pooled.floating.moved}. The open control omits the panels.</p>
      </details>
      <div class="motion-links">${source('rig-comparison.md','Design results')}${source('rig-population.md','All builds')}${source('rig-replay.md','Recorded motion')}${source('rig-adjust.md','Adjustment')}</div>
    </div>`;
    const find=s=>root.querySelector(s),canvas=find('canvas'),ctx=canvas.getContext('2d');
    const design=find('#rig-design'),build=find('#rig-profile'),pose=find('#rig-pose');
    const slider=find('input'),play=find('.sv-play'),zoom=find('.rig-zoom');
    pose.value='right-step';
    let yaw=.73,drag=null,request,playing=false,close=false,begin=0,parts,dirty=true;
    if(saved){
      pose.value=saved.pose;build.value=saved.build;slider.value=saved.slider;
      design.value=saved.design;yaw=saved.yaw;close=saved.close;
      zoom.textContent=close?'Full body':'Zoom in';zoom.setAttribute('aria-pressed',close);
    }
    function calculate(){
      const p=profiles.find(p=>p.id===build.value),q=poses.find(q=>q.id===pose.value);
      const t=Number(slider.value)/100,l=design.value;
      const scene=rigPanels.simulate(p,blend(q,t),l);
      const hits=rigAudit.audit(scene.panels,scene.body);
      const marked=new Set([...hits.body,...hits.self,...hits.other]);
      for(const part of scene.panels)if(marked.has(part.name))part.color='#ee3725';
      parts=rigPanels.view(scene);
      if(close){
        parts=parts.map(part=>({...part,positions:part.positions.map((x,i)=>
          i%3===1?162+2.1*(x-162):x*2.1)}));
      }
      find('output').textContent=t===0?'Standing':t===1?'Full pose':slider.value+'%';
      find('.rig-note').textContent=copy[l];
      find('.rig-mass').textContent='· '+p.massKg.toFixed(1)+' kg';
      const replay=data['rig-replay'];
      const actual=l==='wrap'?data['rig-population'].byProfile[p.id]:(l==='whole'?replay:replay.variants[l])?.overall.sampled;
      find('.rig-replay').textContent=actual?
        'Recorded motion · '+(l==='wrap'?'Selected build':'Middle build only')+'. In '+actual.n+' sampled frames, '+actual.body+' showed a body crossing and '+actual.self+' showed a panel folding through itself.':
        'No recorded frame comparison for this design.';
      const result=find('.sv-result');
      if(playing){result.textContent='Previewing the bend. Pause to inspect this position.';return}
      const errors=[];
      if(hits.body.length)errors.push('body crossing');
      if(hits.self.length)errors.push('fold through itself');
      if(hits.other.length)errors.push('overlapping panels');
      const drift=scene.scores.some(s=>s.drift>1e-7);
      const max=key=>Math.max(...scene.scores.map(s=>s[key])).toFixed(1);
      const where=[...new Set([...marked].map(s=>s.replace(/ [01]$/,'').replace(/^L /,'left ').replace(/^R /,'right ')))];
      const status=errors.length?errors.join(' · '):'No panel crossing detected';
      result.classList.toggle('issue',!!errors.length);
      result.innerHTML=scene.scores.length?`<b>${esc(status[0].toUpperCase()+status.slice(1))}</b>
        ${where.length?`<div>${esc(where.join(', '))}</div>`:''}
        <div>Largest edge changes from standing &nbsp; +${max('elongation')}% / −${max('shortening')}%</div>
        ${drift?'Waist ends moved. ':''}Geometry only. Fit and loads are unverified.`:'No panels in this control. Fit and loads are unverified.';
      root.querySelectorAll('[data-choice]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.choice===l));
    }
    function paint(change=false){
      dirty||=change;
      cancelAnimationFrame(request);
      request=requestAnimationFrame(now=>{
        if(playing){
          slider.value=Math.round(100*Math.min(1,(now-begin)/3000));
          if(slider.value==='100')pause();
          dirty=true;
        }
        if(dirty){calculate();dirty=false}
        const dpi=playing||drag?1:Math.min(2,Math.max(1.5,devicePixelRatio));
        const w=Math.round(canvas.clientWidth*dpi),h=Math.round(canvas.clientHeight*dpi);
        if(!w||!h)return;
        if(canvas.width!==w)canvas.width=w;
        if(canvas.height!==h)canvas.height=h;
        ctx.putImageData(new ImageData(fitRender.draw(parts,w,h,yaw,.035),w,h),0,0);
        root.querySelectorAll('[data-camera]').forEach((b,i)=>b.setAttribute('aria-pressed',Math.cos(yaw-views[i][1])>.99999));
        if(playing)paint();
      });
    }
    function pause(){playing=false;play.textContent='Play'}
    function change(){pause();paint(true)}
    for(const el of [build,design,slider])el.oninput=change;
    pose.onchange=()=>{slider.value=100;change()};
    play.onclick=()=>{
      if(playing)return change();
      if(slider.value==='100')slider.value=0;
      begin=performance.now()-30*Number(slider.value);
      playing=true;play.textContent='Pause';paint();
    };
    zoom.onclick=()=>{
      close=!close;zoom.textContent=close?'Full body':'Zoom in';zoom.setAttribute('aria-pressed',close);paint(true);
    };
    root.querySelectorAll('[data-choice]').forEach(b=>b.onclick=()=>{design.value=b.dataset.choice;change()});
    root.querySelectorAll('[data-camera]').forEach((b,i)=>b.onclick=()=>{yaw=views[i][1];paint()});
    canvas.onkeydown=e=>{
      if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
      e.preventDefault();yaw+=e.key==='ArrowLeft'?.2:-.2;paint();
    };
    canvas.onpointerdown=e=>{
      if(!e.isPrimary||e.button!==0)return;
      canvas.setPointerCapture(e.pointerId);drag=e;
    };
    canvas.onpointermove=e=>{
      if(drag?.pointerId!==e.pointerId)return;
      yaw-=(e.clientX-drag.clientX)*.015;drag=e;paint();
    };
    canvas.onlostpointercapture=()=>{drag=null;paint()};
    const observer=new ResizeObserver(()=>paint());
    observer.observe(canvas);paint();
    return ()=>{
      saved={pose:pose.value,build:build.value,slider:slider.value,design:design.value,yaw,close};
      observer.disconnect();cancelAnimationFrame(request);
    };
  }
  return {mount,blend};
})();
if(typeof module!=='undefined')module.exports=rigView;
