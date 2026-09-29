"""Bounded Radau comparison using the same driven RHS and physical Jacobian."""
from pathlib import Path
import hashlib,json
import numpy as np
from scripts import n05_stiff_interval as stiff,artifact_json
from work.n09_route_development import retrieve_probe as probe


def main():
    out=Path('work/n09-radau-preload-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();src={**probe.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};original=stiff.solve_ivp
    def solve(fun,span,initial,**kwargs):
        return original(fun,span,initial,**{**kwargs,'method':'Radau'})
    rows=[]
    try:
        stiff.solve_ivp=solve
        for name,duration in [('short',.1),('join',1.05)]:
            r=probe.run(duration);r['actual_solver']='Radau';r['solver_override_sources']=src
            for row in r['intervals']:
                row['adapter_requested_method']=row['method'];row['method']='Radau'
            r['solver_override_sources_unchanged']=src=={**probe.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
            if name=='short' and r['completed']:
                old=json.loads(Path('work/n09-driven-preload-v2/local-short.json').read_text())
                r['short_bdf_difference']=dict(q_SI=float(np.max(abs(np.array(r['final_state']['drive']['q'])-old['final_state']['drive']['q']))),
                    v_SI=float(np.max(abs(np.array(r['final_state']['drive']['v'])-old['final_state']['drive']['v']))),
                    circuit_SI=float(np.max(abs(np.array(r['final_state']['drive']['circuit'])-old['final_state']['drive']['circuit']))))
            (out/(name+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8')
            row={k:r[k] for k in ('completed','accepted_end_s','failure','energy_passed','sources_unchanged','solver_override_sources_unchanged','wall_s')};rows.append(row);print(name,row,flush=True)
            if not r['completed']:break
    finally:stiff.solve_ivp=original
    (out/'summary.json').write_text(artifact_json.dumps(dict(cases=rows,actual_solver='Radau',production_default_changed=False,mission_qualified=False)),encoding='utf-8')


if __name__=='__main__':main()
