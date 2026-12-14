// A frontal slice through the two thigh axes. All band counts use the full surfaces.
const thighView=(()=>{
  const m=typeof module==='undefined'?rigModel:require('./rig-model');
  const b=typeof module==='undefined'?rigBands:require('./rig-bands');
  const legs=typeof module==='undefined'?legAudit:require('./leg-audit');
  const angles={closer:-2,standing:0,wider:2};
  const num=n=>n.toLocaleString('en-GB');

  function section(p,key,ratio,drop=b.combined.drop){
    const g=m.shape(p,legs.stance(angles[key]),ratio);
    const scene=m.figure(g,28,drop,b.combined.matchGap);
    const column=(meshes,name,index)=>{
      const points=[],v=meshes.find(z=>z.name===name).positions;
      for(let i=index*3;i<v.length;i+=84){
        if(Math.abs(v[i+2]+3)>1e-7)throw Error('Section out of plane');
        points.push([v[i],v[i+1]]);
      }
      return points;
    };
    const sides=['L','R'].map((s,i)=>({
      thigh:column(scene.body,s+' thigh',i?21:7),
      band:column(scene.zones,s+' thigh band',i?21:7)
    }));
    return {sides,...legs.inspect(scene)};
  }
  function figure(profile,key,ratio,drop=b.combined.drop){
    const {sides,bands,thighs}=section(profile,key,ratio,drop);
    const points=row=>row.map(([x,y])=>[190+5*x,24-2.5*y].join(',')).join(' ');
    const status=bands?(thighs?'Bands and thighs cross':'Bands cross, thighs stay apart'):
      (thighs?'Thighs cross, bands stay apart':'Both bands and thighs stay apart');
    const y=(sides[0].band[1][1]+sides[0].band[2][1])/2;
    const anchor=([,a,z])=>190+5*(a[0]+(z[0]-a[0])*(y-a[1])/(z[1]-a[1]));
    const tint=bands?'#bc411e':'#08796a';
    return `<svg class="chest-slice" viewBox="0 0 380 238" role="img" aria-label="Inner edges of the thighs, front section. ${status}.">
      ${sides.map(({thigh},i)=>`<polygon points="${i*380},500 ${points(thigh)} ${i*380},-30" fill="#bbd1df" fill-opacity=".78" stroke="#617f95" stroke-width="1.2"/>`).join('')}
      <path d="M190 0 V238" stroke="#56717d" stroke-dasharray="4 4"/>
      ${sides.map(({band})=>`<polyline points="${points(band)}" fill="none" stroke="${tint}" stroke-width="3" stroke-linejoin="round"/>`).join('')}
      <g font-size="15" font-weight="600" fill="#173951"><text x="23" y="63">Thigh</text><text x="314" y="63">Thigh</text>
        <text x="23" y="${28-2.5*y}">Band</text><text x="317" y="${28-2.5*y}">Band</text></g>
      <path d="M70 ${24-2.5*y} H${anchor(sides[0].band)} M310 ${24-2.5*y} H${anchor(sides[1].band)}" stroke="${tint}" stroke-width="1.5" stroke-dasharray="4 3"/>
    </svg><b class="chest-caption">${status} in this example</b>`;
  }
  function result(p,data,key,ratio){
    const row=data.all[key][ratio],upper=data.upper[key][ratio];
    return figure(p,key,ratio)+`<p>Of ${num(data.all.n)} standing survey builds, ${num(row.bands)} had crossing bands.</p>
      <div class="chest-counts"><span>Thighs also cross<b>${num(row.both)}</b></span>
      <span>Thighs stay apart<b>${num(row.bandsOnly)}</b></span></div>
      <p>In the 115–120 kg group, the bands crossed on ${upper.bands} of ${data.upper.n} builds. On ${upper.bandsOnly} the thighs stayed apart but the bands crossed.</p>`;
  }
  function panel(){
    return `<details class="thigh-study"><summary>Why do the thigh bands still cross?</summary>
      <p>This close-up shows the upper 5% by mass example standing. We doubled the horizontal scale to show the gaps. The centre line separates the two sides.</p>
      <div class="fv-group" role="group" aria-label="Standing thigh angle">
        <button type="button" data-stance="closer">2° closer</button>
        <button type="button" data-stance="standing">Original</button>
        <button type="button" data-stance="wider">2° wider</button>
      </div>
      <label>Thigh depth ÷ width<select id="thigh-ratio">
        <option value="1">1.0 · Circular</option><option value="1.2" selected>1.2 · Original</option>
        <option value="1.3">1.3 · Narrower</option>
      </select></label>
      <div class="thigh-result" aria-live="polite"></div>
      <p>These assumptions preserve circumference. They leave the main model unchanged. ${source('thigh-shape.md','See the step comparison')}</p>
    </details>`;
  }
  return {panel,section,figure,result};
})();
if(typeof module!=='undefined')module.exports=thighView;
