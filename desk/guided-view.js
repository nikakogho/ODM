// A sampled pose from the virtual climb. Stroke widths are illustrative.
const guidedView=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const {mul,add,sub,dot}=m;
  const names={stand:'Standing arms','arms-low':'Arms low','hands-in':'Hands in','elbows-high':'Elbows high'};
  function mesh(profile,pose,sample,belt){
    const base=m.shape(profile,m.standing()),g=m.shape(profile,pose),scale=profile.stature/640;
    const rest=m.figure(base,32),held=m.figure(g,32);
    const {offset,upper,contacts,high,bend,anchors}=sample;
    function place(x,p){
      const v=mul(sub(x,p.o),scale);
      return add(offset,[p.x,p.y,p.z].map(e=>dot(e,v)).reduce((a,k,i)=>add(a,mul(upper[i],k)),[0,0,0]));
    }
    const body=held.body.map((part,i)=>{
      const lower=/thigh|shin|foot|Pelvis/.test(part.name);
      const source=lower?rest.body[i]:part;
      const positions=[];
      for(let k=0;k<source.positions.length;k+=3){
        const point=source.positions.slice(k,k+3);
        positions.push(...(lower?add(offset,mul(sub(point,base.spine.o),scale)):place(point,g.spine)));
      }
      return {...source,positions};
    });
    const band=rest.zones.find(z=>z.name==='Waist');
    function root(j){
      const k=3*(32+j);
      const v=m.mix(band.positions.slice(k,k+3),band.positions.slice(k+96,k+99),.5);
      return add(offset,mul(sub(v,base.spine.o),scale));
    }
    const parts=rest.zones.filter(z=>z.name.startsWith('Waist')).map(z=>({...z,
      positions:z.positions.map((v,i)=>offset[i%3]+(v-base.spine.o[i%3])*scale)}));
    function stroke(a,b,color,r){
      const v=sub(b,a),f=m.frame(a,v);
      const rings=[0,m.len(v)].map(y=>Array.from({length:16},(_,i)=>{
        const t=i*Math.PI/8;
        return f.point(Math.sin(t)*r,y,Math.cos(t)*r);
      }));
      parts.push(m.surface('path','guide',color,rings,true));
    }
    function dotAt(p){
      const rings=Array.from({length:17},(_,j)=>{
        const u=(j-8)*Math.PI/16,r=34*Math.cos(u);
        return Array.from({length:20},(_,i)=>add(p,[r*Math.sin(i*Math.PI/10),34*Math.sin(u),r*Math.cos(i*Math.PI/10)]));
      });
      parts.push(m.surface('contact','guide','#ef762e',rings,true));
    }
    for(let j=0;j<2;j++){
      const corner=[(j?1:-1)*bend[0],bend[1],bend[2]];
      stroke(root(j?12:20),corner,'#415974',11);
      stroke(corner,high[j],'#415974',11);
      stroke(high[j],anchors[j],'#75899a',6);
      stroke(high[j],contacts[2+j],'#0b807b',12);
      stroke(belt?root(j?8:24):high[j],contacts[j],belt?'#ad536a':'#0b807b',12);
    }
    contacts.forEach(dotAt);
    return [...body,...parts];
  }
  function panel(){
    return `<details open class="source-list guided-panel"><summary>See the guided climb</summary>
      <p>Orange dots touch the wall. The two lines above the shoulders pull the frame up. Rotate the drawing to see where the supports pass the hands.</p>
      <div class="guide-grid"><div>
        <canvas width="720" height="740" aria-label="Virtual wearer and four wall contacts at 2.2 seconds"></canvas>
        <label>Rotate view<input type="range" min="-180" max="180" value="-62"></label>
      </div><div>
        <label>Arm posture<select id="guide-pose">${Object.entries(names).map(([id,label])=>
          `<option value="${id}" ${id==='arms-low'?'selected':''}>${label}</option>`).join('')}</select></label>
        <label>Lower support starts at<select id="guide-path"><option value="upper">Upper pull point</option><option value="belt">Waist belt</option></select></label>
        <label>Simulated wearer<select id="guide-kg"><option>120 kg</option><option>60 kg</option></select></label>
        <label>Body alignment<select id="guide-origin"><option value="joint">Shared joint</option><option value="earlier">10.6 cm lower</option></select></label>
        <p aria-live="polite" id="guide-result"></p>
      </div></div>
      <p>Middle body shape at 2.2 seconds. The belt marks the frame position. Gear and the rest of the harness are omitted. Counts cover 13 shapes across the climb. The shared joint follows the simulation. The lower position follows the earlier drawing. Neither establishes physical fit. Line thickness is illustrative.</p>
      <a class="link" href="/docs/waist-datum.md" target="_blank" rel="noopener">Why the belt position is uncertain</a>
    </details>`;
  }
  function mount(el,data){
    const report=data['guided-fit'],canvas=el.querySelector('canvas');
    const profile=data['rig-profiles'].profiles.find(p=>p.id==='middle');
    const angle=el.querySelector('input'),read=id=>el.querySelector('#guide-'+id).value;
    let parts;
    function draw(){
      const w=canvas.width,h=canvas.height;
      const array=fitRender.draw(parts,w,h,Number(angle.value)*Math.PI/180,.08);
      canvas.getContext('2d').putImageData(new ImageData(array,w,h),0,0);
    }
    function update(){
      const key=read('pose'),kg=parseInt(read('kg'),10),belt=read('path')==='belt';
      const pose=key==='stand'?m.standing():data['rig-poses'].poses.find(p=>p.id===key);
      const earlier=read('origin')==='earlier',sample=report.preview[kg];
      const result=(earlier?report.earlier:report.profiles)[kg][key];
      const issues=belt?result.belt:result.direct,gap=belt?result.beltGap:result.gap;
      const paths=belt?result.beltPaths:result.paths;
      const reasons=[paths&&`${paths} crossed a line or support`,result.wall&&`${result.wall} reached the wall`,
        result.floor&&`${result.floor} reached the floor`].filter(Boolean);
      el.querySelector('#guide-result').textContent=issues?
        `${issues} of 13 drawings had overlaps. ${reasons.join(', ')}.`:
        `No crossings on 13 drawings. Smallest arm gap ${gap===31?'at least ':''}${Number(gap.toFixed(1))} mm.`;
      parts=mesh(profile,pose,earlier?{...sample,offset:[0,0,0]}:sample,belt).map(part=>m.normals({...part,
        positions:part.positions.map((v,i)=>i%3===1?162+(v+5)*.321:v*.321)}));
      draw();
    }
    angle.oninput=draw;
    el.querySelectorAll('select').forEach(s=>s.onchange=update);
    update();
  }
  return {panel,mount,mesh};
})();
if(typeof module!=='undefined')module.exports=guidedView;
