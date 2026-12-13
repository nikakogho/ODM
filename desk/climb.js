/* The clock selects a recorded frame. No interpolation or client-side dynamics. */
const climbPlayer=(()=>{
  const phases={I2_2C_VERIFY:'Checking support',BRAKE_RELEASE:'Releasing brakes',
    ASCENT:'Climbing',TARGET_SETTLE:'Settling',BRAKE_HOLD:'Holding'};
  const degrees=x=>x*180/Math.PI;
  const cm=x=>(100*x).toFixed(1)+' cm';
  function nearest(frames,t){
    let a=0,b=frames.length-1;
    while(b-a>1){
      const m=(a+b)>>1;
      if(frames[m].t<t)a=m;else b=m;
    }
    return t-frames[a].t<=frames[b].t-t?a:b;
  }
  function peak(frames){
    return frames.reduce((a,f)=>f.rise>a.rise?f:a);
  }
  function graph(run,compare,limit){
    const x=t=>5+290*t/run.duration_s;
    const y=n=>90-76*n/(compare ? .22 : .62);
    const path=key=>run.frames.map((f,i)=>(i?'L':'M')+x(f.t).toFixed(2)+' '+y(f[key]).toFixed(2)).join('');
    const d=path(compare?'tilt_rad':'rise');
    const label=compare?'Tilt limit '+degrees(limit).toFixed(1)+'°':'Target 50 cm';
    const html=`<svg viewBox="0 0 300 110" role="img" aria-label="${compare?'Lower body tilt':'Height gained'} over time">
      <path d="M5 90 H295" stroke="#c6d5df"/>
      <path d="M5 ${y(limit)} H295" stroke="#8498ac" stroke-dasharray="4 4"/>
      <text x="10" y="${y(limit)-5}">${label}</text>
      <text x="5" y="107">0 s</text><text x="295" y="107" text-anchor="end">${run.duration_s.toFixed(2)} s</text>
      ${compare?`<path d="${path('active_tilt_rad')}" stroke="#008278" stroke-width="3" fill="none"/>`:
        `<path d="${d} L295 90 H5 Z" fill="#00877b16"/>`}
      <path d="${d}" stroke="${compare?'#cd5621':'#008278'}" fill="none" stroke-width="2.4"/>
      <line y1="6" y2="90" stroke="#263d52" id="motion-cursor"/>
      <circle r="4.5" fill="#172c40" stroke="white" stroke-width="1.5" id="motion-point"/>
    </svg>`;
    return {html,x,y};
  }
  let bundle;
  async function read(route){
    const r=await fetch('/api/'+route);
    if(!r.ok)throw Error('Missing replay');
    return r.json();
  }
  function mount(root){
    let stopped=false,dispose;
    const load=()=>{
      root.innerHTML='<p class="inset">Loading recorded climbs…</p>';
      bundle??=Promise.all([read('span'),read('motion'),read('tilt')]);
      bundle.then(([data,reference,tilt])=>{
        if(!stopped)dispose=player(root,data,reference,tilt);
      }).catch(()=>{
        bundle=null;
        if(stopped)return;
        root.innerHTML='<p class="inset">Climb recordings unavailable. <button class="link">Retry</button></p>';
        root.querySelector('button').onclick=load;
      });
    };
    load();
    return ()=>{stopped=true;dispose?.()};
  }
  function player(root,data,reference,tilt){
    const get=selector=>root.querySelector(selector);
    const view={angle:.87,detail:false,labels:true,wallZ:data.wall_z_m};
    root.innerHTML=`
      <div class="screen">
        <div class="motion-tools">
          <div class="motion-views">
            <button data-camera="wide">Full view</button>
            <button data-camera="near">Close up</button>
            <button data-camera="side">Side</button>
          </div>
          <button id="captions" aria-pressed="true">Labels</button>
        </div>
        <div class="panes">
          <div><div class="pane-title"></div><canvas tabindex="0" aria-label="Virtual wall support. Drag or use arrow keys to rotate the view."></canvas></div>
          <div hidden><div class="pane-title"></div><canvas tabindex="0" aria-label="Fixed support height relative to the mass centre."></canvas></div>
        </div>
        <div class="transport">
          <button id="roll"></button>
          <input type="range" min="0" step="1" aria-label="Replay time">
          <span id="clock"></span>
        </div>
      </div>
      <div class="readings">
        <div class="eyebrow">Simulation only · 3D replay</div>
        <h2></h2><p class="explain"></p>
        <label class="select-load">Simulated wearer
          <select aria-label="Simulated wearer mass">${data.runs.map(r=>`<option value="${r.person_kg}">${r.person_kg} kg</option>`).join('')}</select>
        </label>
        <div class="extra">Plus ${data.equipment_kg.toFixed(3)} kg of equipment</div>
        <div class="live"><strong></strong><span></span></div>
        <div class="plot"></div>
        <div class="jump"></div>
        <p class="outcome"></p>
        <button class="link" id="switch-mode"></button>
      </div>
      <details class="instruments"><summary>Forces, assumptions and source data</summary>
        <div class="measurements"></div>
        <p>Two connected masses stand in for the load. The shell shapes and arrows are illustrations. Positions, rotations and forces come from the simulation. There are no feet in this model. Physical fit and human use remain unverified.</p>
        <a href="/docs/span-replay.md" target="_blank" rel="noopener" class="link">Contact forces ↗</a>
        <a href="/docs/motion-replay.md" target="_blank" rel="noopener" class="link">Original runs ↗</a>
        <a href="/docs/tilt-replay.md" target="_blank" rel="noopener" class="link">Tilt comparison ↗</a>
        <button class="link" id="original"></button>
      </details>`;
    const [moving,fixed]=root.querySelectorAll('canvas');
    const titles=root.querySelectorAll('.pane-title');
    const range=get('input'),select=get('select'),play=get('#roll'),labels=get('#captions');
    const change=get('#switch-mode'),metric=get('.live strong'),status=get('.live span');
    const controls=root.querySelectorAll('[data-camera]');
    let compare=false,original=false,active,run,frame,chart,cursor,dot,kg=90,request,baseTime,drag;
    function draw(){
      const paired=compare?active.frames[nearest(active.frames,frame.t)]:frame;
      climbScene.draw(moving,paired,view);
      if(compare)climbScene.draw(fixed,frame,view);
    }
    function paint(){
      range.value=nearest(run.frames,frame.t);
      range.setAttribute('aria-valuetext',frame.t.toFixed(2)+' seconds');
      get('#clock').textContent=frame.t.toFixed(2)+' s';
      const end=frame===run.frames.at(-1);
      play.textContent=request?'Ⅱ  Pause':end?'↻  Replay':'▶  Play';
      status.textContent=compare&&end?'Tilt limit exceeded':phases[frame.phase]||frame.phase;
      metric.textContent=compare?degrees(frame.tilt_rad).toFixed(1)+'°':cm(frame.rise);
      if(compare){
        titles[0].textContent='Moving · '+degrees(frame.active_tilt_rad).toFixed(1)+'°';
        titles[1].textContent='Fixed · '+degrees(frame.tilt_rad).toFixed(1)+'°';
      }
      const x=chart.x(frame.t);
      cursor.setAttribute('x1',x);cursor.setAttribute('x2',x);
      dot.setAttribute('cx',x);dot.setAttribute('cy',chart.y(compare?frame.tilt_rad:frame.rise));
      get('.measurements').textContent=`${compare?'Fixed case · ':''}Rise ${cm(frame.rise)} · Left line ${Math.round(frame.left_n)} N · Right line ${Math.round(frame.right_n)} N · Wall push ${Math.round(frame.wall_n)} N · Contact ${cm(frame.cop[1]-frame.com[1])} above the mass centre`;
      if(frame.high_contact)get('.measurements').textContent+=` · Upper ${frame.high_n.toFixed(1)} N · Lower ${frame.low_n.toFixed(1)} N`;
      draw();
    }
    function pause(){
      cancelAnimationFrame(request);request=null;
    }
    function seek(t){
      pause();frame=run.frames[nearest(run.frames,t)];paint();
    }
    function tick(now){
      const t=(now-baseTime)/1000;
      const next=run.frames[nearest(run.frames,t)];
      if(t>=run.duration_s){seek(run.duration_s);return}
      request=requestAnimationFrame(tick);
      if(frame!==next){frame=next;paint()}
    }
    play.onclick=()=>{
      if(request){pause();paint();return}
      if(frame===run.frames.at(-1))frame=run.frames[0];
      baseTime=performance.now()-frame.t*1000;
      request=requestAnimationFrame(tick);paint();
    };
    range.oninput=()=>seek(run.frames[+range.value].t);
    function camera(key){
      view.detail=key!=='wide';
      view.angle=key==='side'?1.44:.87;
      controls.forEach(el=>el.setAttribute('aria-pressed',el.dataset.camera===key));
      draw();
    }
    function rotate(angle){
      view.angle=Math.max(.05,Math.min(1.49,angle));draw();
    }
    for(const pane of [moving,fixed]){
      pane.onpointerdown=e=>{
        pane.setPointerCapture(e.pointerId);
        drag={x:e.clientX,angle:view.angle,id:e.pointerId};
      };
      pane.onpointermove=e=>{if(drag?.id===e.pointerId)rotate(drag.angle+(e.clientX-drag.x)/185)};
      pane.onlostpointercapture=()=>drag=null;
      pane.onkeydown=e=>{
        if(['ArrowLeft','ArrowRight'].includes(e.key)){
          e.preventDefault();rotate(view.angle+(e.key==='ArrowLeft'?-.12:.12));
        }
      };
    }
    controls.forEach(el=>el.onclick=()=>camera(el.dataset.camera));
    labels.onclick=()=>{
      view.labels=!view.labels;labels.setAttribute('aria-pressed',view.labels);draw();
    };
    function setup(mode){
      compare=mode;
      select.value=compare?tilt.person_kg:kg;
      select.disabled=compare;
      active=(compare||original?reference:data).runs.find(r=>r.person_kg===+select.value);
      run=compare?tilt.fixed:active;
      range.max=run.frames.length-1;
      fixed.parentElement.hidden=!compare;
      root.classList.toggle('paired',compare);
      get('#original').textContent=original||compare?'Show the two-point climb':'Replay the original moving support';
      get('h2').textContent=compare?'Why the load tips':original?'Original reference':'A half-metre climb';
      get('.explain').textContent=compare?
        'Two earlier simulations at 90 kg. On the left the model moves the wall force to balance the load. On the right its height above the mass centre stays fixed.':
        original?'Two lines lift the load. In this earlier run the model chooses where the wall pushes back to keep the load upright.':
        'Two lines lift the load. The two green points share the push from the wall. Watch the percentages change as the load rises.';
      chart=graph(run,compare,compare?tilt.limit_rad:run.target_m);
      get('.plot').innerHTML=chart.html;
      cursor=get('#motion-cursor');dot=get('#motion-point');
      get('.outcome').textContent=compare?
        `At ${run.duration_s.toFixed(2)} s both loads have risen about 25 cm. Only the fixed case has triggered the tilt limit. The replay ends at that first recorded fault.`:
        `The load rises ${cm(run.overshoot_m)} past the target, then settles at ${cm(run.final_rise_m)}.`;
      change.textContent=compare?'← Back to the full climb':'Why one fixed point failed →';
      const jumps=compare?[['Start',0],['3 seconds',3],['Tilt fault',run.duration_s]]:
        [['Start',0],['Highest point',peak(run.frames).t],['Finish',run.duration_s]];
      get('.jump').replaceChildren(...jumps.map(([name,t])=>{
        const el=document.createElement('button');
        el.textContent=name;el.onclick=()=>seek(t);return el;
      }));
      view.labels=!compare;
      labels.setAttribute('aria-pressed',view.labels);
      seek(compare?run.duration_s:0);
      camera(compare?'side':'wide');
    }
    select.onchange=()=>{kg=+select.value;setup(false)};
    function toggle(mode){
      setup(mode);root.scrollIntoView({block:'start'});play.focus({preventScroll:true});
    }
    change.onclick=()=>toggle(!compare);
    get('#original').onclick=()=>{
      original=!original&&!compare;
      get('.instruments').open=false;
      toggle(false);
    };
    setup(false);
    const resize=new ResizeObserver(()=>{
      labels.hidden=moving.clientWidth<250;
      draw();
    });
    resize.observe(moving);
    return ()=>{pause();resize.disconnect()};
  }
  return {mount,nearest,peak,graph};
})();
if(typeof module!=='undefined')module.exports=climbPlayer;
