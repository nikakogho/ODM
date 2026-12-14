// Minimum across all force evaluations. Every comparison keeps the same gear total.
const balanceView=(()=>{
  const names=['Quiet','Forward','Reverse'];
  const signs=[0,1,-1];
  function lookup(data,kg,f,sign){
    const match=r=>r.kg===kg&&r.lower===f&&r.sign===sign&&r.dt_s===.00025;
    if(kg===120&&sign===1){
      if(f===.45){
        const row=data['carried-balance'].rows.find(r=>
          r.variant==='retained'&&r.kg===120&&r.sign===1&&r.dt_s===.00025);
        return row&&{...row.case,audit:row.audit,numerical:Object.values(row.case.numerical_gates).every(Boolean)};
      }
      return data['carried-split'].rows.find(match);
    }
    const table={60:'carried-light',110:'carried-middle',120:'carried-reverse'}[kg];
    return data[table]?.rows.find(match);
  }
  function value(row){
    const v=row?.support?.minimum_share;
    if(!row?.execution_completed||!Number.isFinite(v)||!row.numerical||!row.audit||
       Object.values(row.audit).includes(false))return null;
    return v;
  }
  function cell(v){
    if(v===null)return '<td>Unverified</td>';
    const low=v<.10;
    return `<td class="balance-cell${low?' below':''}">
      <b>${(v*100).toFixed(2)}%</b>${low?' <span>Low</span>':''}
      <div class="balance-scale" aria-hidden="true"><svg><rect width="${(v*200).toFixed(2)}%" height="100%" rx="1"/></svg></div>
    </td>`;
  }
  function example(data,kg){
    const study=data['segment-identity'];
    const pair=study?.groups.find(g=>g.kg===kg)?.pairs.find(p=>p.gear_lower===.50);
    if(!pair||!['scenario','state','eyes','report'].every(k=>pair.same[k]))return '';
    const {reference_person,reference_gear}=study.protocol;
    return `<details><summary>Can this tell us where to carry the gear?</summary>
      <p>No. At ${kg} kg, these two assumptions give the same starting balance.</p>
      <ul><li>${Math.round(reference_person*100)}% of body mass and 50% of gear mass on the lower segment</li>
      <li>About ${(pair.alternative_person_lower*100).toFixed(2)}% of body mass and ${Math.round(reference_gear*100)}% of gear mass on the lower segment</li></ul>
      <p>Both put ${pair.lower_kg.toFixed(2)} kg on that segment. The model adds the two contributions together. Neither split has been measured.</p></details>`;
  }
  function chart(data,kg){
    let low=0,missing=0;
    const results=[.4,.45,.5].map(f=>{
      const cells=signs.map(sign=>{
        const v=value(lookup(data,kg,f,sign));
        if(v===null)missing++;
        else if(v<.1)low++;
        return cell(v);
      }).join('');
      return `<tr><th scope="row">${Math.round(f*100)}%${f===.45?' <small>Original</small>':''}</th>${cells}</tr>`;
    });
    const status=missing?`${missing} of 9 cases unverified`:`${low} of 9 cases fell below 10%`;
    return `<p><b>${kg} kg person · ${status}</b></p><table class="balance-table" aria-label="Minimum contact share for ${kg} kg plus equipment">
      <thead><tr><th scope="col">Gear on lower segment</th>${names.map(name=>`<th scope="col">${name}</th>`).join('')}</tr></thead>
      <tbody>${results.join('')}</tbody></table>${example(data,kg)}`;
  }
  function limits(data,kg){
    const pairs=data['segment-results'];
    if(!pairs)return chart(data,kg);
    const depth=data['segment-depth'],gap=11;
    const labels={boxes:'Rear boxes',linked:'With supports'};
    const rows=Object.entries(labels).map(([key,label])=>{
      const v=data['segment-inventory'][key];
      const cells=signs.map(sign=>{
        const r=pairs.find(p=>p.assignment===key&&p.kg===kg&&p.sign===sign);
        if(r?.terminalFaults?.every(f=>f==='BODY_TILT_LIMIT')&&r.terminalFaults.length===2){
          return '<td class="balance-cell below"><b>Tilt stop</b><small>Unverified</small></td>';
        }
        if(!r?.agreement||!r.same_start||!['met','contact'].includes(r.status)||
           !r.minimum?.every(Number.isFinite)||r.minimum.length!==2)return cell(null);
        return cell(r.minimum[1]);
      }).join('');
      return `<tr><th scope="row">${label}<small>${v.upperKg.toFixed(1)} kg above</small></th>${cells}</tr>`;
    });
    const closest=depth.minimum+gap;
    const upper=depth.cases.filter(v=>v.personKg===kg);
    const best=Math.max(...upper.map(v=>v.bestUniformLimitMm));
    const bar=(text,v)=>`<div class="depth-row"><span>${text}</span><b>${v.toFixed(1)} mm</b>
      <svg aria-hidden="true" height="9"><rect width="${(v/320*100).toFixed(2)}%" height="9" rx="3"/></svg></div>`;
    return `<table class="balance-table" aria-label="Minimum contact share for ${kg} kg, two equipment assumptions">
      <thead><tr><th scope="col">Upper gear</th>${names.map(name=>`<th scope="col">${name}</th>`).join('')}</tr></thead>
      <tbody>${rows.join('')}</tbody></table>
      <p class="fine">Both cases assign all remaining gear to the lower body. The second counts 9.5 kg of interfaces and supports with the boxes. Each number uses the finer simulation step.</p>
      ${pairs.some(p=>p.kg===kg&&p.status==='unverified')?'<p class="fine">Both time steps recorded a tilt stop in the forward test with supports. The coarser run failed two numerical checks, so the result remains unverified.</p>':''}
      <div class="depth-check"><h3>Can the model represent the position of the boxes?</h3>
      <p>The model and drawing disagree at ${kg} kg. Even the nearest midpoint between the raised boxes sits ${(closest-best).toFixed(1)} mm farther back than the model can represent under these assumptions.</p>
      ${bar('Closest midpoint in the drawing',closest)}${bar('Farthest midpoint the model allows',best)}
      <p class="fine">Both distances start at the assumed joint depth. We used the 11 mm gap and the most favourable of 4,224 packing variants. The joint position and equipment masses are estimates.</p></div>
      <details><summary>Earlier 40%, 45% and 50% comparisons</summary>${chart(data,kg)}</details>`;
  }
  function start(data,kg){
    if(!data['spatial-start'])return limits(data,kg);
    const rows=data['spatial-start'].filter(r=>r.kg===kg);
    const verdicts=[];
    const row=(origin,label)=>{
      const ctrl=origin==='control';
      const runs=rows.filter(r=>r.origin===origin&&r.mode===(ctrl?'original':'fixedGeometry'));
      const mm=ctrl?0:data['spatial-sweep'].find(r=>r.kg===kg&&r.origin===origin)?.mm;
      const valid=runs.length===(ctrl?1:2)&&[.001,...(ctrl?[]:[.0005])].every(dt=>
        runs.some(r=>r.dt===dt&&r.error===null&&typeof r.ready==='boolean'))&&Number.isFinite(mm);
      const verdict=!valid?'Unverified':runs.every(r=>r.ready)?'Settled':runs.every(r=>!r.ready)?'Still moving':'Mixed';
      verdicts.push(verdict);
      return `<tr><th scope="row">${label}</th>
        <td>${valid?`${(mm/10).toFixed(1)} cm<svg class="shift-bar" height="6" aria-hidden="true"><rect width="${mm.toFixed(2)}%" height="6" rx="3"/></svg>`:'Unavailable'}</td>
        <td class="${verdict==='Still moving'?'balance-cell below':''}"><b>${verdict}</b></td></tr>`;
    };
    return `<p>We tried two ways to line up the full-body drawing with the simulation, using the hips or the waist. The bars show how far the combined centre of mass moved back in the standing drawing.</p>
      <table class="balance-table start-check" aria-label="Starting balance at ${kg} kg">
      <thead><tr><th scope="col">Model</th><th scope="col">Shift back</th><th scope="col">After 4 s</th></tr></thead>
      <tbody>${row('control','Original')}${row('hip','Hip reference')}${row('waist','Waist reference')}</tbody></table>
      ${verdicts.join() === 'Settled,Still moving,Still moving'?
        '<p>Both rear positions failed to settle at both time steps, even with the original wall contact restored at the start. A separate check found that keeping the lower body in its old pose would require the wall to pull on the upper contact. This model only allows pushing.</p>':''}
      <p class="fine">One example body shape, 62.1 kg of estimated equipment. This tests the simulated starting pose. It cannot establish real-world performance.</p>
      <details class="prior-balance"><summary>Earlier climbs with the weight centred</summary>
        <p>These runs kept the gear at the segment centres. Each number shows the smallest share of wall force at either contact. The line marks 10%. Bars run from 0 to 50%.</p>
        ${limits(data,kg)}</details>`;
  }
  function panel(data){
    return `<div id="balance-study">
      <div class="line"><h3>Choose wearer mass</h3>
        <div class="filters mass-buttons" role="group" aria-label="Simulated person mass">
          <button type="button" data-balance="60" aria-pressed="false">60 kg</button>
          <button type="button" data-balance="110" aria-pressed="false">110 kg</button>
          <button type="button" data-balance="120" aria-pressed="true">120 kg</button>
        </div>
      </div>
      <div class="balance-chart" aria-live="polite">${start(data,120)}</div>
    </div>`;
  }
  function mount(root,data){
    const buttons=root.querySelectorAll('[data-balance]');
    for(const button of buttons)button.onclick=()=>{
      for(const b of buttons)b.setAttribute('aria-pressed',b===button);
      root.querySelector('.balance-chart').innerHTML=start(data,+button.dataset.balance);
    };
  }
  return {mount,panel,chart,lookup,limits,start};
})();
if(typeof module!=='undefined')module.exports=balanceView;
