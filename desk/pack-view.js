// Both tiles share one camera and bounding scale. Only the equipment volume differs.
const packView=(()=>{
  const choices={turned:'Deep',smallest:'Wide',leastDepth:'Flat'};
  function panel(data,source){
    const v=data['block-volume'];
    return `<section class="card inset wide" id="packsize">
      <div class="line"><h2>How much space does the gear take?</h2>${source('block-volume.md','Study')}</div>
      <p>The two blue boxes in the original viewer hold <b>${v.pairLitres.toFixed(1)} litres</b> together. The old drive and power estimates occupy about <b>${v.unionLitres.toFixed(1)} litres</b> before allowing for gaps.</p>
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
      <label class="pack-adjust"><input type="checkbox"> Align the bottom edges instead of the centres</label>
      <div class="pack-results" aria-live="polite"></div>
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
    align.onchange=render;
    function render(){
      const q=pose==='stand'?standing:data['rig-poses'].poses.find(q=>q.id==='left-bent');
      const scene=q===standing?stand:build(q);
      const base=packSize.base(p,q,scene,neutral,'pivot');
      const hits={},extra=[];
      for(const [key,v] of Object.entries(options)){
        const boxes=packSize.resize(base,p,v.mm);
        if(align.checked)for(const [i,b] of boxes.entries()){
          const dy=b.half[1]-base[i].half[1];
          b.center=rigModel.add(b.center,rigModel.mul(b.axes[1],dy));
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
          positions:z.positions.map((x,j)=>j%3===1?162+1.65*(x-150):1.65*x)}));
        canvas.getContext('2d').putImageData(new ImageData(fitRender.draw(parts,w,h,angle,.09),w,h),0,0);
        tile.querySelector('b').textContent=(choices[key]||'Original')+' · '+options[key].litres.toFixed(1)+' L';
        tile.querySelector('span').textContent=hits[key]?'Overlap':'No overlap';
        tile.classList.toggle('pack-hit',hits[key]);
      }
      const counts=data['pack-motion'];
      const offset=align.checked?'bottom':'centre';
      const count=k=>(k==='viewer'?counts[k].any:data['pack-height'].recorded[k][offset]).toLocaleString('en-GB');
      const bend=data['pack-height']['left-bent'][choice][offset].toLocaleString('en-GB');
      root.querySelector('.pack-results').innerHTML=`<p>In two recorded climbs, the larger boxes crossed the body or harness in <b>${count(choice)} of ${counts[choice].n.toLocaleString('en-GB')}</b> drawings. The original pair showed <b>${count('viewer')}</b>.</p>
        <p>In the bent-elbow pose, the larger boxes overlapped on <b>${bend} of 5,428</b> survey models.</p>
        <p class="fine">The preview shows the middle build. The counts use 13 example builds and 662 moments from one climber. Both boxes turn with the back panels.</p>`;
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
