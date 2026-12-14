// Both tiles share one camera and bounding scale. Move only the larger pair.
const packView=(()=>{
  const choices={turned:'Deep',smallest:'Wide',leastDepth:'Flat'};
  function panel(data,source){
    const v=data['block-volume'];
    return `<section class="card inset wide" id="packsize">
      <div class="line"><h2>How much space does the gear take?</h2>${source('block-volume.md','Study')}</div>
      <p>The two blue boxes in the original viewer hold <b>${v.pairLitres.toFixed(1)} litres</b> together. The old drive and power estimates occupy about <b>${v.unionLitres.toFixed(1)} litres</b> before allowing for gaps.</p>
      <div class="pack-comparison">
      <div class="pack-preview">
      <div class="filters" role="group" aria-label="Larger boxes">
        ${Object.entries(choices).map(([key,label])=>`<button data-pack-size="${key}" aria-pressed="${key==='turned'}">${label}</button>`).join('')}
      </div>
      <div class="rim-pair">
        ${['Original','Deep'].map(label=>`<div><b>${label}</b><canvas width="600" height="530" aria-hidden="true"></canvas><span></span></div>`).join('')}
      </div>
      <div class="filters" role="group" aria-label="View equipment on model">
        <button data-pack-pose="stand" aria-pressed="true">Standing</button>
        <button data-pack-pose="bend" aria-pressed="false">Bent elbow</button>
        <button data-pack-pose="side" aria-pressed="false">Side view</button>
      </div>
      </div>
      <div class="pack-options">
      <label class="pack-adjust"><input type="checkbox" checked> Raise the boxes to line up the bottom edges</label>
      <div class="pack-slide">
        <label for="rear-shift">Move the deep boxes back <output for="rear-shift"></output></label>
        <input type="range" min="0" max="${data['pack-rear'].firstMm}" step="1" value="${data['pack-rear'].firstMm}" id="rear-shift">
        <div class="filters pack-motion" role="group" aria-label="Extra movement at 11 mm">
          ${Object.entries({steady:'Fixed',half:'Tilt 0.5°',two:'Tilt 2°',small:'Shift 1 mm',large:'Shift 5 mm'}).map(([key,label])=>`<button data-wobble="${key}" aria-pressed="${key==='steady'}">${label}</button>`).join('')}
        </div>
        <p class="pack-note"></p>
        <p class="fine">Survey models with an overlap, out of 5,428</p>
        ${['Original hip estimate','Extra hip marker'].map(label=>`<div class="pack-series" aria-live="polite"><span>${label}</span><strong></strong><div><i></i></div></div>`).join('')}
      </div>
      <div class="pack-results" aria-live="polite"></div>
      </div>
      </div>
      <div class="pack-mass">
        <label>Wearer <select aria-label="Wearer mass">${Object.keys(data['pack-offset']).map(k=>`<option value="${k}">${k} kg</option>`).join('')}</select></label>
        <span aria-live="polite"></span>
      </div>
      <div class="motion-links">${source('pack-tilt.md','Movement study')}${source('pack-rise.md','Position study')}${source('pack-frames.md','All frames')}${source('pack-offset.md','Mass assumptions')}</div>
      <p class="fine">The larger boxes can hold the estimated pieces as loose rectangular shapes. Working connections, support and real equipment sizes remain unknown. The red highlight marks a crossing in this drawing.</p>
      <a class="link" href="#carried">Compare equipment mass</a>
    </section>`;
  }
  function mount(root,data){
    const p=data['rig-profiles'].profiles.find(v=>v.id==='middle');
    const standing=rigModel.standing(),weights=beltCurve.reference(p);
    const ref=beltFront.prepare(rigPanels.simulate(p,standing,'wrap',{iterations:12,...rigBands.combined}),rigModel.shape(p,standing));
    function build(q){
      const g=rigModel.shape(p,q),base=beltCurve.build(p,q,weights,data['belt-joint'].height);
      const joined=chestRim.join(chestRim.build(base,g),g,'direct');
      return beltFront.change(joined,g,ref,13.5);
    }
    const stand=build(standing),neutral=fixedGear.reference(p,stand);
    const volume=data['block-volume'],options={viewer:{mm:volume.viewerMm,litres:volume.pairLitres},...data['block-fit']};
    let pose='stand',choice='turned';
    const align=root.querySelector('.pack-adjust input');
    const mass=root.querySelector('.pack-mass'),wearer=mass.querySelector('select');
    const slide=root.querySelector('.pack-slide'),shift=slide.querySelector('input'),study=data['pack-rear'];
    let movement='steady';
    const effects=data['pack-tilt'],buttons=slide.querySelectorAll('[data-wobble]');
    for(const button of buttons)button.onclick=()=>{
      movement=button.dataset.wobble;
      if(movement!=='steady')shift.value=study.firstMm;
      render();
    };
    shift.oninput=()=>{movement='steady';render()};
    wearer.onchange=align.onchange=render;
    function render(){
      const q=pose==='stand'?standing:data['rig-poses'].poses.find(q=>q.id==='left-bent');
      const scene=q===standing?stand:build(q);
      const base=packSize.base(p,q,scene,neutral,'pivot');
      const hits={},extra=[];
      const adjustable=choice==='turned'&&align.checked;
      const mm=adjustable?Number(shift.value):0;
      const fixed=movement==='steady',turn=movement==='half'||movement==='two';
      slide.hidden=!adjustable;
      for(const button of buttons)button.setAttribute('aria-pressed',button.dataset.wobble===movement);
      slide.querySelector('.pack-note').textContent=fixed
        ? (mm===study.firstMm?'Try a small tilt or shift. The fixed position alone misses overlaps.':'Choosing a movement returns the boxes to 11 mm.')
        : turn?'The counts include separate tilts both ways around each of three axes. The preview shows the starting position.'
              :'The counts include any shift within the selected distance along each axis. The preview shows the starting position.';
      slide.querySelector('output').textContent=mm+' mm';
      shift.setAttribute('aria-valuetext',mm+' millimetres');
      for(const [i,key] of ['original','alternative'].entries()){
        const row=slide.querySelectorAll('.pack-series')[i],value=fixed?study[key][mm]:effects[key][movement];
        row.querySelector('strong').textContent=value.toLocaleString('en-GB');
        row.querySelector('i').classList.toggle('has-count',value>0);
        row.querySelector('i').style.width=(value/5428*100)+'%';
      }
      for(const [key,v] of Object.entries(options)){
        const boxes=packSize.resize(base,p,v.mm);
        if(align.checked)for(const [i,b] of boxes.entries()){
          const dy=b.half[1]-base[i].half[1];
          b.center=rigModel.add(b.center,rigModel.mul(b.axes[1],dy));
          if(key==='turned')b.center=rigModel.add(b.center,rigModel.mul(b.axes[2],-mm*640/p.stature));
        }
        const items=packSize.inspect(scene,boxes);
        hits[key]=items.some(r=>r.body.length||r.harness.length);
        for(const r of items)for(const obj of carried.meshes(r.box,r.body.length||r.harness.length))
          extra.push({...obj,variant:key});
      }
      const meshes=rigPanels.view({...scene,scores:[],zones:[...scene.zones.filter(rigBands.primary),...extra]});
      const tiles=root.querySelectorAll('.rim-pair>div');
      const angle=pose==='side'?1.48:.55;
      for(const [i,key] of ['viewer',choice].entries()){
        const tile=tiles[i],canvas=tile.querySelector('canvas'),{width:w,height:h}=canvas;
        const parts=meshes.filter(p=>!p.variant||p.variant===key).map(z=>({...z,
          positions:z.positions.map((x,j)=>j%3===1?162+1.32*(x-238):1.32*x)}));
        canvas.getContext('2d').putImageData(new ImageData(fitRender.draw(parts,w,h,angle,.09),w,h),0,0);
        tile.querySelector('b').textContent=(choices[key]||'Original')+' · '+options[key].litres.toFixed(1)+' L';
        tile.querySelector('span').textContent=hits[key]?'Overlap':'No overlap';
        tile.classList.toggle('pack-hit',hits[key]);
      }
      const counts=data['pack-motion'];
      const offset=align.checked?'bottom':'centre';
      const count=k=>(k==='viewer'?counts[k].any:data['pack-height'].recorded[k][offset]).toLocaleString('en-GB');
      const bend=data['pack-height']['left-bent'][choice][offset].toLocaleString('en-GB');
      const deep=choice==='turned',all=data['pack-frames'];
      const full=(adjustable?(fixed?study.replay[mm]:effects.replay[movement]):all.pivot[offset].any).toLocaleString('en-GB');
      const result=adjustable
        ? `<p class="fine">We checked eight poses with two ways of tracking the hips. The second uses an extra marker in three poses. Each count includes both box motions. These are simulated overlaps.</p>
           <p>In the full replay on 13 builds, the boxes overlapped in <b>${full} of ${all.n.toLocaleString('en-GB')}</b> drawings with panel rotation.</p>`
        : deep
        ? `<p>The deep boxes overlapped the body or harness in <b>${full} of ${all.n.toLocaleString('en-GB')}</b> drawings. Most involved the left thigh. Try raising the boxes with the checkbox above.</p>`
        : `<p>Sampling every twelfth frame, the larger boxes overlapped the body or harness in <b>${count(choice)} of ${counts[choice].n.toLocaleString('en-GB')}</b> drawings. The original pair showed <b>${count('viewer')}</b>.</p>`;
      mass.hidden=!deep;
      const d=data['pack-offset'][wearer.value];
      mass.querySelector('span').textContent=adjustable
        ? `Standing model · The combined centre of mass moves up ${d.up.toFixed(1)} mm and back ${(d.fraction*mm).toFixed(1)} mm from the centred deep pair. We assume 35.3 kg in the boxes and 62.1 kg of gear in total.`
        : `Raising the deep boxes would move the combined centre of mass up by about ${Math.round(d.up)} mm in the standing model with 35.3 kg in the boxes and 62.1 kg of gear in total.`;
      root.querySelector('.pack-results').innerHTML=adjustable?result:`${result}
        <p>In the bent-elbow pose, the larger boxes overlapped on <b>${bend} of 5,428</b> survey models.</p>
        <p class="fine">The preview shows the middle build. The counts use 13 builds and ${deep?'all 7,910 complete':'662 sampled'} moments from one climber. Both boxes turn with the back panels.</p>`;
    }
    for(const type of ['size','pose']){
      const options=root.querySelectorAll('[data-pack-'+type+']');
      for(const button of options)button.onclick=()=>{
        for(const other of options)other.setAttribute('aria-pressed',other===button);
        if(type==='size')choice=button.dataset.packSize;
        else pose=button.dataset.packPose;
        render();
      };
    }
    render();
  }
  return {panel,mount};
})();
