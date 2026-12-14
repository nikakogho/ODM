// Same virtual poses as the strip study, with an overlay for occluded intersections.
const shoulderView=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const scales={narrow:.85,original:1,wide:1.15};
  function resize(body,g,key){
    if(key==='original')return body;
    const frames={};
    for(const side of g.sides){
      frames[side.side+' arm']=side.arm;
      frames[side.side+' forearm']=side.fore;
    }
    return body.map(part=>{
      if(!frames[part.name])return part;
      const {o,y}=frames[part.name],v=part.positions.slice();
      for(let i=0;i<v.length;i+=3){
        const p=m.sub(v.slice(i,i+3),o),radial=m.sub(p,m.mul(y,m.dot(p,y)));
        for(let k=0;k<3;k++)v[i+k]+=(scales[key]-1)*radial[k];
      }
      return {...part,positions:v};
    });
  }
  function panel(data,source){
    return `<section id="shoulders" class="card inset wide comparison-card">
      <div class="line"><h2>Room for the arms and head</h2>${source('shoulder-front.md','Study')}</div>
      <p>Both strips curve inward at the front. On the right, the change stops below the top of the shoulder. Red patches show where a strip crosses the body.</p>
      <div class="filters" role="group" aria-label="Shoulder example">
        <button type="button" data-shoulder="both-forward" aria-pressed="true">Arms forward</button>
        <button type="button" data-shoulder="head" aria-pressed="false">Less head room</button>
        <button type="button" data-shoulder="left-bent" aria-pressed="false">Bent elbow</button>
        <button type="button" data-shoulder="stand" aria-pressed="false">Standing</button>
      </div>
      <div class="rim-pair">${['Longer curve','Shorter curve'].map(label=>`<div><b>${label}</b>
        <canvas width="600" height="488" aria-hidden="true"></canvas><span></span></div>`).join('')}</div>
      <div class="filters" role="group" aria-label="Drawn arm width">
        <button type="button" data-arm-scale="narrow" aria-pressed="false">15% narrower</button>
        <button type="button" data-arm-scale="original" aria-pressed="false">Original arms</button>
        <button type="button" data-arm-scale="wide" aria-pressed="true">15% wider</button>
      </div>
      <label class="shoulder-wrist"><input type="checkbox"> Use the midpoint of the two wrist markers</label>
      <p class="fine shoulder-caption"></p>
      <div class="shoulder-counts" aria-live="polite"></div>
      <p class="fine">The two recordings show one performer. These drawings cannot establish physical fit.</p>
    </section>`;
  }
  function draw(tile,scene,g,option,pitch=0){
    const canvas=tile.querySelector('canvas'),ctx=canvas.getContext('2d'),{width:w,height:h}=canvas;
    const parts=[],faces=[],names=new Set();
    const center=g.spine.point(0,g.U+(typeof option==='number'?12:-4),0);
    function paint(part,color,twice=false){
      const mesh=m.normals({...part,color,positions:part.positions.map((v,i)=>
        (i%3===1?162:0)+4.2*(v-center[i%3]))});
      parts.push(mesh);
      if(twice)parts.push({...mesh,indices:mesh.indices.slice().reverse(),normals:mesh.normals.map(v=>-v)});
      return mesh;
    }
    for(const part of scene.body)paint(part,'#c4d2df');
    paint(scene.zones.find(z=>z.name==='Chest'),'#158278');
    for(const panel of scene.panels)paint(panel,'#27516e',true);
    for(const z of scene.zones.filter(z=>z.name.endsWith('yoke'))){
      const strip=typeof option==='number'?shoulderBlend.move(z,g,option):shoulderFront.move(z,g,option);
      const mesh=paint(strip,'#ffb830',true);
      const hits=rigAudit.crossingFaces(strip,scene.body);
      if(hits.length)names.add(z.name[0]);
      for(const i of hits)faces.push(mesh.indices.slice(3*i,3*i+3).map(j=>mesh.positions.slice(3*j,3*j+3)));
    }
    ctx.putImageData(new ImageData(fitRender.draw(parts,w,h,Math.PI,pitch),w,h),0,0);
    const scale=Math.min(w/570,h/735);
    ctx.fillStyle='#e4331c';ctx.strokeStyle='#a82616';ctx.lineWidth=1.5;
    for(const face of faces){
      ctx.beginPath();
      for(const [x,y,z] of face)ctx.lineTo(w/2+scale*x,h/2-scale*(Math.cos(pitch)*(y-162)-Math.sin(pitch)*z));
      ctx.closePath();ctx.fill();ctx.stroke();
    }
    tile.querySelector('span').textContent=names.size===2?'Both strips cross':names.size?'One strip crosses':'No strip crosses';
  }
  function mount(root,data){
    const middle=data['rig-profiles'].profiles.find(p=>p.id==='middle'),toggle=root.querySelector('input');
    let key='both-forward',size='wide';
    function update(){
      const arms=data['wrist-replay'].arms[key];
      const stress=key==='head';
      const p=stress?{...middle,shoulderWidth:.92*middle.shoulderWidth,torso:.87*middle.torso}:middle;
      let q=key==='stand'||stress?m.standing():data['rig-poses'].poses.find(p=>p.id===key);
      toggle.disabled=!arms;
      if(!arms)toggle.checked=false;
      root.querySelector('.shoulder-caption').textContent=stress?
        'Synthetic example chosen to show the conflict. We reduced the middle model’s shoulder width by 8% and back length by 13%.':
        'Middle build. Try Arms forward with wider arms, then Less head room. In Bent elbow the hand position depends on the wrist estimate.';
      if(arms&&toggle.checked)q=handMotion.centered(q,arms);
      const g=m.shape(p,q);
      const raw=rigPanels.simulate(p,q,'wrap',{iterations:12,...rigBands.combined});
      const scene=waistRims.build(raw,g,true);
      scene.body=resize(scene.body,g,size);
      root.querySelectorAll('.rim-pair>div').forEach((tile,i)=>draw(tile,scene,g,i?'two':'medium',stress ? .48 : 0));
      const id=(toggle.checked?'midpoint':'original')+'-'+size;
      const counts=data['shoulder-front'],survey=data['front-survey'],num=n=>n.toLocaleString('en-GB');
      root.querySelector('.shoulder-counts').innerHTML=`<table>
        <thead><tr><th>Shoulder conflicts</th><th>Longer</th><th>Shorter</th></tr></thead>
        <tbody><tr><th>Head or neck<br><small>${num(survey.n)} builds · two poses</small></th>
          <td>${survey.medium.headOrNeck}</td><td>${survey.two.headOrNeck}</td></tr>
        <tr><th>Any body part<br><small>${num(data['shoulder-shape'].sampled.n)} motion drawings</small></th>
          <td>${num(counts.medium[id].total)}</td><td>${num(counts.two[id].total)}</td></tr></tbody></table>
        <p class="fine">Arm and wrist settings change the motion row. The survey always uses the original arms and wrists.</p>`;
    }
    for(const group of ['shoulder','arm-scale']){
      const buttons=root.querySelectorAll('[data-'+group+']');
      for(const btn of buttons)btn.onclick=()=>{
        for(const other of buttons)other.setAttribute('aria-pressed',btn===other);
        if(group==='shoulder')key=btn.dataset.shoulder;
        else size=btn.dataset.armScale;
        update();
      };
    }
    toggle.onchange=update;
    update();
  }
  return {resize,panel,mount,draw};
})();
if(typeof module!=='undefined')module.exports=shoulderView;
