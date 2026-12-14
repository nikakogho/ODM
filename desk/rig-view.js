// An independent scene per pose. There is no integration across time.
const rigView=(()=>{
  const model=typeof module==='undefined'?rigModel:require('./rig-model');
  let saved;
  const views=[['Front',Math.PI],['Side',Math.PI/2],['Back',0]];
  const copy={
    inward:'The shoulder strips sit closer to the middle. The chest and waist bands follow the torso.',
    outward:'The shoulder strips sit farther apart. The chest and waist bands follow the torso.',
    shaped:'The bands follow the torso as it bends. The hip panels can change shape more freely.',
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
    const totals=data['rig-bands'].pooled.next.counts;
    const pooled={...data['rig-comparison'].pooled,shaped:{body:totals.body,self:totals.fold}};
    const options=items=>items.map(({id,label})=>`<option value="${esc(id)}">${esc(label)}</option>`).join('');
    const layouts=Object.entries(rigPanels.layouts).reverse().map(([id,label])=>({id,label}));
    layouts.unshift({id:'shaped',label:'Shaped bands'});
    layouts.unshift({id:'inward',label:'Closer shoulders'},{id:'outward',label:'Wider shoulders'});
    const runs={inward:'inward',outward:'outward',shaped:'next',wrap:'old'};
    const bands=data['rig-bands'].sampled;
    root.innerHTML=`<div class="system-stage">
      <div class="sv-tools"><div class="fv-group">${views.map(([title],i)=>`<button data-camera="${i}">${title}</button>`).join('')}</div>
      <button class="rig-zoom" aria-pressed="false">Zoom in</button></div>
      <canvas tabindex="0" aria-label="Full-body model. Drag sideways or use the arrow keys to turn."></canvas>
      <div class="sv-controls"><div><button class="sv-play">Play</button>
      <input aria-label="Movement from standing to selected pose" type="range" min="0" max="100" value="100"><output></output></div></div>
    </div>
    <div class="sv-info"><div class="eyebrow">Full body · Wearer carries drive and power</div>
      <h2>Where does the gear fit?</h2>
      <p>The two blocks stand in for the space used by equipment. Drag to turn. Red marks a crossing or fold. Play previews a move from standing.</p>
      <div class="sv-options">
        <label>Pose<select id="rig-pose">${options(poses)}</select></label>
        <label>Build <span class="rig-mass"></span><select id="rig-profile">${options(profiles)}</select></label>
        <label>Design<select id="rig-design">${options(layouts)}</select></label>
        <label>Equipment position<select id="rig-pack">${options(Object.entries(carried.labels).map(([id,label])=>({id,label})))}</select></label>
      </div>
      <div class="sv-result" role="status"></div>
      <div class="rig-replay"></div>
      <details><summary>What if the waist rides up?</summary>
      <p>${link('https://www.youtube.com/watch?v=8ouS7G6k04A&t=411s','Watch the reference')} The creator reports tipping forward and the harness moving up. Try raising the waist by a fraction of its height.</p>
      <div class="fv-group" aria-label="Imposed waist shift">${['None','¼ band','½ band'].map((v,i)=>`<button data-rise="${i/4}">${v}</button>`).join('')}</div>
      <p><label><input type="checkbox" id="rise-axis"> Follow the torso’s tilt instead of the pelvis</label></p>
      <p class="shift-result"></p>
      <p>Choosing a shift selects closer shoulders. The chest and thigh ends stay fixed. The shift is hypothetical. ${source('carried-motion.md','See the comparison')}</p></details>
      <details><summary>Equipment clearance <span>${data['carried-space'].sampled.n.toLocaleString('en-GB')} cases</span></summary>
      <p>How often did a block overlap the body or harness in recorded poses? The comparison uses closer shoulders and the same two blocks in each layout. Real equipment dimensions are unknown.</p>
      <div class="rig-list"><div><b>Moves with</b><b>Body</b><b>Harness</b></div>${['pelvis','trunk','sides'].map((l,i)=>{
        const v=data['carried-space'].sampled[l];
        return `<button data-pack="${l}"><b>${['Waist','Torso','Waist at sides'][i]}</b><span>${v.body}</span><span>${v.harness}</span></button>`;
      }).join('')}</div>
      <p>One drawing can count in both columns. A gap can also mean the blocks move away from the harness.</p>
      </details>
      <details><summary>Compare designs <span>${bands.n.toLocaleString('en-GB')} cases</span></summary>
      <p class="rig-note"></p>
      <button type="button" class="link rig-example">Show a shoulder crossing</button>
      <p>These four versions were checked on all 13 builds in 662 recorded poses. Lower counts mean fewer drawings with a crossing or fold. Select a row to view it.</p>
      <div class="rig-list"><div><b>Design</b><b>Cases</b><b>Rate</b></div>${layouts.filter(l=>runs[l.id]).map(l=>{
        const n=bands[runs[l.id]].counts.any;
        return `<button data-choice="${l.id}"><b>${l.label}</b><span>${n.toLocaleString('en-GB')}</span><span>${(100*n/bands.n).toFixed(1)}%</span></button>`;
      }).join('')}</div>
      <p>One performer supplied both clips. These comparisons cannot predict fit across people.</p>
      </details>
      <details><summary>Panel checks only <span>${pooled.n} cases</span></summary>
      <p>How often did a connecting panel cross the body or fold through itself? Each row covers 13 builds in 16 typical poses. The band checks are separate. Select a row to see that design.</p>
      <div class="rig-list"><div><b>Design</b><b>Body</b><b>Fold</b></div>${layouts.filter(l=>pooled[l.id]).map(l=>`<button data-choice="${l.id}"><b>${l.label}</b><span>${pooled[l.id].body}</span><span>${pooled[l.id].self}</span></button>`).join('')}</div>
      <p>Split halves also intersect each other in ${pooled.split.other} cases. Moving ends shift in ${pooled.floating.moved}. The open control omits the panels.</p>
      </details>
      <div class="motion-links">${source('carried-space.md','Equipment study')}${source('rig-bands.md','Harness')}${source('rig-coverage.md','Size range')}${source('rig-adjust.md','Adjustment')}</div>
    </div>`;
    const find=s=>root.querySelector(s),canvas=find('canvas'),ctx=canvas.getContext('2d');
    const design=find('#rig-design'),build=find('#rig-profile'),pose=find('#rig-pose');
    const pack=find('#rig-pack'),axis=find('#rise-axis');
    const slider=find('input'),play=find('.sv-play'),zoom=find('.rig-zoom');
    pose.value='right-step';
    let yaw=.73,drag=null,request,playing=false,close=false,begin=0,parts,dirty=true,rise=0;
    if(saved){
      pose.value=saved.pose;build.value=saved.build;slider.value=saved.slider;
      axis.checked=saved.tilt;rise=saved.rise;pack.value=saved.pack;design.value=saved.design;yaw=saved.yaw;close=saved.close;
      zoom.textContent=close?'Full body':'Zoom in';zoom.setAttribute('aria-pressed',close);
    }
    function calculate(){
      const p=profiles.find(p=>p.id===build.value),q=poses.find(q=>q.id===pose.value);
      const t=Number(slider.value)/100,l=design.value;
      const position=blend(q,t);
      let scene=runs[l]&&l!=='wrap'?rigBands.simulate(p,position):rigPanels.simulate(p,position,l);
      if(l==='inward'||l==='outward'){
        scene=rigBands.shoulders(scene,model.shape(p,position),l==='inward'?-1:1);
      }
      if(l!=='inward')rise=0;
      const g=model.shape(p,position),direction=axis.checked?g.spine.y:model.Y;
      if(rise)scene=carried.shifted(scene,rigBands.reference(p),rise,direction);
      const test=data['carried-motion'][axis.checked?'alongTorso':'pooled'][4*rise];
      find('.shift-result').textContent=`Closer shoulders · ${test.counts.any} of ${test.n} typical drawings had a harness crossing or fold under this assumption.`;
      root.querySelectorAll('[data-rise]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.rise===rise));
      const {panels:hits,bands,opposite}=rigBands.inspect(scene);
      const marked=new Set([...hits.body,...hits.self,...hits.other,...bands.body,...bands.self]);
      if(opposite)for(const s of ['L','R'])marked.add(s+' thigh band');
      for(const part of [...scene.panels,...scene.zones])if(marked.has(part.name))part.color='#ee3725';
      const blocks=carried.inspect(scene,g,pack.value,1,10,rise,direction);
      const touched=new Set();
      for(const {box,body,harness} of blocks){
        const names=[...body,...harness];
        for(const name of names)touched.add(name);
        scene.zones.push(...carried.meshes(box,names.length>0));
      }
      parts=rigPanels.view(scene);
      if(close){
        const region=parts.filter(part=>part.group!=='Body');
        const extent=region.flatMap(part=>part.positions.filter((v,i)=>i%3===1));
        const low=Math.min(...extent),high=Math.max(...extent);
        const center=(low+high)/2,scale=Math.min(2.1,630/(high-low));
        parts=parts.map(part=>({...part,positions:part.positions.map((x,i)=>
          i%3===1?162+scale*(x-center):x*scale)}));
      }
      find('output').textContent=t===0?'Standing':t===1?'Full pose':slider.value+'%';
      find('.rig-note').textContent=copy[l];
      find('.rig-mass').textContent='· '+p.massKg.toFixed(1)+' kg';
      const replay=data['rig-replay'];
      const sample=data['rig-bands'].byProfile[p.id];
      const actual=(l==='whole'?replay:replay.variants[l])?.overall.sampled;
      if(rise){
        find('.rig-replay').textContent=`Waist raised by ${rise*100}% of band height along the ${axis.checked?'torso':'pelvis'} axis. This shift is hypothetical.`;
      }else if(runs[l]){
        const stats=sample[runs[l]].counts;
        const check=data['carried-space'].byProfile[p.id][pack.value];
        find('.rig-replay').textContent=`Harness alone · ${stats.any} of ${sample.n} recorded poses showed a crossing or fold for this build.`+
          (l==='inward'&&check?` Equipment blocks overlapped the body or harness in ${check.any} ${check.any===1?'pose':'poses'}.`:'');
      }else{
        find('.rig-replay').textContent=actual?
          'Recorded motion · Middle build only. In '+actual.n+' sampled frames, '+actual.body+' showed a connecting panel crossing the body and '+actual.self+' showed a panel folding through itself.':
          'No recorded frame comparison for this design.';
      }
      const result=find('.sv-result');
      if(playing){result.textContent='Previewing the bend. Pause to inspect this position.';return}
      const errors=[];
      if(touched.size)errors.push('equipment overlap');
      if(hits.body.length||bands.body.length)errors.push('body crossing');
      if(hits.self.length||bands.self.length)errors.push('fold through itself');
      if(opposite)errors.push('thigh bands overlap');
      if(hits.other.length)errors.push('overlapping panels');
      const drift=scene.drift>1e-7||scene.scores.some(s=>s.drift>1e-7);
      const max=key=>Math.max(...scene.scores.map(s=>s[key])).toFixed(1);
      const where=[...new Set([...marked].map(s=>s.replace(/ [01]$/,'').replace(/^L /,'left ').replace(/^R /,'right ').replace('yoke','shoulder strip')))];
      const status=errors.length?errors.join(' · '):'No crossing detected in this pose';
      result.classList.toggle('issue',!!errors.length);
      result.innerHTML=`<b>${esc(status[0].toUpperCase()+status.slice(1))}</b>
        ${touched.size?`<div>Blocks overlap ${esc([...touched].map(s=>s.replace(/^L /,'left ').replace(/^R /,'right ').toLowerCase()).join(', '))}</div>`:''}
        ${where.length?`<div>${esc(where.join(', '))}</div>`:''}
        ${scene.scores.length?`<div>Largest panel edge changes from standing &nbsp; +${max('elongation')}% / −${max('shortening')}%</div>`:''}
        ${drift?'Panel ends moved. ':''}Geometry only. Fit and loads are unverified.`;
      root.querySelectorAll('[data-choice]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.choice===l));
      root.querySelectorAll('[data-pack]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.pack===pack.value));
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
    function change(){
      pause();find('.rig-replay').textContent='Updating comparison…';paint(true);
    }
    find('.rig-example').onclick=()=>{
      design.value='inward';pose.value='left-bent';slider.value=100;yaw=3.78;rise=0;
      close=true;zoom.textContent='Full body';zoom.setAttribute('aria-pressed','true');
      change();canvas.scrollIntoView({block:'nearest'});
    };
    for(const el of [build,design,slider,pack])el.oninput=change;
    axis.onchange=()=>{design.value='inward';change()};
    root.querySelectorAll('[data-pack]').forEach(b=>b.onclick=()=>{design.value='inward';pack.value=b.dataset.pack;rise=0;change()});
    root.querySelectorAll('[data-rise]').forEach(b=>b.onclick=()=>{design.value='inward';rise=+b.dataset.rise;change()});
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
    root.querySelectorAll('[data-choice]').forEach(b=>b.onclick=()=>{rise=0;design.value=b.dataset.choice;change()});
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
      saved={pose:pose.value,build:build.value,slider:slider.value,design:design.value,pack:pack.value,yaw,close,rise,tilt:axis.checked};
      observer.disconnect();cancelAnimationFrame(request);
    };
  }
  return {mount,blend};
})();
if(typeof module!=='undefined')module.exports=rigView;
