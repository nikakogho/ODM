const dividedView=(()=>{
  const bar=(label,mm,max)=>`<div class="offset-row"><div><span>${label}</span>
    <b>${(mm/10).toFixed(1)} cm</b></div><svg aria-hidden="true" width="100%" height="9"><rect rx="3" width="${100*mm/max}%" height="9"/></svg></div>`;
  function pair(data){
    const v=data['pair-clearance'];
    return `<div id="pair-check">
      <div><p><strong>All ${v.count} size changes still left the load too far back.</strong> We shrank one equipment category at a time by 5% or 10% in each direction. The weight stayed the same.</p>
      <p class="fine">We checked ${v.frames.toLocaleString('en-GB')} frames from two climbs on the short model. Each change missed the balance requirement at 60 kg. These are estimates from drawings.</p></div>
      <div class="offset-bars"><h3>What fit on its own?</h3>
      <p>The 10% smaller battery box cleared the body and harness. It took up space the other electronics needed.</p>
      <p>The smaller limiter and gear pairs still crossed the moving surfaces.</p></div>
    </div>`;
  }
  function flank(data){
    const v=data['flank-report'],limit=Math.max(...v.limits.filter(r=>r.kg===60).map(r=>-r.minDepthMm));
    return `<div id="flank-check">
      <div><p><strong>The load still sits too far back.</strong> We let smaller boxes sit beside the waist and checked ${v.frames.toLocaleString('en-GB')} frames from two climbs. Even the wider layout missed the balance requirement on the short model at 60 kg.</p>
      <p>The boxes representing the two limiters deserve a closer look. Reducing each dimension by 5% changed the result from ruled out to uncertain. The later test above checked the full surfaces.</p></div>
      <div class="offset-bars"><h3>How far behind the waist?</h3>
      ${bar('Load sits at least',v.offset,v.offset)}
      ${bar('Balance allows at most',limit,v.offset)}
      <p class="fine">Estimated upper load centre for the original box sizes. Both bars use the 60 kg model and the more forgiving joint position.</p></div>
    </div>`;
  }
  function lateral(data){
    const v=data['lateral-report'];
    const light=v.limits.filter(r=>r.kg===60);
    const limit=Math.max(...light.map(r=>-r.minDepthMm));
    const max=Math.max(limit,v.rearOffset);
    return `<div id="lateral-check">
      <div><p><strong>The load still sits too far back on the short model.</strong>
      We let each pair move apart and checked ${v.frames.toLocaleString('en-GB')} frames from two climbs.
      At most ${v.front.toFixed(1)} kg of the ${v.mass.toFixed(1)} kg upper load could go in front.</p>
      <p class="fine">The short model failed all ${v.excluded} balance checks across seven wearer masses. The middle-height result was inconclusive.</p></div>
      <div class="offset-bars"><h3>How far behind the waist?</h3>
      ${bar('Load sits at least',v.rearOffset,max)}
      ${bar('Balance allows at most',limit,max)}
      <p class="fine">Estimated centre of the upper load at 60 kg wearer mass, using the more forgiving of two joint positions.</p></div>
    </div>`;
  }
  function panel(data){
    const v=data['divided-report'];
    return `<div id="divided-check">
      <p>Splitting the two big boxes into 17 smaller volumes kept the model balanced at rest. During a climb, the hands and thighs moved into space the equipment needed.</p>
      <div class="posture-grid"><div>
        <div class="rim-pair">
          ${['Standing','Climbing'].map(label=>`<div><b>${label}</b>
            <canvas width="570" height="590" aria-hidden="true"></canvas><span></span></div>`).join('')}
        </div>
        <div class="filters" role="group" aria-label="Equipment view">
          <button data-divided="front" aria-pressed="true">Front</button>
          <button data-divided="side" aria-pressed="false">Side</button>
          <button data-divided="back" aria-pressed="false">Back</button>
        </div>
        <p class="fine" data-divided-note aria-live="polite"></p>
      </div><div class="posture-notes">
        <h3>Where the space ran out</h3>
        <p>We used 13 body shapes and 17 poses to find space. All ${v.selection.drawings} drawings cleared the equipment.</p>
        <p>When we replayed two recorded climbs, <b>${v.sample.overlap} of ${v.sample.drawings.toLocaleString('en-GB')} sampled drawings</b> showed an overlap. It happened on all 13 shapes.</p>
        <h3>What the balance check tells us</h3>
        <p>The model balanced at rest in all ${v.balanced} checks across seven wearer masses. The smallest gap to the wall was ${v.gap.toFixed(1)} mm.</p>
        <p class="fine">This is a virtual space study. The marks show overlap in the drawing. The equipment shapes and weights are estimates.</p>
      </div></div>
    </div>`;
  }
  function mount(root,data){
    const v=data['divided-report'];
    const p=data['rig-profiles'].profiles.find(r=>r.id===v.example.profile);
    const stand=rigModel.standing(),weights=beltCurve.reference(p,28);
    const ref=beltFront.prepare(rigPanels.simulate(p,stand,'wrap',{iterations:12,resolution:28,...rigBands.combined}),rigModel.shape(p,stand));
    const tiles=root.querySelectorAll('.rim-pair>div');
    const scenes=[stand,v.example.pose].map((q,index)=>{
      const g=rigModel.shape(p,q),base=beltCurve.build(p,q,weights,data['belt-joint'].height,28);
      const joined=chestRim.join(chestRim.build(base,g),g,'direct');
      const scene=beltFront.change(joined,g,ref,13.5);
      const volumes=dividedBoxes.boxes(p,q,v.items),hits=packSize.inspect(scene,volumes);
      const crosses=r=>!!(r.body.length||r.harness.length);
      const objects=hits.flatMap(r=>carried.meshes(r.box,crosses(r)));
      const count=hits.filter(crosses).length;
      tiles[index].querySelector('span').textContent=count?`${count} volumes overlap`:'No overlap';
      tiles[index].classList.toggle('crossed',count>0);
      return rigPanels.view({...scene,scores:[],zones:[...scene.zones.filter(rigBands.primary),...objects]});
    });
    function render(view){
      const yaw={front:2.81,side:1.49,back:.35}[view];
      for(const [i,parts] of scenes.entries()){
        const canvas=tiles[i].querySelector('canvas'),{width:w,height:h}=canvas;
        canvas.getContext('2d').putImageData(new ImageData(fitRender.draw(parts,w,h,yaw,.09),w,h),0,0);
      }
      for(const b of root.querySelectorAll('[data-divided]'))b.setAttribute('aria-pressed',b.dataset.divided===view);
      root.querySelector('[data-divided-note]').textContent=view==='back'?
        'The overlaps in this frame are on the front. Turn the model to see them.':
        'Red marks volumes crossed by a hand or forearm. Both drawings show the same body shape and equipment.';
    }
    for(const b of root.querySelectorAll('[data-divided]'))b.onclick=()=>render(b.dataset.divided);
    render('front');
  }
  return {panel,lateral,flank,pair,mount};
})();
if(typeof module!=='undefined')module.exports=dividedView;
