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
      <div class="line"><h2>Moving the shoulder strips inward</h2>${source('shoulder-map.md','Study')}</div>
      <p>Only the front curve of each gold strip moves. The red patches mark triangles that cut through the body, even if an arm hides them.</p>
      <div class="filters" role="group" aria-label="Shoulder example">
        <button type="button" data-shoulder="both-forward" aria-pressed="true">Arms forward</button>
        <button type="button" data-shoulder="left-bent" aria-pressed="false">Bent elbow</button>
        <button type="button" data-shoulder="stand" aria-pressed="false">Standing</button>
      </div>
      <div class="rim-pair">${['Previous curve','New curve'].map(label=>`<div><b>${label}</b>
        <canvas width="600" height="488" aria-hidden="true"></canvas><span></span></div>`).join('')}</div>
      <div class="filters" role="group" aria-label="Drawn arm width">
        <button type="button" data-arm-scale="narrow" aria-pressed="false">15% narrower</button>
        <button type="button" data-arm-scale="original" aria-pressed="false">Original arms</button>
        <button type="button" data-arm-scale="wide" aria-pressed="true">15% wider</button>
      </div>
      <label class="shoulder-wrist"><input type="checkbox"> Use the midpoint of the two wrist markers</label>
      <p class="fine">The close-up shows the middle build. Start with wider arms to see the difference. In the bent-elbow pose, changing the wrist estimate can move the hand clear of both strips.</p>
      <div class="shoulder-counts" aria-live="polite"></div>
      <p class="fine">Two recordings of one performer, replayed on 13 builds. The model cannot tell us whether the strips would fit a person.</p>
    </section>`;
  }
  function draw(tile,scene,g,option){
    const canvas=tile.querySelector('canvas'),ctx=canvas.getContext('2d'),{width:w,height:h}=canvas;
    const parts=[],faces=[],names=new Set();
    const center=g.spine.point(0,g.U-4,0);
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
      const strip=shoulderShape.move(z,g,option),mesh=paint(strip,'#ffb830',true);
      const hits=rigAudit.crossingFaces(strip,scene.body);
      if(hits.length)names.add(z.name[0]);
      for(const i of hits)faces.push(mesh.indices.slice(3*i,3*i+3).map(j=>mesh.positions.slice(3*j,3*j+3)));
    }
    ctx.putImageData(new ImageData(fitRender.draw(parts,w,h,Math.PI,0),w,h),0,0);
    const scale=Math.min(w/570,h/735);
    ctx.fillStyle='#e4331c';ctx.strokeStyle='#a82616';ctx.lineWidth=1.5;
    for(const face of faces){
      ctx.beginPath();
      for(const [x,y] of face)ctx.lineTo(w/2+scale*x,h/2-scale*(y-162));
      ctx.closePath();ctx.fill();ctx.stroke();
    }
    tile.querySelector('span').textContent=names.size===2?'Both strips cross':names.size?'One strip crosses':'No strip crosses';
  }
  function mount(root,data){
    const p=data['rig-profiles'].profiles.find(p=>p.id==='middle'),toggle=root.querySelector('input');
    let key='both-forward',size='wide';
    function update(){
      const arms=data['wrist-replay'].arms[key];
      let q=key==='stand'?m.standing():data['rig-poses'].poses.find(p=>p.id===key);
      toggle.disabled=!arms;
      if(arms&&toggle.checked)q=handMotion.centered(q,arms);
      const g=m.shape(p,q);
      const raw=rigPanels.simulate(p,q,'wrap',{iterations:12,...rigBands.combined});
      const scene=waistRims.build(raw,g,true);
      scene.body=resize(scene.body,g,size);
      root.querySelectorAll('.rim-pair>div').forEach((tile,i)=>draw(tile,scene,g,i?'medium':'base'));
      const id=(toggle.checked?'midpoint':'original')+'-'+size;
      const counts=data['shoulder-shape'].sampled;
      const a=counts.base[id],b=counts.medium[id],num=n=>n.toLocaleString('en-GB');
      root.querySelector('.shoulder-counts').innerHTML=`<h3>Across all ${num(counts.n)} drawings</h3>
        <p>With these arm and wrist settings, shoulder crossings fell from <b>${num(a.total)}</b> to <b>${num(b.total)}</b>. The revised strips sit closer to the neck.</p>`;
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
  return {resize,panel,mount};
})();
if(typeof module!=='undefined')module.exports=shoulderView;
