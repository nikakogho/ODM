// Display the same mesh as the comparison on a synthetic example only.
const frontView=(()=>{
  function panel(source){
    return `<section class="card wide inset" id="beltfront">
      <div class="line"><h2>More room to bend at the waist</h2>${source('belt-front.md','Study')}</div>
      <p>Both versions meet the chest band at its lower edge. On the right, the green belt dips at the front, giving the gold panels more room. The hips and back stay the same.</p>
      <div class="filters" role="group" aria-label="Belt shape">
        <button data-front-drop="13.5" aria-pressed="true">Shallow dip</button>
        <button data-front-drop="18" aria-pressed="false">Deeper dip</button>
      </div>
      <div class="rim-pair">
        ${['Level top','Shallow dip'].map(label=>`<div><b>${label}</b>
          <canvas width="600" height="470" aria-hidden="true"></canvas><span hidden></span></div>`).join('')}
      </div>
      <div class="filters" role="group" aria-label="Pose and view">
        <button data-front-pose="stand" aria-pressed="true">Standing</button>
        <button data-front-pose="step" aria-pressed="false">Knee up</button>
        <button data-front-pose="side" aria-pressed="false">Side view</button>
      </div>
      <p class="fine">Middle build, shown without arms or equipment. The results below cover all 5,428 survey builds with the right knee raised.</p>
      <div class="front-results" aria-live="polite"></div>
      <p class="fine">These virtual checks cannot establish fit or load capacity.</p>
      <a class="link" href="#chestjoin">Compare the chest joins</a>
    </section>`;
  }
  function result(data,drop){
    const control=data['belt-front']['0'],next=data['belt-front'][drop];
    const replay=data['front-motion'].recorded[drop],step=data['front-motion'].step[drop];
    return `<p>Panels cut through the belt on <b>${control.waist} models</b> with the level top and <b>${next.waist}</b> with this dip. ${next.first?'On one model, part of a panel still points down as it leaves the belt.':'Both front panels point up from the belt on every model.'}</p>
      <p>We also checked the changed surfaces against the body, the rest of the harness and the carried equipment on a finer mesh. We found <b>${step.new}</b> right steps and <b>${replay.new}</b> climb drawings with new conflicts. The belt still crossed a forearm in 29 of 8,606 climb drawings. Both dips also cleared two left knee tucks and two right reaches.</p>`;
  }
  function mount(root,data){
    const p=data['rig-profiles'].profiles.find(v=>v.id==='middle');
    const weights=beltCurve.reference(p),stand=rigModel.standing();
    const ref=beltFront.prepare(rigPanels.simulate(p,stand,'wrap',{iterations:12,...rigBands.combined}),rigModel.shape(p,stand));
    let pose='stand',drop=13.5;
    function render(){
      const q=pose==='stand'?stand:data['rig-poses'].poses.find(q=>q.id==='right-step');
      const g=rigModel.shape(p,q),scene=beltCurve.build(p,q,weights,data['belt-joint'].height);
      const base=chestRim.join(chestRim.build(scene,g),g,'direct'),variant=beltFront.change(base,g,ref,drop);
      const tiles=root.querySelectorAll('.rim-pair>div');
      tiles[1].querySelector('b').textContent=drop===18?'Deeper dip':'Shallow dip';
      tiles.forEach((tile,i)=>rimView.draw(tile,i?variant:base,72,3.15)(pose==='side'?1.75:2.91));
      root.querySelector('.front-results').innerHTML=result(data,drop);
    }
    for(const key of ['drop','pose']){
      const options=root.querySelectorAll('[data-front-'+key+']');
      for(const button of options)button.onclick=()=>{
        for(const other of options)other.setAttribute('aria-pressed',button===other);
        if(key==='drop')drop=+button.dataset.frontDrop;
        else pose=button.dataset.frontPose;
        render();
      };
    }
    render();
  }
  return {panel,mount};
})();
