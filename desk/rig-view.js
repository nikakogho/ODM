// An independent scene per pose. There is no integration across time.
const rigView=(()=>{
  const model=typeof module==='undefined'?rigModel:require('./rig-model');
  let saved;
  const views=[['Front',Math.PI],['Side',Math.PI/2],['Back',0]];
  const rear={pelvis:'Waist',trunk:'Torso',fit:'Panels',pivot:'Turn only'};
  const packNames={...rear,sides:'Sides'};
  function preview(button,scene,hits,shift){
    const extra=hits.flatMap(h=>carried.meshes(h.box,h.body.length||h.harness.length));
    const parts=rigPanels.view({...scene,zones:[...scene.zones,...extra]});
    const panels=parts.filter(p=>p.group==='Transition');
    const ys=panels.flatMap(p=>p.positions.filter((_,i)=>i%3===1));
    const center=(Math.min(...ys)+Math.max(...ys))/2;
    const close=parts.map(p=>({...p,positions:p.positions.map((x,i)=>
      i%3===1?162+2.45*(x-center):x*2.45)}));
    const tile=button.querySelector('canvas'),{width:w,height:h}=tile;
    tile.getContext('2d').putImageData(new ImageData(fitRender.draw(close,w,h,1.36,.035),w,h),0,0);
    const hit=hits.some(h=>h.body.length||h.harness.length);
    button.classList.toggle('collision',hit);
    button.querySelector('span').textContent=hit?'Overlap':shift.toFixed(0)+'% shift';
  }
  const copy={
    current:'The belt curves up over each thigh. The hip panels stay in place.',
    straight:'Previous belt with a level lower edge. Same shoulder curves and hip panels.',
    combined:'The chest dips at the sides. The thigh bands sit a quarter of a band lower and are resized to keep the original gaps.',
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
  const examples=[['right-step','Right knee up'],['stand','Standing'],['left-bent','Bent elbow']];
  function settingTable(study,build,pose){
    const row=study.byBuild[build],percent=v=>v.toFixed(1)+'%';
    const labels={fixed:'Fixed',linked3:'3 sizes',linked9:'9 sizes',split3:'3 upper × 3 lower',individual:'Custom edges'};
    return Object.entries(labels).map(([rule,label])=>{
      const i=study.rules.indexOf(rule);
      return `<tr><th scope="row">${label}</th><td>${percent(row.peaks.stand[i])}</td>
        <td>${percent(row.peaks[pose][i])}</td></tr>`;
    }).join('');
  }
  function compareSpacing(scene,standing,spacing){
    const changed=spacing.shift(scene,spacing.reference(standing),1);
    const lengths=s=>spacing.lines(s.panels.find(a=>a.name==='L back'))[0].lengths;
    const reference=lengths(standing),base=lengths(scene),next=lengths(changed);
    const max=Math.max(reference[8],base[8],next[8]);
    const strip=(label,list)=>{
      const pct=100*(list[1]/reference[1]-1);
      const value=Math.abs(pct)<.05?'0.0%':(pct>0?'+':'')+pct.toFixed(1)+'%';
      const cells=list.slice(1).map((p,i)=>
        `<rect x="${100*list[i]/max}%" width="${100*(p-list[i])/max}%" height="100%" rx="2"/>`).join('');
      return `<div class="panel-strip"><span>${label}</span><svg aria-hidden="true">${cells}</svg><b>${value}</b></div>`;
    };
    return strip('Standing',reference)+strip('Original',base)+strip('Respaced',next);
  }
  function mount(root,data,showSizing=false,showPanels=false,showBelt=false){
    const profiles=data['rig-profiles'].profiles,poses=data['rig-poses'].poses;
    const totals=data['rig-bands'].pooled.next.counts;
    const pooled={...data['rig-comparison'].pooled,shaped:{body:totals.body,self:totals.fold}};
    const options=items=>items.map(({id,label})=>`<option value="${esc(id)}">${esc(label)}</option>`).join('');
    const layouts=Object.entries(rigPanels.layouts).reverse().map(([id,label])=>({id,label}));
    layouts.unshift({id:'shaped',label:'Shaped bands'});
    layouts.unshift({id:'combined',label:'Lower bands'},{id:'inward',label:'Closer shoulders'},{id:'outward',label:'Wider shoulders'});
    layouts.unshift({id:'current',label:'Current · curved belt'},{id:'straight',label:'Previous · level belt'});
    const runs={inward:'inward',outward:'outward',shaped:'next',wrap:'old'};
    const bands=data['rig-bands'].sampled;
    const study=data['fixed-motion'];
    root.innerHTML=`<div class="system-stage">
      <div class="sv-tools"><div class="fv-group">${views.map(([title],i)=>`<button data-camera="${i}">${title}</button>`).join('')}</div>
      <button class="rig-zoom" aria-pressed="false">Zoom in</button></div>
      <canvas tabindex="0" aria-label="Full-body model. Drag sideways or use the arrow keys to turn."></canvas>
      <div class="sv-controls"><div><button class="sv-play">Play</button>
      <input aria-label="Movement from standing to selected pose" type="range" min="0" max="100" value="100"><output></output></div></div>
    </div>
    <div class="sv-info"><div class="eyebrow">Full body · Wearer carries drive and power</div>
      <h2 class="rig-heading">Where does the gear fit?</h2>
      <a class="link" href="#packsize">See larger equipment on the middle build</a>
      <p class="rig-intro">These small placeholders understate the space in the archived equipment estimate. Drag to turn or press Play to move from standing. Red marks an overlap or fold.</p>
      <details id="panels" ${showPanels?'open':''}>
        <summary>What changes when we redraw the panel?</summary>
        <p class="panel-build"></p>
        <p>Follow the left back panel from waist to chest. The model divides its inner edge into eight sections. Both drawings keep the ends fixed.</p>
        <div class="panel-compare"></div>
        <p>The number shows how much the first section (gold) changed from standing. The last row spreads the points along the same path using their standing proportions.</p>
        <div class="fv-group" aria-label="Panel example" role="group">
          <button type="button" data-panel="stand">Standing</button>
          <button type="button" data-panel="right-step">Knee up</button>
          <button type="button" data-panel="left-bent">Bent elbow</button>
        </div>
        <p class="panel-sample"></p>
        <p>This is a change to the drawing. It cannot tell us how much real fabric stretches. ${source('panel-motion.md','Study')}</p>
      </details>
      <details id="sizing" ${showSizing?'open':''}>
        <summary>What changes after sizing?</summary>
        <p class="size-note"></p>
        <div class="size-poses">${examples.map(([id,label])=>`<button type="button" data-size-pose="${id}">
          <canvas width="250" height="210" aria-hidden="true"></canvas>${label}<b></b></button>`).join('')}</div>
        <p>The numbers compare the gold panel’s inner edge with its standing length. These close-ups hide the arms. Select a pose for the full view.</p>
        <details><summary>Compare the size settings</summary>
          <p>We pick each setting while standing and keep it through the movement. The table shows the largest percentage difference from the chosen size across all six panels. Lower is better.</p>
          <table><thead><tr><th scope="col">Setting</th><th scope="col">Standing</th><th class="size-target" scope="col"></th></tr></thead><tbody></tbody></table>
          <p class="size-recordings"></p>
          <p>Custom edges copy each build’s standing shape exactly. The settings only change how we score the same drawing. ${source('band-settings.md','All 13 builds')}</p>
        </details>
      </details>
      <div class="sv-options">
        <label>Pose<select id="rig-pose">${options(poses)}</select></label>
        <label>Build <span class="rig-mass"></span><select id="rig-profile">${options(profiles)}</select></label>
        <label>Design<select id="rig-design">${options(layouts)}</select></label>
        <label>Equipment motion<select id="rig-pack">${options(Object.entries(fixedGear.labels).map(([id,label])=>({id,label})))}</select></label>
      </div>
      <div class="belt-comparison" hidden>
        <div class="fv-group" role="group" aria-label="Lower belt edge">
          <button type="button" data-curve="straight">Level edge</button>
          <button type="button" data-curve="current">Curved edge</button>
        </div>
        <div class="belt-profile"></div>
        <p class="belt-reading"></p>
      </div>
      <p class="rig-limited" role="status" hidden></p>
      <div class="rig-compare">
        <b>Compare the same pose</b>
        <div>${Object.entries(rear).map(([id,label])=>`<button data-preview="${id}">
          <canvas width="208" height="192" aria-hidden="true"></canvas>${label}<span></span></button>`).join('')}</div>
        <p>Shift shows how far the back panels moved relative to the gear, as a percentage of block height. “Turn only” follows the panels’ angle without their slide.</p>
      </div>
      <div class="sv-result" role="status"></div>
      <button class="link rig-combine" type="button" hidden>Try lower chest and thigh bands together</button>
      <div class="leg-options" hidden>
        <div>Thigh band position ${source('leg-gap.md','Study')}</div>
        <div class="fv-group" role="group" aria-label="Thigh band position">
          <button type="button" data-drop="0">Original</button>
          <button type="button" data-drop="0.25">¼ band lower</button>
          <button type="button" data-drop="0.5">½ band lower</button>
        </div>
        <label class="leg-gap" hidden><input id="rig-gap" type="checkbox"> Resize to keep the original front and side gaps</label>
      </div>
      <div class="combined-choice" hidden>
        <p>Lower chest sides and lower, resized thigh bands. <button type="button" class="link rig-control">See original</button> ${source('combined.md','Study')}</p>
        <label><input id="combined-wrist" type="checkbox"> Aim forearms at the wrist midpoint</label>
      </div>
      <div class="rig-replay"></div>
      <div class="wrist-status" hidden><b>Wrist midpoint preview</b>
        <button class="link" type="button">Restore original</button>
        <p>Study tables and waist comparisons below use the original arms.</p>
      </div>
      ${thighView.panel()}
      ${chestView.panel()}
      ${armView.panel(data['arm-sections'])}
      <details class="hand-check"><summary>Why does the hand cross the shoulder?</summary>
        <p>Same bent elbow, same harness. The orange hand changes direction in the middle view. In the last view the forearm points to the centre of the wrist markers.</p>
        <div class="fv-group" aria-label="Hand comparison angle"><button data-hand-angle="3.88">Front angle</button><button data-hand-angle="4.71">Side</button></div>
        <div class="hand-images">${handView.labels.map((name,i)=>`<div data-hand="${i}"><canvas width="350" height="350" aria-hidden="true"></canvas><b>${name}</b><span></span></div>`).join('')}</div>
        <p class="hand-caption"></p>
        <div class="fv-group wrist-choice" aria-label="Show the bent elbow on the main model">
          <button data-wrist="original">View original</button>
          <button data-wrist="midpoint">View midpoint</button>
        </div>
        <p>Only the left hand and thumb against the torso and shoulder strip are scored here. ${source('hand-replay.md','Full comparison')} ${source('hand-coverage.md','Marker checks')}</p>
      </details>
      <details><summary>What if the waist rides up?</summary>
      <p>${link('https://www.youtube.com/watch?v=8ouS7G6k04A&t=411s','Watch the reference')} The creator reports tipping forward and the harness moving up. Try raising the waist by a fraction of its height.</p>
      <div class="fv-group" aria-label="Imposed waist shift">${['None','¼ band','½ band'].map((v,i)=>`<button data-rise="${i/4}">${v}</button>`).join('')}</div>
      <p><label><input type="checkbox" id="rise-axis"> Follow the torso’s tilt instead of the pelvis</label></p>
      <p class="shift-result"></p>
      <p class="shift-gear"></p>
      <button type="button" class="link rig-rise-example">Show a waist overlap</button>
      <p class="shift-survey"></p>
      <p>Choosing a shift selects closer shoulders. The chest and thigh ends stay fixed. The shift is hypothetical.</p>
      <p>Tilting the waist cleared some crossings and created others. ${source('waist-tilt.md','Tilt results')} ${source('waist-axis.md','Travel directions')}</p></details>
      <details><summary>Equipment motion <span>${study.sampled.n.toLocaleString('en-GB')} cases</span></summary>
      <p>13 builds, 662 recorded poses, one performer. Overlaps count drawings where the gear crosses the body or harness. Shift is the 95th percentile across drawings.</p>
      <div class="rig-list"><div><b>Motion</b><b>Overlaps</b><b>Shift</b></div>${Object.entries(packNames).map(([l,title])=>{
        const v=study.sampled.fixed[l];
        return `<button data-pack="${l}"><b>${title}</b><span>${v.any.toLocaleString('en-GB')}</span><span>${v.rms?v.rms.p95.toFixed(1)+'%':'—'}</span></button>`;
      }).join('')}</div>
      <p>Each row selects closer shoulders and fixed-size blocks. Actual dimensions are unknown. ${source('fixed-survey.md','Check across 5,428 builds')}</p>
      <p>“Turn only” had less shift than “Torso” in all 94,224 additional drawings. ${source('fixed-between.md','Between samples')}</p>
      <label><input type="checkbox" id="rig-scaled"> Try the old blocks that scale with height</label>
      </details>
      <details><summary>Compare designs <span>${bands.n.toLocaleString('en-GB')} cases</span></summary>
      <p class="rig-note"></p>
      <p>Show a crossing on the model</p>
      <div class="fv-group">
        <button type="button" class="rig-example">Shoulder</button>
        <button type="button" data-leg="right-step">Pelvis</button>
        <button type="button" data-leg="forward-lean">Thigh bands</button>
      </div>
      <p>The leg examples hide the gear. Try lowering and resizing the bands below the pose result. The tables use the original bands. ${source('leg-conflicts.md','Thigh study')}</p>
      <p>These four earlier versions were checked on all 13 builds in 662 recorded poses. Lower counts mean fewer drawings with a crossing or fold. Select a row to view it.</p>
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
      <div class="motion-links">${source('fixed-motion.md','Equipment study')}${source('rig-bands.md','Harness')}${source('rig-coverage.md','Size range')}${source('rig-adjust.md','Adjustment')}</div>
    </div>`;
    const find=s=>root.querySelector(s),canvas=find('canvas'),ctx=canvas.getContext('2d');
    const design=find('#rig-design'),build=find('#rig-profile'),pose=find('#rig-pose');
    const pack=find('#rig-pack'),axis=find('#rise-axis'),scaled=find('#rig-scaled');
    const reference=new Map(),currentRefs=new Map();
    const curveButtons=root.querySelectorAll('[data-curve]');
    for(const btn of curveButtons)btn.onclick=()=>{design.value=btn.dataset.curve;change()};
    // Front elevation at rest. The two views share their projection and scale.
    function beltProfile(scene){
      const belt=waistRims.waist(scene),n=belt.positions.length/12;
      const front=Array.from({length:n},(_,i)=>i)
        .filter(i=>waistRims.vertex(belt,i)[2]>=-1e-7)
        .sort((i,j)=>waistRims.vertex(belt,i)[0]-waistRims.vertex(belt,j)[0]);
      const edge=row=>front.map(i=>waistRims.vertex(belt,i+row*n).slice(0,2));
      const bottom=edge(0),outline=bottom.concat(edge(3).reverse());
      const low=Math.min(...outline.map(v=>v[0])),top=Math.max(...outline.map(v=>v[1]));
      const path=points=>points.map(([x,y])=>x.toFixed(2)+','+(-y).toFixed(2)).join(' ');
      return `<svg viewBox="${low-4} ${-top-4} ${8-2*low} 44" role="img" aria-label="Belt from the front while standing">
        <polygon points="${path(outline)}" fill="#dae9ef"/>
        <polyline points="${path(bottom)}" fill="none" stroke="#116967" stroke-width="1.8" stroke-linejoin="round"/>
      </svg>`;
    }
    function currentScene(p,position,curved){
      if(!currentRefs.has(p)){
        const weights=beltCurve.reference(p),neutral=beltCurve.build(p,model.standing(),weights,0);
        const edges=neutral.panels.map(part=>rigPanels.lengths(Array.from({length:9},(_,k)=>
          Array.from({length:5},(_,i)=>waistRims.vertex(part,5*k+i)))));
        currentRefs.set(p,{edges,weights,boxes:fixedGear.reference(p,neutral),
          straight:beltProfile(neutral),current:beltProfile(beltCurve.change(neutral,weights,data['belt-joint'].height))});
      }
      const {weights,edges}=currentRefs.get(p);
      const scene=beltCurve.build(p,position,weights,curved?data['belt-joint'].height:0);
      scene.scores=scene.panels.map((part,i)=>({name:part.name,...rigPanels.stats(part.positions,edges[i])}));
      scene.drift=waistRims.check(scene);
      const profile=find('.belt-profile');
      if(profile.dataset.view!==p.id+design.value){
        profile.dataset.view=p.id+design.value;
        profile.innerHTML=currentRefs.get(p)[design.value]+'<span>Lower edge<br>Standing · front</span>';
      }
      return scene;
    }
    const thighPanel=find('.thigh-study'),ratio=find('#thigh-ratio');
    const stances=root.querySelectorAll('[data-stance]');
    let stance='standing';
    ratio.value='1.2';
    const showThigh=()=>{
      stances.forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.stance===stance));
      const p=profiles.find(p=>p.id==='heavy');
      find('.thigh-result').innerHTML=thighView.result(p,data['thigh-shape'],stance,+ratio.value);
    };
    thighPanel.ontoggle=()=>{if(thighPanel.open)showThigh()};
    stances.forEach(btn=>btn.onclick=()=>{stance=btn.dataset.stance;showThigh()});
    ratio.onchange=showThigh;
    const chestPanel=find('.chest-study');
    const chestChoices=root.querySelectorAll('[data-chest]');
    const showChest=key=>{
      chestChoices.forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.chest===key));
      const profile=profiles.find(p=>p.id==='middle');
      find('.chest-result').innerHTML=chestView.result(profile,data['chest-shapes'],key);
    };
    chestPanel.ontoggle=()=>{
      if(chestPanel.open&&!find('.chest-result').innerHTML)showChest('tapered');
    };
    chestChoices.forEach(btn=>btn.onclick=()=>showChest(btn.dataset.chest));
    const sizeChoice=find('#arm-size'),taper=find('#arm-taper');
    sizeChoice.value='original';taper.checked=false;
    sizeChoice.onchange=taper.onchange=()=>{
      find('.arm-results').innerHTML=armView.chart(data['arm-sections'],sizeChoice.value,taper.checked);
    };
    const handCheck=find('.hand-check');
    let handYaw=3.88,midpoint=saved?.midpoint??false;
    function drawHands(){
      if(!handCheck.open)return;
      const p=profiles.find(p=>p.id===build.value),q=poses.find(q=>q.id==='left-bent');
      handView.draw(handCheck,p,q,data,handYaw);
      handCheck.querySelector('.hand-caption').textContent=`${p.label} · Closer shoulders. Select a view to inspect the bent elbow on the main model.`;
      handCheck.querySelectorAll('[data-hand-angle]').forEach(btn=>btn.setAttribute('aria-pressed',+btn.dataset.handAngle===handYaw));
    }
    handCheck.ontoggle=drawHands;
    handCheck.querySelectorAll('[data-hand-angle]').forEach(btn=>btn.onclick=()=>{handYaw=+btn.dataset.handAngle;drawHands()});
    build.addEventListener('change',drawHands);
    let preferred=saved?.preferred||'pivot';
    let drop=saved?.drop??0;
    const gap=find('#rig-gap');
    gap.checked=saved?.matchGap??false;
    const slider=find('input'),play=find('.sv-play'),zoom=find('.rig-zoom');
    const sizing=find('#sizing'),examplesUI=root.querySelectorAll('[data-size-pose]');
    const panelCheck=find('#panels'),panelControls=root.querySelectorAll('[data-panel]');
    const standingScenes=new Map();
    let sizedBuild;
    function sizePreview(p,q,t){
      if(!sizing.open)return;
      const study=data['band-settings'],row=study.byBuild[p.id];
      find('.size-note').textContent=`${p.label} · The same panel runs from the waist to the chest. The line we tracked is ${row.columns.critical.path.ratio.toFixed(2)} times as long in the bent-elbow pose as in the knee lift.`;
      for(const button of examplesUI){
        const id=button.dataset.sizePose;
        button.setAttribute('aria-pressed',t===0?id==='stand':t===1&&q.id===id);
        if(sizedBuild===p.id)continue;
        button.querySelector('b').textContent=(100*row.columns.series[id].path).toFixed(1)+'%';
        const target=id==='stand'?model.standing():poses.find(pose=>pose.id===id);
        const s=rigBands.shoulders(rigBands.simulate(p,target,rigBands.combined),model.shape(p,target),-1);
        s.panels.find(a=>a.name==='L front').color='#ffbc26';
        // Use one camera scale across poses. Hide arms only in these close-ups.
        const tiles=[...s.body.filter(a=>!/ (arm|forearm|hand|thumb)$/.test(a.name)),...s.zones,...s.panels]
          .map(part=>model.normals({...part,positions:part.positions.map((x,i)=>
            i%3===1?162+(x-100)*3.25:x*3.25)}));
        for(const part of tiles.slice())if(part.group==='Transition'||/yoke|inset/.test(part.name)){
          tiles.push({...part,indices:part.indices.slice().reverse(),normals:part.normals.map(x=>-x)});
        }
        const tile=button.querySelector('canvas'),{width:w,height:h}=tile;
        tile.getContext('2d').putImageData(new ImageData(fitRender.draw(tiles,w,h,Math.PI,-.24),w,h),0,0);
      }
      sizedBuild=p.id;
      const samples=data['band-replay'].byBuild[p.id];
      find('.size-recordings').textContent=`With three sizes, ${samples.linked3.aboveViewer} of ${samples.n} recorded poses on this build exceeded the largest mismatch in the 16 example poses.`;
      find('.size-target').textContent=q.label;
      find('#sizing tbody').innerHTML=settingTable(study,p.id,q.id);
    }
    pose.value='right-step';pack.value='pivot';
    let yaw=.73,drag=null,request,playing=false,close=false,begin=0,parts,dirty=true,rise=0,lastPreview=0;
    if(showBelt){
      build.value='middle';pose.value='left-step';design.value='current';preferred='pivot';yaw=Math.PI;
      close=true;zoom.textContent='Full body';zoom.setAttribute('aria-pressed','true');
    }else if(showPanels){
      build.value='larger-shorter';design.value='combined';slider.value=100;
      midpoint=false;scaled.checked=false;axis.checked=false;preferred='off';yaw=0;
      close=true;zoom.textContent='Full body';zoom.setAttribute('aria-pressed','true');
    }else if(showSizing){
      build.value='short';design.value='combined';slider.value=100;
      midpoint=false;scaled.checked=false;axis.checked=false;preferred='pivot';yaw=Math.PI;
    }else if(saved){
      scaled.checked=saved.scaled;
      pose.value=saved.pose;build.value=saved.build;slider.value=saved.slider;
      axis.checked=saved.tilt;rise=saved.rise;pack.value=saved.pack;design.value=saved.design;yaw=saved.yaw;close=saved.close;
      zoom.textContent=close?'Full body':'Zoom in';zoom.setAttribute('aria-pressed',close);
    }
    function calculate(){
      const p=profiles.find(p=>p.id===build.value),q=poses.find(q=>q.id===pose.value);
      const combined=design.value==='combined';
      const curved=design.value==='current',latest=curved||design.value==='straight';
      const t=Number(slider.value)/100,l=combined||latest?'inward':design.value;
      find('.belt-comparison').hidden=!latest;
      if(latest){
        midpoint=false;rise=0;
        for(const btn of curveButtons)btn.setAttribute('aria-pressed',btn.dataset.curve===design.value);
        const row=data['belt-curve'].sampled,extra=data['belt-between'].between;
        const count=row[28][curved?data['belt-joint'].height:0].body.pairs['L thigh']||0;
        const more=extra[28][curved?'curve':'level'].pairs['L thigh']||0;
        const n=x=>x.toLocaleString('en-GB');
        find('.belt-reading').innerHTML=`Left thigh crossings across 13 builds<br>Original sample · <b>${count} of ${n(row.n)}</b><br>Between samples · <b>${more} of ${n(extra.n)}</b> ${source('belt-curve.md','Study')}`;
      }
      sizing.hidden=!combined;
      panelCheck.hidden=!combined;
      if(combined)sizePreview(p,q,t);
      find('.combined-choice').hidden=!combined;
      find('#combined-wrist').checked=midpoint;
      const target=midpoint?handMotion.centered(q,data['wrist-replay'].arms[q.id]):q;
      const position=blend(target,t);
      find('.wrist-status').hidden=!midpoint||combined;
      root.querySelectorAll('[data-wrist]').forEach(btn=>btn.setAttribute('aria-pressed',
        !latest&&!combined&&q.id==='left-bent'&&t===1&&midpoint===(btn.dataset.wrist==='midpoint')));
      if(combined||l!=='inward')rise=0;
      const canDrop=!latest&&!combined&&l==='inward'&&!rise&&!midpoint;
      if(!canDrop)drop=0;
      find('.rig-combine').hidden=latest||combined||l!=='inward'||!!rise;
      find('.leg-options').hidden=!canDrop;
      find('.leg-gap').hidden=!drop;
      if(!drop)gap.checked=false;
      root.querySelectorAll('[data-drop]').forEach(btn=>btn.setAttribute('aria-pressed',+btn.dataset.drop===drop));
      let scene;
      if(latest)scene=currentScene(p,position,curved);
      else if(runs[l]&&l!=='wrap')scene=rigBands.simulate(p,position,combined?rigBands.combined:{drop,matchGap:gap.checked});
      else scene=rigPanels.simulate(p,position,l);
      if(!latest&&(l==='inward'||l==='outward')){
        scene=rigBands.shoulders(scene,model.shape(p,position),l==='inward'?-1:1);
      }
      if(combined&&panelCheck.open){
        if(!standingScenes.has(p))standingScenes.set(p,rigBands.simulate(p,model.standing(),rigBands.combined));
        find('.panel-build').textContent=p.label+' · '+(t===0?'Standing':q.label+(t===1?'':' (preview)'));
        find('.panel-compare').innerHTML=compareSpacing(scene,standingScenes.get(p),panelSpacing);
        for(const btn of panelControls)btn.setAttribute('aria-pressed',t===0?btn.dataset.panel==='stand':t===1&&q.id===btn.dataset.panel);
        const results=data['panel-spacing'].byBuild[p.id];
        find('.panel-sample').textContent=`Across ${results.n} recorded poses on this build, the largest change anywhere on the six panels went from ${results.base.peak.worst.toFixed(1)}% to ${results.full.peak.worst.toFixed(1)}%.`;
      }
      const g=model.shape(p,position),direction=axis.checked?g.spine.y:model.Y;
      if(rise)scene=carried.shifted(scene,rigBands.reference(p),rise,direction);
      const test=data['carried-motion'][axis.checked?'alongTorso':'pooled'][4*rise];
      find('.shift-result').textContent=`Closer shoulders · ${test.counts.any} of ${test.n} typical drawings had a harness crossing or fold under this assumption.`;
      const pair=data['fixed-rise']?.find(r=>r.rise===rise&&(!rise||r.axis===(axis.checked?'torso':'pelvis')));
      find('.shift-gear').textContent=pair?`Fixed-size equipment overlapped in ${pair.pivot.any} of ${pair.n} drawings with “Turn only” and ${pair.trunk.any} with “Torso”.${rise?'':" Try half a band and change the direction."}`:'';
      const survey=data['fixed-joint'];
      const key=rise===0?'step':rise===.25?(axis.checked?'quarterTorso':'quarterPelvis'):(axis.checked?'torso':'pelvis');
      const joint=survey?.cases[key];
      if(joint){
        const n=v=>v.toLocaleString('en-GB');
        find('.shift-survey').textContent=`Separate check · Right step on ${n(survey.n)} builds. The waist crossed the body in ${n(joint.pivot.waistBody)}. The blocks overlapped in ${n(joint.pivot.gear)} with Turn only and ${n(joint.trunk.gear)} with Torso.`;
      }
      root.querySelectorAll('[data-rise]').forEach(b=>b.setAttribute('aria-pressed',!latest&&!combined&&+b.dataset.rise===rise));
      const {panels:hits,bands,opposite}=rigBands.inspect(scene);
      const marked=new Set([...hits.body,...hits.self,...hits.other,...bands.body,...bands.self]);
      if(opposite)for(const s of ['L','R'])marked.add(s+' thigh band');
      if(combined&&sizing.open)scene.panels.find(a=>a.name==='L front').color='#ffbc26';
      if(combined&&panelCheck.open)scene.panels.find(a=>a.name==='L back').color='#ffbc26';
      for(const part of [...scene.panels,...scene.zones])if(marked.has(part.name))part.color='#ee3725';
      const inward=l==='inward';
      for(const option of pack.options){
        if(['fit','pivot'].includes(option.value))option.disabled=!inward;
      }
      pack.value=preferred;
      const limited=pack.selectedOptions[0].disabled;
      if(limited)pack.value='trunk';
      const comparing=combined&&panelCheck.open;
      find('.rig-heading').textContent=comparing?'How much does the back panel change?':
        latest&&showBelt?'Does the belt clear the thigh?':'Where does the gear fit?';
      const intro=pack.value==='off'?'Equipment hidden for this view. ':'These small placeholders understate the space in the archived equipment estimate. ';
      find('.rig-intro').textContent=latest&&showBelt?
        'Switch between the two edges to see where the belt curves up. The hip panels stay in place. Drag to turn the model.':
        intro+'Drag to turn or press Play to move from standing. Red marks an overlap or fold.';
      const notice=find('.rig-limited');
      notice.hidden=inward;
      notice.textContent=(limited?'Showing torso motion. ':'')+'Choose Closer shoulders to compare all four rear motions.';
      const size=scaled.checked?1:fixedGear.scale(p);
      if(inward&&!latest&&!reference.has(p))reference.set(p,fixedGear.reference(p));
      const ref=latest?currentRefs.get(p).boxes:reference.get(p),points=inward?fixedGear.sample(scene):null;
      const inspect=id=>fixedGear.inspect(scene,g,ref,points,id,size,rise,direction);
      const blocks=inspect(pack.value);
      const compare=find('.rig-compare');
      compare.hidden=!inward;
      if(inward&&(!playing||performance.now()-lastPreview>=160)){
        lastPreview=performance.now();
        for(const button of compare.querySelectorAll('[data-preview]')){
          const id=button.dataset.preview,selected=id===pack.value;
          const group=selected?blocks:inspect(id);
          button.setAttribute('aria-pressed',selected);
          preview(button,scene,group,fixedGear.measure(ref,points,group,size).rms);
        }
      }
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
      find('.rig-note').textContent=copy[design.value]+(!midpoint&&q.id==='left-bent'&&t===1?
        ' In this pose the drawn left thumb also crosses the torso. The shoulder result is uncertain.':'');
      find('.rig-mass').textContent='· '+p.massKg.toFixed(1)+' kg';
      const replay=data['rig-replay'];
      const sample=data['rig-bands'].byProfile[p.id];
      const actual=(l==='whole'?replay:replay.variants[l])?.overall.sampled;
      if(latest){
        const group=data['belt-joint'].byBuild[p.id],row=group[28],key=curved?'changed':'base';
        find('.rig-replay').textContent=`This build · Harness issues in ${row.flag[key]} of ${group.n} recorded poses.`+
          (pack.value==='pivot'&&!scaled.checked?` Equipment overlaps with Turn only · ${row.gear[key]}.`:'');
      }else if(combined){
        const group=data.combined.byBuild[p.id];
        const row=group[midpoint?'midpoint':'original'];
        const change=row.combined.harness;
        find('.rig-replay').textContent=`This build · Harness issues in ${change.total} of ${group.n} recorded poses, down from ${row.original.harness.total} with the original bands. Cleared ${change.cleared}, added ${change.added}.`+
          (midpoint?` Across all builds this wrist change introduced ${data.combined.sampled.wristChange.harness.added} new issues.`:'')+
          (pack.value==='pivot'&&!scaled.checked?` Equipment overlaps with Turn only · ${row.combined.gear.total}.`:'');
      }else if(drop){
        const replay=data['leg-drop'].byBuild[p.id];
        const version=(drop===.25?'quarter':'half')+(gap.checked?'Matched':'');
        const change=replay[version].harness;
        const surveyPair=data['leg-gap-survey'].either;
        find('.rig-replay').textContent=`Harness alone · ${change.total} of ${replay.n} recorded poses had issues on this build. Compared with the original position, this cleared ${change.cleared} and added ${change.added}. Separate survey · ${surveyPair[version].harness.total.toLocaleString('en-GB')} of ${surveyPair.n.toLocaleString('en-GB')} builds had issues standing or stepping.`;
      }else if(rise){
        find('.rig-replay').textContent=`Waist raised by ${rise*100}% of band height along the ${axis.checked?'torso':'pelvis'} axis. This shift is hypothetical.`;
      }else if(midpoint){
        const row=data['wrist-replay'].byPose[q.id];
        find('.rig-replay').textContent=l==='inward'&&t===1?
          `Across all 13 builds in this pose, ${row.harness.midpoint.total} had harness issues with the wrist midpoint and ${row.harness.original} with the original arms.`:
          'Midpoint preview · Only the current geometry is scored here.';
      }else if(runs[l]){
        const stats=sample[runs[l]].counts;
        const check=study.byProfile[p.id][scaled.checked?'scaled':'fixed'][pack.value];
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
      const legIssue=opposite||bands.body.some(s=>s.endsWith(' thigh band'));
      const detail=legIssue?legAudit.describe(legAudit.inspect(scene)):'';
      const where=[...new Set([...marked].filter(s=>!detail||!s.endsWith(' thigh band')||bands.self.includes(s))
        .map(s=>s.replace(/ [01]$/,'').replace(/^L /,'left ').replace(/^R /,'right ').replace('yoke','shoulder strip')))];
      const status=errors.length?errors.join(' · '):'No crossing detected in this pose';
      result.classList.toggle('issue',!!errors.length);
      result.innerHTML=`<b>${esc(status[0].toUpperCase()+status.slice(1))}</b>
        ${touched.size?`<div>Blocks overlap ${esc([...touched].map(s=>s.replace(/^L /,'left ').replace(/^R /,'right ').toLowerCase()).join(', '))}</div>`:''}
        ${where.length?`<div>${esc(where.join(', '))}</div>`:''}
        ${detail?`<div>${esc(detail)}</div>`:''}
        ${scene.scores.length?`<div>Largest panel edge changes from standing &nbsp; +${max('elongation')}% / −${max('shortening')}%</div>`:''}
        ${drift?'Panel ends moved. ':''}Geometry only. Fit and loads are unverified.`;
      root.querySelectorAll('[data-choice]').forEach(b=>b.setAttribute('aria-pressed',!drop&&!rise&&!midpoint&&b.dataset.choice===design.value));
      root.querySelectorAll('[data-pack]').forEach(b=>b.setAttribute('aria-pressed',inward&&!latest&&!combined&&!midpoint&&!rise&&!drop&&!scaled.checked&&b.dataset.pack===pack.value));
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
    function showElbow(useMidpoint){
      midpoint=useMidpoint;drop=0;
      design.value='inward';pose.value='left-bent';slider.value=100;yaw=3.78;rise=0;
      close=true;zoom.textContent='Full body';zoom.setAttribute('aria-pressed','true');
      change();requestAnimationFrame(()=>canvas.scrollIntoView({block:'center'}));
    }
    find('.rig-example').onclick=()=>showElbow(false);
    sizing.ontoggle=()=>paint(true);
    panelCheck.ontoggle=()=>paint(true);
    for(const button of panelControls)button.onclick=()=>{
      const id=button.dataset.panel;
      if(id!=='stand')pose.value=id;
      slider.value=id==='stand'?0:100;
      yaw=0;preferred='off';midpoint=false;change();
    };
    for(const button of examplesUI)button.onclick=()=>{
      const id=button.dataset.sizePose;
      if(id!=='stand')pose.value=id;
      slider.value=id==='stand'?0:100;
      yaw=Math.PI;midpoint=false;change();
    };
    find('.rig-control').onclick=()=>{design.value='inward';drop=0;change()};
    find('.rig-combine').onclick=()=>{design.value='combined';change()};
    find('#combined-wrist').onchange=()=>{midpoint=find('#combined-wrist').checked;change()};
    gap.onchange=change;
    root.querySelectorAll('[data-drop]').forEach(btn=>btn.onclick=()=>{drop=+btn.dataset.drop;change()});
    root.querySelectorAll('[data-leg]').forEach(btn=>btn.onclick=()=>{
      build.value='heavy';pose.value=btn.dataset.leg;design.value='inward';slider.value=100;
      preferred='off';rise=0;drop=0;axis.checked=false;scaled.checked=false;midpoint=false;
      close=true;yaw=pose.value==='right-step'?2.5:Math.PI;
      zoom.textContent='Full body';zoom.setAttribute('aria-pressed','true');
      drawHands();change();requestAnimationFrame(()=>canvas.scrollIntoView({block:'center'}));
    });
    root.querySelectorAll('[data-wrist]').forEach(btn=>btn.onclick=()=>showElbow(btn.dataset.wrist==='midpoint'));
    find('.wrist-status button').onclick=()=>{midpoint=false;change()};
    find('.rig-rise-example').onclick=()=>{
      midpoint=false;
      build.value='middle';pose.value='right-turn';design.value='inward';
      drawHands();
      slider.value=100;preferred='pivot';rise=.5;axis.checked=false;scaled.checked=false;
      close=true;yaw=1.36;zoom.textContent='Full body';zoom.setAttribute('aria-pressed','true');
      change();requestAnimationFrame(()=>canvas.scrollIntoView({block:'center'}));
    };
    for(const el of [build,design,slider,scaled])el.oninput=change;
    pack.oninput=()=>{preferred=pack.value;change()};
    axis.onchange=()=>{design.value='inward';midpoint=false;change()};
    root.querySelectorAll('[data-pack]').forEach(b=>b.onclick=()=>{design.value='inward';midpoint=false;preferred=b.dataset.pack;scaled.checked=false;rise=0;drop=0;change()});
    root.querySelectorAll('[data-preview]').forEach(b=>b.onclick=()=>{preferred=b.dataset.preview;change()});
    root.querySelectorAll('[data-rise]').forEach(b=>b.onclick=()=>{design.value='inward';midpoint=false;rise=+b.dataset.rise;drop=0;change()});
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
    root.querySelectorAll('[data-choice]').forEach(b=>b.onclick=()=>{rise=0;drop=0;midpoint=false;design.value=b.dataset.choice;change()});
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
      saved={pose:pose.value,build:build.value,slider:slider.value,design:design.value,pack:pack.value,preferred,yaw,close,rise,drop,matchGap:gap.checked,tilt:axis.checked,scaled:scaled.checked,midpoint};
      observer.disconnect();cancelAnimationFrame(request);
    };
  }
  return {mount,blend,settingTable,compareSpacing};
})();
if(typeof module!=='undefined')module.exports=rigView;
