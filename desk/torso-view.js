const torsoView=(()=>{
  const choices=[['both','Both clips'],['01_02','First clip'],['01_04','Second clip']];
  const markers=[['T10','Mid back'],['RBAC','Right back'],['STRN','Front']];
  function results(data,key){
    const motion=data['torso-markers'],holdout=data['torso-holdout'];
    const rows=key==='both'?holdout.pooled:holdout.clips[key].targets;
    const sample=key==='both'?motion.sampled:motion.byClip[key];
    const render=(v,other)=>`<td>${v<other?'<b>':''}${v.toFixed(1)} mm${v<other?'</b>':''}
      <svg aria-hidden="true"><rect width="${v*100/80}%" height="100%" rx="3"/></svg></td>`;
    return `<div><h3>Median position error</h3>
      <p>Smaller is closer to the recorded point. Each prediction uses the other clip to learn where that point sits.</p>
      <table aria-label="Median marker error"><thead><tr><th scope="col">Test point</th>
        <th scope="col">Shoulder model</th><th scope="col">Chest model</th></tr></thead>
      <tbody>${markers.map(([id,name])=>{
        const a=rows[id].shoulders.median,b=rows[id].chest.median;
        return `<tr><th scope="row">${name}<small>${id}</small></th>${render(a,b)}${render(b,a)}</tr>`;
      }).join('')}</tbody></table>
      <p class="fine">Bars run from 0 to 80 mm. The front marker’s distance from the back varied widely.</p>
    </div>
    <div><h3>What changed on the harness?</h3>
      <p>We drew ${rows.T10.n} recorded poses on 13 builds. Switching to the chest model changed which drawings showed a crossing or fold.</p>
      <div class="torso-counts">
        <div><b>${sample.shoulders.harness.total} flagged</b>Shoulder model</div>
        <div><b>${sample.chest.harness.total} flagged</b>Chest model</div>
      </div>
      <p>Of ${sample.n.toLocaleString('en-GB')} drawings, ${sample.chest.harness.added} gained a problem and ${sample.chest.harness.cleared} cleared one. The virtual equipment blocks stayed clear in both models.</p>
      <p class="fine">Both clips show the same person. The markers track body motion. They do not measure harness movement or fit.</p>
    </div>`;
  }
  function panel(data,source){
    return `<section id="torso" class="card inset wide comparison-card">
      <div class="line"><h2>Which points best track the torso?</h2>${source('torso-markers.md','Study')}</div>
      <p>We tracked the torso from the waist to either the shoulders or a pair of markers on the chest and upper back. The shoulder model was closer at both back test points. The chest model was closer at the front.</p>
      <div class="filters" role="group" aria-label="Recording comparison">
        ${choices.map(([k,label])=>`<button type="button" data-torso="${k}" aria-pressed="${k==='both'}">${label}</button>`).join('')}
      </div>
      <div class="torso-results" aria-live="polite">${results(data,'both')}</div>
    </section>`;
  }
  function mount(root,data){
    const controls=root.querySelectorAll('[data-torso]');
    for(const button of controls)button.onclick=()=>{
      for(const other of controls)other.setAttribute('aria-pressed',other===button);
      root.querySelector('.torso-results').innerHTML=results(data,button.dataset.torso);
    };
  }
  return {results,panel,mount};
})();
if(typeof module!=='undefined')module.exports=torsoView;
