// Orthographic view of the archived finite segments. No assumed body or part volumes.
function mountClearance(root, data, kg, onMass) {
  const q = selector => root.querySelector(selector);
  const masses = data.by_mass.map(row => +row.equipment_kg.toFixed(3));
  const nearest = rows => rows.reduce((a,b)=>a.proxy.distance_m<=b.proxy.distance_m?a:b);
  let layout, scene, radius=0, target='proxy', rotation, tilt, view='Angle', drag, mode='moved';
  const mm = v => (v*1000).toFixed(1);
  const options = values => values.map(v=>`<option value="${v}">${v}</option>`).join('');
  root.innerHTML=`<div class="viz-head line"><h2>Where do the lines come closest?</h2>
    <div class="filters"><button data-pose="scenes">Centred</button><button data-pose="moved">Off centre</button></div></div>
    <div class="viz-grid"><div class="projection">
      <div class="viz-tools">${['Angle','Front','Side','Detail'].map(v=>`<button data-view="${v}">${v}</button>`).join('')}</div>
      <svg viewBox="0 0 520 316" role="img" tabindex="0" aria-label="Virtual geometry. Drag or use arrow keys to rotate."></svg>
      <div class="viz-legend"><span>Support line</span><span>Side path</span><span>Wall point</span></div>
    </div>
    <div class="viz-panel">
      <div class="line viz-inputs"><label>Equipment · kg<select id="scene-kg">${options(masses)}</select></label>
      <label>Sum of radii · mm<select id="scene-radius">${options(data.hypothetical_combined_radii_mm)}</select></label></div>
      <div class="viz-values">${[['proxy','Side path'],['point','Wall point']].map(([id,label])=>`<button data-target="${id}">${label}<strong></strong></button>`).join('')}</div>
      <div id="viz-status" role="status"></div>
      <div class="line fine"><b>Explore the nine poses</b><button class="link" data-closest>Closest of ${data.stats.unique_scenes} ${icon('arrow')}</button></div>
      <div id="pose-matrix"></div>
    </div></div>
    <div class="viz-note"><b></b> <span></span> Straight paths and thicknesses are hypothetical. The 10 mm reference comes from an earlier model. Physical clearance is unknown.
    ${source('contact-clearance.md','Centred study')} · ${source('relative-clearance.md','Off-centre study')}</div>`;
  const svg=q('svg[role="img"]');
  const coord=(p)=>p.map(v=>v.toFixed(2)).join(',');
  function draw(){
    const active=scene[target];
    const centre=active.line_xyz.map((v,i)=>(v+active.route_xyz[i])/2);
    const transform=([x,y,z])=>{
      const depth=z*Math.cos(rotation)-x*Math.sin(rotation);
      return [x*Math.cos(rotation)+z*Math.sin(rotation),-y*Math.cos(tilt)-depth*Math.sin(tilt)];
    };
    const points=[...scene.lines,...scene.routes].flat().map(transform);
    const extent=[0,1].map(i=>{
      const a=points.map(p=>p[i]);
      return [Math.min(...a),Math.max(...a)];
    });
    const detail=view==='Detail';
    const mid=detail?transform(centre):extent.map(([a,b])=>(a+b)/2);
    const scale=detail?Math.min(2800,150/active.distance_m):Math.min(...extent.map(([a,b],i)=>(i?260:390)/(b-a)));
    const project=p=>transform(p).map((v,i)=>(v-mid[i])*scale+(i?154:260));
    const path=(a,b,color,width=1,dash='')=>`<polyline points="${coord(project(a))} ${coord(project(b))}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-dasharray="${dash||'none'}"/>`;
    const dot=(p,r,color,fill='#102638')=>{
      const [x,y]=project(p);
      return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${color}" stroke-width="2"/>`;
    };
    const first=scene.routes[0][1][1]-.12, end=scene.height_m+.1;
    let g='';
    for(let i=-6;i<=6;i++)g+=path([i/10,first,0],[i/10,end,0],'#2b495f',.75);
    for(let y=first;y<=end;y+=.1)g+=path([-.6,y,0],[.6,y,0],'#2b495f',.75);
    scene.routes.forEach(([a,b],i)=>{
      const lit=i===active.route;
      g+=path(a,b,lit?'#82ebd5':'#629a9e',lit?3:2,'7 5')+dot(b,lit?5:4,'#e0f0ff',lit?'#e0f0ff':'#142d42');
    });
    scene.lines.forEach(([a,b],i)=>{
      const color=i===active.line?'#ff9460':'#ce7953';
      g+=path(a,b,color,3)+dot(a,4,color)+dot(b,4,color);
    });
    const a=active.line_xyz, b=active.route_xyz;
    g+=path(a,b,'#fff',2)+dot(a,3,'#ffac7f','#ff8d59')+dot(b,3,'#98ffe7','#82ebd5');
    const [x,y]=project(centre);
    const outward=x>260?1:-1;
    const sign=Math.abs(x-260)<138?outward:-outward;
    const tx=Math.min(462,Math.max(58,x+sign*107)),ty=y>165?y-55:y+55;
    g+=`<circle cx="${x}" cy="${y}" r="12" stroke="#fff" stroke-opacity=".65" fill="none"/>
      <path d="M${x+sign*10} ${y} L${tx} ${ty}" stroke="#fff" stroke-dasharray="3 3"/>
      <rect x="${tx-55}" y="${ty-15}" width="110" height="30" rx="6" fill="#fff"/>
      <text x="${tx}" y="${ty+6}" text-anchor="middle" font-size="17" font-weight="650" fill="#102638">${mm(active.distance_m)} mm</text>`;
    svg.innerHTML=g;
    root.querySelectorAll('[data-view]').forEach(el=>el.setAttribute('aria-pressed',view===el.dataset.view));
  }
  function angle(name){
    view=name;
    rotation=({Angle:.72,Front:0,Side:Math.PI/2,Detail:target==='proxy'?.25:1.18})[name];
    tilt=name==='Angle'?.28:0;
    draw();
  }
  function update(){
    root.querySelectorAll('[data-pose]').forEach(el=>el.setAttribute('aria-pressed',mode===el.dataset.pose));
    const gap=scene[target].distance_m*1000-radius;
    const short=gap<data.historical_gap_mm;
    const status=q('#viz-status');
    status.classList.toggle('short',short);
    status.textContent=`${gap.toFixed(1)} mm after thickness · ${gap<=0?'Envelopes touch or overlap':short?'Below':'Above'}${gap>0?' the 10 mm reference':''}`;
    root.querySelectorAll('[data-target]').forEach(el=>{
      const key=el.dataset.target;
      el.setAttribute('aria-pressed',target===key);
      el.querySelector('strong').textContent=mm(scene[key].distance_m)+' mm';
    });
    const unique=key=>[...new Set(layout.scenes.map(s=>s[key]))].sort((a,b)=>a-b);
    const rises=unique('rise_m');
    q('#pose-matrix').innerHTML=`<span>Height ↓</span>${rises.map(r=>`<span>+${1000*r} mm</span>`).join('')}`+
      unique('height_m').map(h=>`<span>${h.toFixed(2)} m</span>`+rises.map(r=>{
        const s=layout.scenes.find(p=>p.height_m===h&&p.rise_m===r);
        const gap=s[target].distance_m*1000-radius;
        return `<button data-scene="${layout.scenes.indexOf(s)}" aria-pressed="${s===scene}" class="${gap<data.historical_gap_mm?'short':''}"
        aria-label="Height ${h} m, rise ${1000*r} mm, gap ${gap.toFixed(1)} mm">${gap.toFixed(1)}</button>`;
      }).join('')).join('');
    const moved=mode==='moved';
    const row=(moved?data.displaced.by_radius:data.stats.by_scene).find(s=>s.combined_radius_mm===radius);
    q('.viz-note b').textContent=moved?
      `${scene.surrogate_kg} kg surrogate · ${scene.offset_mm} mm mass shift · ${mm(scene.baseline_m)} mm centred side path distance.`:
      'The centred geometry is the same for both surrogate masses.';
    q('.viz-note span').textContent=(moved?
      `Each cell shows the closest side path case for that pose. ${row.proxy_gap_shortfall} of ${data.displaced.cases.toLocaleString('en-GB')} shifted cases fell below 10 mm for side paths, up from ${row.matched_centred_shortfalls} matched centred cases.`:
      `Of ${data.stats.unique_scenes} centred scenes, ${row.proxy_gap_shortfall} fell below 10 mm for side paths and ${row.point_gap_shortfall} for wall points at this thickness.`)+' The grid shows gaps in mm by anchor height and rise.';
    if(view==='Detail')angle(view);else draw();
  }
  function choose(value){
    layout={scenes:data.by_mass[masses.indexOf(value)][mode]};
    q('#scene-kg').value=value;
    scene=nearest(layout.scenes);
    target='proxy';
    angle('Angle');
    update();
  }
  root.onclick=e=>{
    const btn=e.target.closest('button');
    if(!btn)return;
    const d=btn.dataset;
    if(d.pose){
      mode=d.pose;
      layout={scenes:data.by_mass[masses.indexOf(+q('#scene-kg').value)][mode]};
      scene=layout.scenes.find(s=>s.height_m===scene.height_m&&s.rise_m===scene.rise_m);
      update();
    }
    if(d.view)angle(d.view);
    if(d.target){target=d.target;update()}
    if('closest'in d){
      const best=nearest(data.by_mass.map(row=>nearest(row[mode])));
      const i=data.by_mass.findIndex(row=>row[mode].includes(best));
      choose(masses[i]);onMass(masses[i]);
    }
    if('scene'in d){
      scene=layout.scenes[+d.scene];update();
      q('#pose-matrix [aria-pressed="true"]').focus({preventScroll:true});
    }
  };
  q('#scene-radius').onchange=e=>{radius=+e.target.value;update()};
  q('#scene-kg').onchange=e=>{choose(+e.target.value);onMass(+e.target.value)};
  function turn(dx,dy){
    view='Custom';rotation+=dx;tilt=Math.min(1.4,Math.max(-1.4,tilt+dy));draw();
  }
  svg.onkeydown=e=>{
    const d={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,.12],ArrowDown:[0,-.12]}[e.key];
    if(d){e.preventDefault();turn(...d)}
  };
  svg.onpointerdown=e=>{
    svg.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY];
  };
  svg.onpointermove=e=>{
    if(!drag)return;
    turn((e.clientX-drag[0])*.012,(drag[1]-e.clientY)*.012);
    drag=[e.clientX,e.clientY];
  };
  svg.onlostpointercapture=()=>{drag=null};
  choose(kg);
  return choose;
}
