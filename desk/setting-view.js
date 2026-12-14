// Synthetic illustration. Only the tilt changes, never the initial shoulder choice.
const settingView=(()=>{
  function panel(data,source){
    const count=n=>n.toLocaleString('en-GB');
    const head=data['head-control'],arms=data['choice-motion'];
    return `<section id="choice" class="card inset wide comparison-card">
      <div class="line"><h2>Why we paused the shoulder change</h2>${source('choice-motion.md','Study')}</div>
      <div class="choice-layout">
        <div class="choice-example">
          <div class="line"><b>Head tilt</b><output for="head-angle"></output></div>
          <input id="head-angle" type="range" aria-label="Head tilt in degrees" min="-20" max="20" step="1" value="10">
          <canvas width="600" height="488" aria-hidden="true"></canvas>
          <div class="line" aria-live="polite"><span></span><button class="link" type="button">Reset to upright</button></div>
        </div>
        <div>
          <p>The head cuts into the torso on <strong>${head.fixed.trunk} of ${head.fixed.n} models</strong> that switched shoulder settings. That happens even before the head moves.</p>
          <p>Try tilting this example. Red shows where a yellow strip passes through the model. The strip stays in the same place.</p>
          <h3>What changed in the replay?</h3>
          <table><thead><tr><th>Settings</th><th>Arm or hand</th><th>Moving head</th></tr></thead>
          <tbody>${[['long','Original'],['short','Two'],['three','Three']].map(([key,name])=>
            `<tr><th>${name}</th><td>${count(arms[key].original.limb)}</td><td>${count(head.base[key].total)}</td></tr>`).join('')}</tbody></table>
          <p class="fine">Drawings with a strip crossing on those 14 builds. Arms include thumbs and use 9,268 drawings. Head movement uses ${count(head.base.n)} with consistent markers and one assumed pivot.</p>
          <p class="fine">The example is synthetic and uses the middle of three settings. We need to fix the mannequin before these counts can guide a design change.</p>
        </div>
      </div></section>`;
  }
  function mount(root,data){
    const middle=data['rig-profiles'].profiles.find(p=>p.id==='middle');
    const p={...middle,shoulderWidth:.93*middle.shoulderWidth,torso:.87*middle.torso};
    const q=rigModel.standing(),g=rigModel.shape(p,q);
    const raw=rigPanels.simulate(p,q,'wrap',{iterations:12,...rigBands.combined});
    const scene=waistRims.build(raw,g,true),pivot=g.spine.point(0,g.neck+3,0);
    const targets=scene.body.filter(v=>['Head','Neck'].includes(v.name));
    const strips=scene.zones.filter(z=>z.name.endsWith(' yoke'));
    const blocked=shoulderBlend.steps.map(t=>strips.some(z=>
      rigAudit.crossingFaces(shoulderBlend.move(z,g,t),targets).length>0));
    const amount=shoulderBlend.choose(blocked).three;
    const slider=root.querySelector('input'),tile=root.querySelector('.choice-example');
    function draw(){
      const a=Number(slider.value)*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
      const body=scene.body.map(part=>{
        if(part.name!=='Head')return part;
        const v=part.positions.slice();
        for(let i=0;i<v.length;i+=3){
          const x=v[i]-pivot[0],y=v[i+1]-pivot[1];
          v[i]=pivot[0]+c*x-s*y;
          v[i+1]=pivot[1]+s*x+c*y;
        }
        return {...part,positions:v};
      });
      tile.querySelector('output').value=slider.value+'°';
      shoulderView.draw(tile,{...scene,body},g,amount,.48);
    }
    slider.oninput=draw;
    tile.querySelector('button').onclick=()=>{slider.value=0;draw()};
    draw();
  }
  return {panel,mount};
})();
