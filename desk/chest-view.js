// Front section through the torso and arm axes of one symmetric standing drawing.
const chestView=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const b=typeof module==='undefined'?rigBands:require('./rig-bands');
  const {audit}=typeof module==='undefined'?rigAudit:require('../scripts/rig_audit');
  const shapes={tapered:[true,'Narrow sides'],dip:['dip','Lower sides'],trim:['trim','Trim top']};
  const number=n=>n.toLocaleString('en-GB');

  function section(profile,key){
    const pose=m.armPose(-5),g=m.shape(profile,pose);
    const scene=b.simulate(profile,pose,{taper:shapes[key][0]});
    const chest=scene.zones.find(v=>v.name==='Chest');
    const arm=scene.body.find(v=>v.name==='R arm');
    const trunk=scene.body.find(v=>v.name==='Trunk');
    const column=(mesh,col)=>{
      const points=[],p=mesh.positions;
      for(let i=3*col;i<p.length;i+=84){
        if(Math.abs(p[i+2])>1e-7)throw Error('Section out of plane');
        points.push([p[i]-g.A,p[i+1]-g.h-g.H]);
      }
      return points;
    };
    return {band:column(chest,7),torso:column(trunk,7),arm:column(arm,21),
      hit:audit([chest],[arm]).body.length>0};
  }

  function figure(profile,key){
    const {torso,band,arm,hit}=section(profile,key);
    const points=line=>line.map(([x,y])=>[166+6.5*x,94-6.5*y].join(',')).join(' ');
    const [x,y]=points(band.slice(-1)).split(',');
    const anchor=band[1][0]+(band[2][0]-band[1][0])*(-band[1][1])/(band[2][1]-band[1][1]);
    const tip=hit?'#b43719':'#12645d';
    const status=hit?'Upper edge crosses the arm':'Band clears the arm';
    return `<svg class="chest-slice" viewBox="0 0 388 212" role="img" aria-label="Front section of the chest. ${status}.">
      <polygon points="0,700 ${points(torso)} 0,-500" fill="#cddfe7"/>
      <polygon points="600,700 ${points(arm)} 600,-500" fill="#eddbc9"/>
      <polyline points="${points(band)}" stroke="#173951" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" fill="none"/>
      <circle cx="${x}" cy="${y}" r="9" fill="none" stroke="${tip}" stroke-width="2"/>
      <path d="M87 94 H${166+6.5*anchor}" stroke="#173951" stroke-width="1.5" stroke-dasharray="4 3"/>
      <g fill="#173951" font-size="15" font-weight="600">
        <text x="40" y="43">Torso</text><text x="40" y="101">Band</text>
        <text x="264" y="103">Upper arm</text>
      </g>
    </svg><b class="chest-caption">${status} in this example</b>`;
  }
  function result(profile,study,key){
    const motion=study.sampled[key],survey=study.survey[key];
    return figure(profile,key)+`<p>Chest crossings with the original arm model</p>
      <div class="chest-counts"><span>Survey, standing <b>${number(survey.chest.total)} / ${number(study.survey.n)}</b></span>
      <span>Sampled motion <b>${number(motion.chest.total)} / ${number(study.sampled.n)}</b></span></div>`;
  }
  function panel(){
    return `<details class="chest-study"><summary>What catches under the arm?</summary>
      <p>Look through the right side of the chest from the front. The circle marks the top of the band. This example uses the middle build with the arms 5° closer to the torso.</p>
      <div class="fv-group" role="group" aria-label="Chest band shape">${Object.entries(shapes).map(([k,[,label]])=>
        `<button type="button" data-chest="${k}">${label}</button>`).join('')}</div>
      <div class="chest-result" aria-live="polite"></div>
      <p>Lowering both edges kept more of the band’s area than trimming the top. These controls leave the main model unchanged. ${source('chest-edges.md','Compare the shapes')}</p>
    </details>`;
  }
  return {panel,result,section,figure};
})();
if(typeof module!=='undefined')module.exports=chestView;
