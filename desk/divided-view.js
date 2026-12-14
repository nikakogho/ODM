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
  function packed(data){
    const v=data['packed-results'];
    return `<div id="packed-check">
      <p>We raised the battery and rearranged the three pairs beside it. On the short 60 kg model, the new layout cleared ${v.frames.toLocaleString('en-GB')} movement drawings and balanced in a separate static test.</p>
      <div class="posture-grid"><div>
        <div class="rim-pair">
          ${['Earlier layout','New layout'].map(label=>`<div><b>${label}</b>
            <canvas width="570" height="590" aria-hidden="true"></canvas><span></span></div>`).join('')}
        </div>
        <div class="filters" role="group" aria-label="Short model view">
          ${['Back','Side','Front'].map(view=>`<button data-divided="${view.toLowerCase()}">${view}</button>`).join('')}
        </div>
        <p class="fine" data-divided-note aria-live="polite"></p>
      </div><div class="posture-notes">
        <h3>How much room for adjustment?</h3>
        <p>We tried nine wall contact positions with each weight estimate. Both contacts need to carry at least 10% of the wall force.</p>
        <table><thead><tr><th>Estimate</th><th>Balanced</th><th>Best split</th></tr></thead><tbody>
          ${v.rows.map((r,i)=>`<tr><td>${i?'Heavier':'Lighter'}</td><td>${r.solutions} of ${r.samples}</td><td>${(r.best*100).toFixed(2)}%</td></tr>`).join('')}
        </tbody></table>
        <p class="fine">The last column shows the weaker contact. We used the hip reference and put the remaining upper weight near the front boxes. Moving it to the waist ruled out both cases.</p>
        <p><b>No climb tested yet with this layout.</b> The heavier case barely clears the cutoff.</p>
      </div></div>
    </div>`;
  }
  function adjust(data){
    const v=data['adjust-results'];
    return `<div id="adjust-check">
      <p>The close setting leaves room for the short model. See what happens when a broader model wears the same gear.</p>
      <div class="posture-grid"><div>
        <div class="rim-pair">
          ${['Close setting','Moved back'].map(label=>`<div><b>${label}</b>
            <canvas width="570" height="590" aria-hidden="true"></canvas><span></span></div>`).join('')}
        </div>
        <div class="filters" role="group" aria-label="Adjustment view">
          ${['Back','Side','Front'].map(view=>`<button data-divided="${view.toLowerCase()}">${view}</button>`).join('')}
        </div>
        <p class="fine" data-divided-note aria-live="polite"></p>
      </div><div class="posture-notes">
        <h3>Moving back clears the body</h3>
        <p>With the close setting, the gear overlaps both broader models in every recorded pose. Moving each group back by ${Math.min(...Object.values(v.offsets))} to ${Math.max(...Object.values(v.offsets))} mm cleared all ${v.frames.toLocaleString('en-GB')} movement drawings across three shapes.</p>
        <h3>Balance is still open</h3>
        <p>This earlier close setting fell short at 60 kg when we restricted the wall contacts to the movement allowed in the climb simulation.</p>
        <p class="fine">We kept the unplaced weight near the front boxes for this comparison. The drawings show clearance only.</p>
      </div></div>
    </div>`;
  }
  function rear(data){
    const v=data['rear-results'];
    return `<div id="rear-check">
      <div class="posture-grid"><div>
        <div class="rim-pair">
          ${['Previous','Rear boxes moved'].map(label=>`<div><b>${label}</b>
            <canvas width="570" height="590" aria-hidden="true"></canvas><span></span></div>`).join('')}
        </div>
        <div class="filters" role="group" aria-label="Rear layout view">
          ${['Back','Side','Front'].map(view=>`<button data-divided="${view.toLowerCase()}">${view}</button>`).join('')}
        </div>
        <p class="fine" data-divided-note aria-live="polite"></p>
      </div><div class="posture-notes">
        <h3>What changed?</h3>
        <p>The four front boxes stayed put. Repositioning the seven rear boxes gave <b>one balance solution in ${v.trials} trials</b> on the short 60 kg model. The revised layout cleared ${v.frames.toLocaleString('en-GB')} movement drawings.</p>
        <h3>Why it still falls short</h3>
        <p>The model allowed boxes to touch and put the last ${v.extra} kg as far forward and high as possible. The lighter contact carried ${(v.share*100).toFixed(2)}% of wall force, just above the 10% cutoff.</p>
        <p class="fine">No layout in the search balanced when the missing weight stayed behind the front edge of the boxes. A full layout is still open.</p>
      </div></div>
    </div>`;
  }
  function cargo(data,revised=false){
    const v=data[revised?'front-recheck':'cargo-results'],num=n=>n.toLocaleString('en-GB');
    return `<div id="${revised?'front':'cargo'}-check">
      <div class="posture-grid"><div>
        <div class="rim-pair">
          ${(revised?['Original','Revised']:['Front and back','All behind']).map(label=>`<div><b>${label}</b>
            <canvas width="570" height="590" aria-hidden="true"></canvas><span></span></div>`).join('')}
        </div>
        <div class="filters" role="group" aria-label="Load position view">
          ${['Side','Front','Back'].map(view=>`<button data-divided="${view.toLowerCase()}">${view}</button>`).join('')}
        </div>
        <p class="fine" data-divided-note aria-live="polite"></p>
      </div><div class="posture-notes">
        ${revised?`<h3>The hands now clear the boxes</h3>
        <p>We moved the large battery box behind the body and kept four smaller boxes in front. Two revised layouts had <b>no detected overlap in ${num(v.frames)} drawings</b> across three body shapes.</p>
        <h3>Still too far back at 60 kg</h3>
        <p>The upper load centre sits at least ${(-v.best).toFixed(1)} mm behind the waist. The short model allows at most ${(-v.limit).toFixed(1)} mm. That leaves <b>${(v.limit-v.best).toFixed(1)} mm to recover</b> even with the most favourable weight estimate.</p>
        <p class="fine">The gap between boxes is only ${v.gap} mm in the revised drawing. Sizes are estimates. Fit and balance remain unverified.</p>`:`
        <h3>Where do the hands go?</h3>
        <p>Both hands pass through the red box in this drawing. Across three body shapes and two recorded climbs, the first layout had overlaps in <b>${num(v.overlaps[0])} of ${num(v.frames)} drawings</b>.</p>
        <h3>Why the second layout fails</h3>
        <p>Moving all 11 boxes behind the body left ${num(v.overlaps[1])} crossings. Even with the missing upper weight placed as far forward as possible, the load centre was at least <b>${(-v.best/10).toFixed(1)} cm behind the waist</b>. The most generous balance check allowed ${(-v.limit/10).toFixed(1)} cm.</p>
        <p class="fine">These are estimates for part of the 40 kg load. Other placements remain open.</p>`}
      </div></div>
    </div>`;
  }
  function slides(data){
    const v=data['slide-ranges'],rows=Object.values(v.rows);
    return `<div id="slide-check"><div class="posture-grid"><div>
      <label>Body shape
        <select>${data['rig-profiles'].profiles.map(p=>`<option value="${p.id}">${p.label}</option>`).join('')}</select>
      </label>
      <div class="rim-pair">${['Standing','Climbing pose'].map(v=>`<div><b>${v}</b>
        <canvas width="570" height="590" aria-hidden="true"></canvas><span></span></div>`).join('')}</div>
      <div class="filters" role="group" aria-label="Movement comparison">
        ${['Front','Side','Back'].map(v=>`<button data-divided="${v.toLowerCase()}">${v}</button>`).join('')}
      </div>
      <p class="fine" data-divided-note aria-live="polite"></p>
    </div><div class="posture-notes">
      <h3>What changed at 30 kg?</h3>
      <p>Moving the front and back separately worked at rest for ${v.simple} of ${rows.length} shapes. Changing the spacing of individual groups gave us two layouts that covered all ${rows.length}.</p>
      <p>We checked 17 poses, then replayed movement from two recorded climbs. Across those clips, <b>every shape had an overlap</b> in some of the ${rows[0].frames} sampled frames.</p>
      <p>Red marks an overlap. These drawings check space during movement. Balance was tested separately at rest.</p>
    </div></div></div>`;
  }
  function lighter(data){
    const report=data['light-balance'],rows=report.rows.filter(r=>r.placed===Math.max(...report.rows.map(v=>v.placed)));
    return `<div id="light-check"><div class="posture-grid"><div>
      <label>Compare the short model with
        <select>${data['rig-profiles'].profiles.filter(p=>p.id!=='short').map(p=>`<option value="${p.id}" ${p.id==='light'?'selected':''}>${p.label}</option>`).join('')}</select>
      </label>
      <div class="rim-pair">${['Short model','Comparison'].map(v=>`<div><b>${v}</b>
        <canvas width="570" height="590" aria-hidden="true"></canvas><span></span></div>`).join('')}</div>
      <div class="filters" role="group" aria-label="Compare shapes">
        ${['Back','Side','Front'].map(v=>`<button data-divided="${v.toLowerCase()}">${v}</button>`).join('')}
      </div>
      <p class="fine" data-divided-note aria-live="polite"></p>
    </div><div class="posture-notes">
      <h3>Balance at rest</h3>
      <p>We kept 24 kg on the upper body and reduced the simulated load below. The table shows the short 60 kg model with the heavier gearbox estimate.</p>
      <table><thead><tr><th>Gear</th><th>Below</th><th>Balanced settings</th></tr></thead>
        <tbody>${rows.map(r=>`<tr><td>${r.gear} kg</td><td>${r.gear-24} kg</td><td><b>${r.found} of ${report.settings}</b></td></tr>`).join('')}</tbody></table>
      <p>We recalculated the starting line lengths for each load. The 30 kg case still needs a complete parts estimate and a motion test.</p>
    </div></div></div>`;
  }
  function mount(root,data,compare=false,source='cargo-results'){
    const v=data[compare?source:'divided-report'];
    const light=source==='light-balance',stand=rigModel.standing(),select=root.querySelector('select');
    const slide=source==='slide-ranges'?v.rows[select.value]:null;
    const shapes=slide?[select.value,select.value]:light?['short',select.value]:[v.example.profile,v.example.profile];
    const poses=slide?[stand,slide.pose]:light?[stand,stand]:[compare?v.example.pose:stand,v.example.pose];
    const moved=slide&&data['packed-results'].items[1].map(b=>({...b,
      centre:b.centre.map((x,i)=>i===2?x+v.presets[slide.setting][b.key]:x)}));
    const tiles=root.querySelectorAll('.rim-pair>div');
    const scenes=poses.map((q,index)=>{
      const p=data['rig-profiles'].profiles.find(r=>r.id===shapes[index]),weights=beltCurve.reference(p,28);
      const ref=beltFront.prepare(rigPanels.simulate(p,stand,'wrap',{iterations:12,resolution:28,...rigBands.combined}),rigModel.shape(p,stand));
      const g=rigModel.shape(p,q),base=beltCurve.build(p,q,weights,data['belt-joint'].height,28);
      const joined=chestRim.join(chestRim.build(base,g),g,'direct');
      const scene=beltFront.change(joined,g,ref,13.5);
      const volumes=dividedBoxes.boxes(p,q,slide?moved:light?data['packed-results'].items[1]:compare?v.items[index]:v.items),hits=packSize.inspect(scene,volumes);
      const crosses=r=>!!(r.body.length||r.harness.length);
      const objects=hits.flatMap(r=>carried.meshes(r.box,crosses(r)));
      const count=hits.filter(crosses).length;
      tiles[index].querySelector('span').textContent=count?(count===1?'1 box overlaps':`${count} volumes overlap`):'No overlap';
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
      root.querySelector('[data-divided-note]').textContent=slide?
        `Layout ${slide.setting} · Overlap in ${slide.count} of ${slide.frames} frames. First shown at frame ${slide.first[1]} of clip ${slide.first[0]}.`:light?
        `Red marks overlaps in standing. On this shape, sliding the assembly up, down or in depth cannot clear all 17 poses while meeting the 30 kg balance check.`:source==='packed-results'?
        'Same pose on the short model. Both layouts clear the body here. Only the new one met the balance check with both weight estimates.':compare?
        'Same climbing pose and load. Red shows where the body and gear overlap.':view==='back'?
        'The overlaps in this frame are on the front. Turn the model to see them.':
        'Red marks volumes crossed by a hand or forearm. Both drawings show the same body shape and equipment.';
    }
    for(const b of root.querySelectorAll('[data-divided]'))b.onclick=()=>render(b.dataset.divided);
    if(light||slide)select.onchange=()=>mount(root,data,true,source);
    render(slide?'front':light?(root.querySelector('[data-divided][aria-pressed="true"]')?.dataset.divided||'back'):
      ['rear-results','adjust-results','packed-results'].includes(source)?'back':compare?'side':'front');
  }
  return {slides,lighter,packed,adjust,rear,cargo,panel,lateral,flank,pair,mount};
})();
if(typeof module!=='undefined')module.exports=dividedView;
