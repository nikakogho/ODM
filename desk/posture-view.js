// The preview compares space. Static balance was solved separately.
const postureView=(()=>{
  const poses={stand:'Standing','left-bent':'Bent elbow','both-forward':'Arms forward'};
  function panel(data){
    const v=data['posture-side'];
    return `<div id="posture-check">
      <p>Changing posture could not balance the rear boxes across the target range. Moving the same weight to the sides restored balance at rest. The boxes then got in the way of the arms.</p>
      <div class="posture-grid"><div>
        <div class="filters" role="group" aria-label="Example pose">
          ${Object.entries(poses).map(([k,label])=>`<button data-posture="${k}" aria-pressed="${k==='stand'}">${label}</button>`).join('')}
        </div>
        <div class="rim-pair">
          ${['On the back','At the sides'].map(label=>`<div><b>${label}</b>
            <canvas width="540" height="540" aria-hidden="true"></canvas><span></span></div>`).join('')}
        </div>
        <div class="filters" role="group" aria-label="View direction">
          <button data-posture-angle="back" aria-pressed="true">Back</button>
          <button data-posture-angle="side" aria-pressed="false">Side</button>
          <button data-posture-angle="front" aria-pressed="false">Front</button>
        </div>
        <p class="fine" aria-live="polite" data-posture-note></p>
      </div><div class="posture-notes">
        <h3>Balance at rest</h3>
        <p>The side layout balanced in ${v.balanced} of ${v.cases} calculations. We checked seven wearer masses from 60 to 120 kg, 13 body shapes and two estimates of joint position.</p>
        <h3>Room to move</h3>
        <p>The side boxes overlapped the body or harness in <b>${v.counts.turned.crossed} of ${v.counts.turned.drawings} drawings</b>, including all ${v.counts.turned.standing} standing examples. Turning the boxes sideways increased that to ${v.counts.smallest.crossed}.</p>
        <p class="fine">The drawings and balance checks answer separate questions. Neither layout is ready for a climb.</p>
      </div></div></div>`;
  }
  function mount(root,data){
    const p=data['rig-profiles'].profiles.find(v=>v.id==='middle');
    const stand=rigModel.standing(),weights=beltCurve.reference(p,28);
    const ref=beltFront.prepare(rigPanels.simulate(p,stand,'wrap',{iterations:12,resolution:28,...rigBands.combined}),rigModel.shape(p,stand));
    const dims=data['block-fit'].turned.mm;
    let pose='stand',angle='back';
    function render(){
      const q=pose==='stand'?stand:data['rig-poses'].poses.find(v=>v.id===pose);
      const g=rigModel.shape(p,q),base=beltCurve.build(p,q,weights,data['belt-joint'].height,28);
      const joined=chestRim.join(chestRim.build(base,g),g,'direct');
      const scene=beltFront.change(joined,g,ref,13.5);
      const original=carried.boxes(g,'trunk',fixedGear.scale(p));
      const rear=packSize.resize(original,p,dims);
      for(const [i,box] of rear.entries()){
        box.center=rigModel.add(box.center,rigModel.mul(box.axes[1],box.half[1]-original[i].half[1]));
        box.center=rigModel.add(box.center,rigModel.mul(box.axes[2],-11*640/p.stature));
      }
      const side=sideBoxes.make(p,q,dims);
      const yaw={back:.38,side:1.56,front:2.79}[angle];
      const checks=[rear,side].map(volumes=>packSize.inspect(scene,volumes));
      const hit=r=>!!(r.body.length||r.harness.length);
      const objects=checks.flatMap((items,i)=>items.flatMap(r=>
        carried.meshes(r.box,hit(r)).map(part=>({...part,layoutIndex:i}))));
      const mesh=rigPanels.view({...scene,scores:[],zones:[...scene.zones.filter(rigBands.primary),...objects]});
      for(const [i,overlaps] of checks.entries()){
        const tile=root.querySelectorAll('.rim-pair>div')[i],canvas=tile.querySelector('canvas');
        const parts=mesh.filter(z=>z.layoutIndex===undefined||z.layoutIndex===i);
        const {width:w,height:h}=canvas;
        canvas.getContext('2d').putImageData(new ImageData(fitRender.draw(parts,w,h,yaw,.08),w,h),0,0);
        tile.querySelector('span').textContent=overlaps.some(hit)?'Overlap':'No overlap';
        tile.classList.toggle('crossed',overlaps.some(hit));
      }
      root.querySelector('[data-posture-note]').textContent='Red marks boxes that overlap the body or harness in this pose. The preview uses the middle body shape.';
      for(const b of root.querySelectorAll('[data-posture]'))b.setAttribute('aria-pressed',b.dataset.posture===pose);
      for(const b of root.querySelectorAll('[data-posture-angle]'))b.setAttribute('aria-pressed',b.dataset.postureAngle===angle);
    }
    for(const b of root.querySelectorAll('[data-posture]'))b.onclick=()=>{pose=b.dataset.posture;render()};
    for(const b of root.querySelectorAll('[data-posture-angle]'))b.onclick=()=>{angle=b.dataset.postureAngle;render()};
    render();
  }
  return {panel,mount};
})();
if(typeof module!=='undefined')module.exports=postureView;
