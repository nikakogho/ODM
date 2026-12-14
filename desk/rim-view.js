// Side-by-side close-ups of real triangles from the pose comparison.
const rimView=(()=>{
  const choices=[['stand','Standing'],['right-step','Knee up'],['left-bent','Elbow bent']];
  function panel(data,source){
    const report=data['waist-rims'].sampled,r=report.direct,edges=data['rim-edges'].sampled;
    return `<section id="rims" class="card inset wide comparison-card">
      <div class="line"><h2>What if the panels stop at the belt edges?</h2>${source('waist-rims.md','Study')}</div>
      <p>The gold panels run down from the chest. The blue panels come up from the thighs. Red marks the parts of a panel that cut through the green belt.</p>
      <div class="filters" role="group" aria-label="Waist comparison">
        ${choices.map(([id,name])=>`<button type="button" data-rim="${id}" aria-pressed="${id==='stand'}">${name}</button>`).join('')}
      </div>
      <div class="rim-pair">
        ${['Original','Meet at edges'].map((name,i)=>`<div><b>${name}</b>
          <canvas width="600" height="504" aria-hidden="true"></canvas>
          <span aria-live="polite"></span></div>`).join('')}
      </div>
      <div class="filters" role="group" aria-label="View the belt">
        <button type="button" data-rim-angle="2.45" aria-pressed="true">Front</button>
        <button type="button" data-rim-angle="1.57" aria-pressed="false">Side</button>
        <button type="button" data-rim-angle="0.7" aria-pressed="false">Back</button>
      </div>
      <p class="fine">Middle build. Arms, equipment and decorative bands are hidden. The count includes both sides, even when a panel is out of view.</p>
      <h3>Why keep testing?</h3>
      <p>The new edges cleared the panel-to-belt crossings on all 13 standing builds and all ${report.n.toLocaleString('en-GB')} drawings from two recordings. We found no overlap with the carried equipment blocks in this version.</p>
      <p><b>Other problems remain.</b> ${r.harness.total} drawings still failed a separate harness check. Compared with the original, ${r.harness.cleared} cleared a problem and ${r.harness.added} gained one.</p>
      <details><summary>What happened to the panel lengths?</summary>
        <p>For each pose we found the panel edge that changed most from standing. The new drawing had a larger change in every recorded comparison with the earlier respaced panels.</p>
        <table><thead><tr><th>Drawing</th><th>Median change</th><th>Largest change</th></tr></thead>
        <tbody>${[['full','Respaced original'],['direct','Meet at edges']].map(([k,label])=>
          `<tr><th scope="row">${label}</th><td>${edges[k].peak.median.toFixed(1)}%</td><td>${edges[k].peak.worst.toFixed(1)}%</td></tr>`).join('')}</tbody></table>
        <p>These numbers describe a digital mesh. We have no measurements of actual fabric stretch or fit.</p>
      </details>
    </section>`;
  }
  function draw(tile,scene){
    const belt=waistRims.waist(scene),m=rigModel;
    const parts=[];
    let count=0;
    function mesh(part,color,indices=part.indices,both=false){
      if(!indices.length)return;
      const obj=m.normals({...part,positions:part.positions.map((x,i)=>i%3===1?162+(x-44)*3.75:x*3.75)});
      parts.push({...obj,color,indices});
      if(both)parts.push({...obj,color,indices:indices.slice().reverse(),normals:obj.normals.map(v=>-v)});
    }
    for(const part of scene.body)if(!/ (arm|forearm|hand|thumb)$/.test(part.name))mesh(part,'#c3ced5');
    mesh(belt,'#138878',belt.indices,true);
    for(const part of scene.zones)if(part.name==='Chest'||part.name.endsWith('thigh band'))mesh(part,'#1f4b62');
    for(const panel of scene.panels){
      const hits=new Set(rigAudit.crossingFaces(panel,[belt]));
      if(hits.size)count++;
      const pick=flag=>panel.indices.filter((_,i)=>hits.has(Math.floor(i/3))===flag);
      mesh(panel,panel.family==='upper'?'#ffb730':'#3674ac',pick(false),true);
      mesh(panel,'#e74228',pick(true),true);
    }
    tile.querySelector('span').textContent=count?count+' of 6 panels cross':'No panel crosses';
    const canvas=tile.querySelector('canvas'),{width:w,height:h}=canvas;
    return yaw=>canvas.getContext('2d').putImageData(new ImageData(fitRender.draw(parts,w,h,yaw,.04),w,h),0,0);
  }
  function mount(root,data){
    const p=data['rig-profiles'].profiles.find(p=>p.id==='middle');
    let views,yaw=2.45;
    const paint=()=>views.forEach(draw=>draw(yaw));
    function pose(id){
      const q=id==='stand'?rigModel.standing():data['rig-poses'].poses.find(q=>q.id===id);
      const g=rigModel.shape(p,q),raw=rigPanels.simulate(p,q,'wrap',{iterations:12,...rigBands.combined});
      const base=rigBands.shoulders(rigBands.deform(raw,g,rigBands.combined.taper),g,-1);
      const next=waistRims.build(raw,g,true);
      views=Array.from(root.querySelectorAll('.rim-pair>div'),(tile,i)=>draw(tile,i?next:base));
      paint();
    }
    for(const key of ['rim','rim-angle']){
      const controls=root.querySelectorAll('[data-'+key+']');
      for(const button of controls)button.onclick=()=>{
        for(const other of controls)other.setAttribute('aria-pressed',button===other);
        if(key==='rim')pose(button.dataset.rim);
        else {yaw=+button.dataset.rimAngle;paint()}
      };
    }
    pose('stand');
  }
  return {panel,mount};
})();
