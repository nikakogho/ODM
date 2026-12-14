// Minimum across all force evaluations. Every comparison keeps the same gear total.
const balanceView=(()=>{
  const names=['Quiet','Forward','Reverse'];
  const signs=[0,1,-1];
  function lookup(data,kg,f,sign){
    const match=r=>r.lower===f&&r.sign===sign&&r.dt_s===.00025;
    if(kg===120&&sign===1){
      if(f===.45){
        const row=data['carried-balance'].rows.find(r=>
          r.variant==='retained'&&r.kg===120&&r.sign===1&&r.dt_s===.00025);
        return row&&{...row.case,audit:row.audit,numerical:Object.values(row.case.numerical_gates).every(Boolean)};
      }
      return data['carried-split'].rows.find(match);
    }
    return data[kg===120?'carried-reverse':'carried-light'].rows.find(match);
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
      <div class="balance-scale" aria-hidden="true"><i style="width:${(v*200).toFixed(2)}%"></i></div>
    </td>`;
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
      <tbody>${results.join('')}</tbody></table>`;
  }
  function panel(data){
    return `<div id="balance-study">
      <div class="line"><h3>Does the direction matter?</h3>
        <div class="filters mass-buttons" role="group" aria-label="Simulated person mass">
          <button type="button" data-balance="60" aria-pressed="false">60 kg</button>
          <button type="button" data-balance="120" aria-pressed="true">120 kg</button>
        </div>
      </div>
      <p>The model has two wall contacts. Each cell shows the smallest share of wall force carried by either contact during one simulated climb. The line marks the 10% minimum. Bars run from 0 to 50%.</p>
      <div class="balance-chart" aria-live="polite">${chart(data,120)}</div>
      <p>Each row assigns a different share of the same 62.143 kg equipment estimate to the lower segment. We recalculated the starting balance for each row. The actual split is unknown.</p>
    </div>`;
  }
  function mount(root,data){
    const buttons=root.querySelectorAll('[data-balance]');
    for(const button of buttons)button.onclick=()=>{
      for(const b of buttons)b.setAttribute('aria-pressed',b===button);
      root.querySelector('.balance-chart').innerHTML=chart(data,+button.dataset.balance);
    };
  }
  return {mount,panel,chart,lookup};
})();
if(typeof module!=='undefined')module.exports=balanceView;
