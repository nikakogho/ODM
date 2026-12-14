// This card compares paired survey drawings independently of the selected build.
const armView=(()=>{
  const options={
    original:['Original model','Arm width scales with height.'],
    relative:['Relative arm sizes','Keep the original middle ratio of arm size to height and vary it across builds.'],
    median:['Survey median','Apply the same median ratio from the survey to each height.'],
    direct:['Individual flexed measurements','Use each flexed measurement as a proxy. A relaxed arm can have a different shape.']
  };
  const poses=[['closer','5° closer'],['original','Original'],['wider','5° wider']];
  const number=n=>n.toLocaleString('en-GB');
  function chart(data,key,taper=false){
    const label=options[key][1],n=number(data.n);
    const rows=poses.map(([pose,title])=>{
      const v=data.cells[pose][key],count=taper?v.tapered:v.hits;
      return `<div class="arm-row"><span>${title}</span><progress class="arm-track" aria-hidden="true" value="${count}" max="${data.n}"></progress><b>${number(count)}</b></div>`;
    });
    return `<p>${label}</p><div class="arm-chart">${rows.join('')}</div>
      <p>Counts show how many of ${n} standing drawings have an upper arm crossing the chest band. Only the arm angle changes between rows.</p>`;
  }
  function panel(data){
    return `<details class="arm-study"><summary>How much does arm position matter?</summary>
      <label>Arm size<select id="arm-size">${Object.entries(options).map(([k,[v]])=>
        `<option value="${k}">${v}</option>`).join('')}</select></label>
      <label><input type="checkbox" id="arm-taper"> Try a narrower chest band at the sides</label>
      <div class="arm-results" aria-live="polite">${chart(data,'original')}</div>
      <p>This separate study leaves the main drawing unchanged. ${source('arm-sections.md','See the comparison')}</p>
      </details>`;
  }
  return {panel,chart};
})();
if(typeof module!=='undefined')module.exports=armView;
