const fitView=(()=>{
  const names={'D5':'Reference torso','D5-wide':'Wider, flatter waist','D5-deep':'Deeper, narrower waist',
    'C6':'Longer back','D4':'Shorter back','demo':'Wider hips · illustration'};
  const angles=[['Angled',.54,.16],['Back',0,0],['Side',Math.PI/2,0],['Front',Math.PI,0]];
  function mount(root,data){
    const get=q=>root.querySelector(q);
    const forms=data['fit-forms'].forms,ratio=data.waistShape.ratio;
    let yaw=angles[0][1],pitch=angles[0][2],drag=null,frame=0;
    let form,meshes,mode=data.fitSweep.preferred,setting,worker,timer,revision=0,highlight=new Set();
    const fields=[['width','Waist width'],['depth','Waist depth'],['height','Shoulder height']];
    root.innerHTML=`<div class="fv-stage">
        <div class="fv-tools"><div class="fv-group">${angles.map(([name],i)=>
          `<button data-angle="${i}">${name}</button>`).join('')}</div>
          <label><input type="checkbox" checked> Torso</label>
        </div>
        <canvas tabindex="0" aria-label="3D vest concept. Drag or use the arrow keys to rotate."></canvas>
        <div class="fv-caption"><span>Drag to rotate</span><span>Visual study · No lifting hardware</span></div>
      </div>
      <div class="fv-controls">
        <div class="eyebrow">Concept 02 · Fit study</div>
        <h2>Compare vest shapes</h2>
        <p>Try the wider hips example with a straight lower edge. Orange highlights overlap with the grey mannequin.</p>
        <label>Example torso<select>${Object.entries(names).map(([id,name])=>`<option value="${id}">${name}</option>`).join('')}</select></label>
        <label>Vest shape<select class="fv-shape">
          <option value="hip">Follows hip width</option>
          <option value="fixed">Same flare for everyone</option>
          <option value="independent">Straight lower edge</option>
          <option value="linked">Straight edge with fixed waist ratio</option>
        </select></label>
        <div class="fv-result" aria-live="polite"></div>
        <details><summary>Adjust the drawing</summary>
          ${fields.map(([id,name])=>`<label class="fv-field">${name}<output></output>
            <input type="range" aria-label="${name}" data-axis="${id}" min="-25" max="25" step="1" value="0"></label>`).join('')}
          <button class="link" data-reset>Reset dimensions</button>
        </details>
        <div class="fv-actions"><button class="primary" data-save>Download 3D model ↓</button>
        <a class="link" href="/docs/fit-shell.md" target="_blank" rel="noopener">Model notes ↗</a></div>
      </div>`;
    const canvas=get('canvas'),ctx=canvas.getContext('2d'),select=get('select'),torso=get('[type=checkbox]');
    const shape=get('.fv-shape');
    shape.value=mode;
    const axes=Array.from(root.querySelectorAll('[data-axis]'));
    function visible(){return torso.checked?meshes:meshes.filter(m=>m.group!=='Torso')}
    function repaint(){
      if(frame)return;
      frame=requestAnimationFrame(()=>{
        frame=0;
        const dpi=drag ? .85:Math.min(2,Math.max(1.5,devicePixelRatio));
        const w=Math.round(canvas.clientWidth*dpi),h=Math.round(canvas.clientHeight*dpi);
        if(!w||!h)return;
        if(canvas.width!==w)canvas.width=w;
        if(canvas.height!==h)canvas.height=h;
        const scene=visible().map(part=>highlight.has(part.group)?{...part,color:'#e56032'}:part);
        ctx.putImageData(new ImageData(fitRender.draw(scene,w,h,yaw,pitch),w,h),0,0);
        root.querySelectorAll('[data-angle]').forEach((b,i)=>b.setAttribute('aria-pressed',
          Math.abs(angles[i][1]-yaw)<.001&&Math.abs(angles[i][2]-pitch)<.001));
      });
    }
    function inspect(){
      const id=++revision;
      highlight=new Set();
      clearTimeout(timer);
      const result=get('.fv-result'),note=result.querySelector('strong');
      result.classList.remove('fv-warn');
      const failed=()=>{note.textContent='Surface check unavailable'};
      try{
        if(!worker)worker=new Worker('/fit-intersections.js');
        worker.onerror=()=>{worker.terminate();worker=null;failed()};
        worker.onmessage=({data})=>{
          if(data.id!==revision)return;
          highlight=new Set(data.contacts.map(c=>c.group));
          result.classList.toggle('fv-warn',highlight.size>0);
          const labels={'Shoulder yoke':'shoulders','Waist surround':'waist','Back panel':'back'};
          const areas=[...highlight].map(g=>labels[g]||g).join(', ');
          note.textContent=highlight.size?'Touches the mannequin at the '+areas:'No surface overlap detected · Real fit unknown';
          if(highlight.size)repaint();
        };
        timer=setTimeout(()=>worker.postMessage({id,meshes}),100);
      }catch{failed()}
    }
    function update(){
      const reference=forms.find(f=>f.id==='D5');
      form=select.value==='demo'?{...reference,id:'demo',hipWidth:reference.waistWidth+80}:forms.find(f=>f.id===select.value);
      const linked=mode==='linked';
      setting=fitModel.select(form,mode,ratio);
      for(const axis of axes){
        const key=axis.dataset.axis;
        axis.disabled=linked&&key==='depth';
        if(axis.disabled)setting.depth=setting.width*ratio;
        else setting[key]+=axis.valueAsNumber;
        axis.previousElementSibling.textContent=(Math.round(setting[key]*10)/10)+' mm';
        axis.setAttribute('aria-valuetext',axis.previousElementSibling.textContent);
      }
      const delta=mode==='hip'?data.fitSweep.k*Math.max(0,form.hipWidth-form.waistWidth):mode==='fixed'?5:0;
      const result=get('.fv-result');
      const fmt=n=>Math.round(n*10)/10;
      result.innerHTML=`<svg viewBox="-210 -170 420 340" role="img" aria-label="Waist from above. Grey is the torso and the outline is the selected waist shape.">
        <ellipse rx="${form.waistWidth/2}" ry="${form.waistDepth/2}" fill="#bbcbd1"/>
        <ellipse rx="${setting.width/2}" ry="${setting.depth/2}" fill="none" stroke="currentColor" stroke-width="8"/>
        </svg><div><b>${fmt(setting.width)} × ${fmt(setting.depth)} mm</b>
        <span>Waist width × depth</span></div><strong>Checking torso surfaces…</strong>`;
      meshes=fitFlare.apply(fitModel.build(form,setting),delta);
      inspect();
      repaint();
    }
    function reset(){axes.forEach(a=>a.value=0);update()}
    select.onchange=reset;
    torso.onchange=repaint;
    axes.forEach(a=>a.oninput=update);
    get('[data-reset]').onclick=reset;
    shape.onchange=()=>{mode=shape.value;reset()};
    root.querySelectorAll('[data-angle]').forEach((b,i)=>b.onclick=()=>{
      [,yaw,pitch]=angles[i];repaint();
    });
    function rotate(x,y){
      yaw+=x;pitch=Math.max(-.65,Math.min(.65,pitch+y));repaint();
    }
    canvas.onkeydown=e=>{
      const dir={ArrowLeft:[-.15,0],ArrowRight:[.15,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key];
      if(dir){e.preventDefault();rotate(...dir)}
    };
    canvas.onpointerdown=e=>{
      if(!e.isPrimary||e.button!==0)return;
      canvas.setPointerCapture(e.pointerId);drag=e;
    };
    canvas.onpointermove=e=>{
      if(drag?.pointerId!==e.pointerId)return;
      rotate((e.clientX-drag.clientX)*.012,(e.clientY-drag.clientY)*.006);
      drag=e;
    };
    canvas.onlostpointercapture=()=>{drag=null;repaint()};
    get('[data-save]').onclick=()=>{
      const url=URL.createObjectURL(new Blob([fitGLB.encode(visible())],{type:'model/gltf-binary'}));
      const link=document.createElement('a');
      link.href=url;link.download='odm-fit-'+form.id+'-'+mode+'.glb';link.click();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
    };
    const observer=new ResizeObserver(repaint);
    observer.observe(canvas);
    reset();
    return ()=>{observer.disconnect();cancelAnimationFrame(frame);clearTimeout(timer);worker?.terminate()};
  }
  return {mount};
})();
