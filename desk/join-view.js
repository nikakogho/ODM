// A section through a particular endpoint and its matched waist point.
// Keep the same plane on both drawings and measure offsets in 3D.
const joinView=(()=>{
  const poses=[['stand','Standing'],['left-step','Left knee up'],['right-step','Right knee up']];
  function panel(data,source){
    const sample=data['waist-ring'].sampled,count=n=>n.toLocaleString('en-GB');
    return `<section id="joins" class="card inset wide comparison-card">
      <div class="line"><h2>Where the front panel meets the waist</h2>${source('band-joins.md','Study')}</div>
      <p>The model drew the belt and the panel separately. When the torso bent, the belt could move away from the panel end. Now we can draw both through the same points.</p>
      <div class="filters" role="group" aria-label="Pose for the waist close-up">
        ${poses.map(([k,name])=>`<button type="button" data-join="${k}" aria-pressed="${k==='right-step'}">${name}</button>`).join('')}
      </div>
      <div class="join-detail" aria-live="polite"></div>
      <p class="fine">Side slice of the shorter build’s right front panel. The gold dot marks the panel end. The green circle marks the same point on the belt in each pose. Distances use drawing units, with 640 for a full body height.</p>
      <h3>What changed across both recordings?</h3>
      <p>In ${count(sample.base.drift.nonzero)} of ${count(sample.n)} drawings, at least one upper panel end shifted relative to the belt. That fell to ${sample.middle.drift.nonzero} with an extra row of belt points and ${sample.shared.drift.nonzero} when the row followed the panel edges.</p>
      <p><b>The surfaces still cross.</b> With shared edges, upper panels crossed the belt in ${count(sample.shared.upper.total)} drawings. Hip panels did so in ${count(sample.shared.hip.total)}. The lines here show one spot on a virtual model. Physical fit remains unknown.</p>
    </section>`;
  }
  function draw(root,data,key){
    const m=rigModel,j=rigJoins;
    const p=data['rig-profiles'].profiles.find(p=>p.id==='short');
    const q=key==='stand'?m.standing():data['rig-poses'].poses.find(q=>q.id===key);
    function make(pose){
      const g=m.shape(p,pose),raw=rigPanels.simulate(p,pose,'wrap',{iterations:12,...rigBands.combined});
      const finish=s=>rigBands.deform(s,g,rigBands.combined.taper);
      return {g,base:finish(raw),shared:finish(waistRing.insert(raw,true))};
    }
    const rest=make(m.standing()),now=make(q);
    function pair(id){
      const link=j.match(rest[id],rest.g).links.find(l=>l.name==='R front'&&l.index===0);
      const band=now[id].zones.find(z=>z.name==='Waist');
      const end=j.vertex(now[id].panels.find(z=>z.name===link.name),link.index);
      return {band,end,anchor:j.target(band,link)};
    }
    const base=pair('base'),shared=pair('shared');
    const vec=m.sub(base.end,base.anchor);
    const sign=m.dot(vec, [base.end[0],0,base.end[2]])<0?-1:1;
    const axis=m.mul([vec[0],0,vec[2]],sign/Math.hypot(vec[0],vec[2]));
    const normal=[axis[2],0,-axis[0]];
    function section({band,end,anchor},name){
      const pos=p=>m.sub(p,end);
      const xy=p=>[94+12*m.dot(pos(p),axis),75-12*pos(p)[1]];
      const [x,y]=xy(anchor);
      let d='';
      for(const {points:f} of j.triangles(band)){
        const points=[];
        for(let i=0;i<3;i++){
          const a=f[i],b=f[(i+1)%3],u=m.dot(pos(a),normal),v=m.dot(pos(b),normal);
          if(Math.abs(u)<1e-8)points.push(xy(a));
          else if(Math.abs(v)>=1e-8&&u*v<0)points.push(xy(m.mix(a,b,u/(u-v))));
        }
        if(points.length===2)d+='M'+points.join('L');
      }
      return `<div><b>${name}</b>
        <svg viewBox="0 0 208 158" aria-hidden="true">
          <path d="${d}" fill="none" stroke="#0c736b" stroke-width="4" stroke-linecap="round"/>
          <line x1="94" y1="75" x2="${x}" y2="${y}" stroke="#344e61" stroke-dasharray="4 3" stroke-width="2"/>
          <circle cx="${x}" cy="${y}" r="10" fill="white" stroke="#0c736b" stroke-width="4"/>
          <circle cx="94" cy="75" r="6" fill="#ffbc26" stroke="#713f06" stroke-width="1.5"/>
        </svg>
        <span>${m.len(m.sub(end,anchor)).toFixed(2)} units apart</span></div>`;
    }
    root.querySelector('.join-detail').innerHTML=section(base,'Original belt')+section(shared,'Shared edge');
  }
  function mount(root,data){
    draw(root,data,'right-step');
    const controls=root.querySelectorAll('[data-join]');
    for(const button of controls)button.onclick=()=>{
      for(const other of controls)other.setAttribute('aria-pressed',other===button);
      draw(root,data,button.dataset.join);
    };
  }
  return {mount,panel};
})();
