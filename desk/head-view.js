// Use only aggregate observations. Never send motion tracks or survey rows to the browser.
const headView=(()=>{
  function panel(data,source){
    return `<section id="tracking" class="card inset wide comparison-card">
      <div class="line"><h2>How the head moves</h2>${source('head-motion.md','Study')}</div>
      <div class="head-comparison">
        <div>
          <h3>Can we predict the missing marker?</h3>
          <p>We hid one of four points on the performer’s head. Letting the head shift as it turns put the missing point closest to its recorded position.</p>
          <div class="filters" role="group" aria-label="Recording">
            <button type="button" data-track="all" aria-pressed="true">Both climbs</button>
            <button type="button" data-track="01_02" aria-pressed="false">First</button>
            <button type="button" data-track="01_04" aria-pressed="false">Second</button>
          </div>
          <div class="head-errors" aria-live="polite"></div>
        </div>
        <div class="head-offset">
          <h3>Where does the head start?</h3>
          <p>We have no confirmed neutral pose. Change the starting position while keeping the same turns and shoulder strips.</p>
          <div class="filters" role="group" aria-label="Reference position">
            <button type="button" data-origin="other" aria-pressed="true">Other climb</button>
            <button type="button" data-origin="midway" aria-pressed="false">Halfway</button>
            <button type="button" data-origin="own" aria-pressed="false">Same climb</button>
          </div>
          <div class="head-flags" aria-live="polite"></div>
        </div>
      </div>
      <p class="fine">These recordings show one performer. Tracking a point accurately still leaves its position on the mannequin uncertain. The main harness drawing stays unchanged.</p>
    </section>`;
  }
  function mount(root,data){
    const num=n=>n.toLocaleString('en-GB'),errors=data['head-holdout'],flags=data['head-zero'];
    let clip='all',origin='other';
    function update(){
      const row=errors[clip];
      const methods=[['static','Fixed to torso'],['fitted','Turn only'],['moving','Turn and shift']];
      root.querySelector('.head-errors').innerHTML=methods.map(([key,label])=>{
        const value=row[key].median;
        return `<div><span>${label}</span><b>${value.toFixed(1)} mm</b>
          <svg aria-hidden="true" width="100%" height="10"><rect width="${100*value/70}%" height="10" rx="4"/></svg></div>`;
      }).join('')+`<p class="fine">Median error across ${num(row.n)} predictions. Shorter is better.</p>`;
      const f=flags[clip][origin];
      root.querySelector('.head-flags').innerHTML=`<p><strong>${num(f.long)}</strong> of ${num(f.n)} drawings show a shoulder strip crossing the head.</p>
        <p class="fine">The head also crosses the torso in ${num(f.torso)} drawings and sits entirely above the neck in ${num(f.gap)}. Counts can overlap.</p>
        <p class="fine">Same 13 example builds. Strip crossings without either model problem total ${num(f.alone)}.</p>`;
    }
    for(const key of ['track','origin']){
      const buttons=root.querySelectorAll('[data-'+key+']');
      for(const b of buttons)b.onclick=()=>{
        if(key==='track')clip=b.dataset.track;
        else origin=b.dataset.origin;
        for(const other of buttons)other.setAttribute('aria-pressed',b===other);
        update();
      };
    }
    update();
  }
  return {mount,panel};
})();
