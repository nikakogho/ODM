"""Finite-amplitude periodic slack/taut screen; no guide/outlet claim."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import impedance_flux_candidate as c


def case(n,sign,tolerance):
    m=c.material_flux.Material(100.,.2);x=(np.arange(n)+.5)*2*np.pi/n
    g=np.column_stack((1+.03*np.cos(x),.02*np.sin(x),.01*np.cos(2*x)))
    v=sign*np.column_stack((.2*np.sin(x),.1*np.cos(x),.05*np.sin(2*x)))
    start=time.perf_counter();gg,vv,details=c.solve(m,2.,g,v,.01,tolerance)
    return dict(cells=n,sign=sign,tolerance=tolerance,g=gg.tolist(),v=vv.tolist(),initial_slack=int(sum(np.linalg.norm(g,axis=1)<1)),final_slack=int(sum(np.linalg.norm(gg,axis=1)<1)),elapsed_s=time.perf_counter()-start,**details)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--cells',type=int,nargs=3,default=[32,64,128]);a=p.parse_args()
    if a.cells[0]<8 or a.cells[-1]>512 or any(b!=2*c for c,b in zip(a.cells,a.cells[1:])):p.error('Three bounded doubled meshes required')
    if a.output.exists():p.error('Fresh directory required')
    a.output.mkdir(parents=True);files=[Path(__file__),Path(c.__file__),Path(c.material_flux.__file__),Path('scripts/implicit_flux_trial.py')]
    sources={str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in files}
    limits=dict(gradient_pair=.005,velocity_pair=.02,tolerance=1e-5,energy=1e-9)
    (a.output/'manifest.json').write_text(json.dumps(dict(sources=sources,limits=limits),indent=2));rows=[]
    try:
        for sign in (-1,1):
            for n in a.cells:
                row=case(n,sign,1e-9);rows.append(row);(a.output/f'{sign}-{n}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k not in ('g','v')},flush=True)
            row=case(a.cells[-1],sign,1e-11);rows.append(row);(a.output/f'{sign}-{a.cells[-1]}-tight.json').write_text(json.dumps(row,indent=2))
        pairs=[];refined=[]
        for sign in (-1,1):
            selected=[r for r in rows if r['sign']==sign];deltas=[]
            for coarse,fine in zip(selected[:2],selected[1:3]):
                deltas.append({k:float(np.max(abs(np.asarray(coarse[k])-np.asarray(fine[k]).reshape(coarse['cells'],2,3).mean(axis=1)))) for k in ('g','v')})
            pairs.append(deltas);refined.append(max(float(np.max(abs(np.asarray(selected[2][k])-selected[3][k]))) for k in ('g','v')))
        checks=dict(spatial=all(x[-1]['g']<limits['gradient_pair'] and x[-1]['v']<limits['velocity_pair'] for x in pairs),decreasing=all(x[1][k]<x[0][k] for x in pairs for k in ('g','v')),temporal=max(refined)<limits['tolerance'],energy=all(r['maximum_energy_increase']<limits['energy'] for r in rows),mixed=all(0<r['final_slack']<r['cells'] for r in rows),sources_unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,pairs=pairs,tolerance_errors=refined,scope='10 ms periodic nonlinear slack/taut fields at EA100 N. No endpoint, ALE transfer, angular or physical-data qualification.')
        (a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_rows=len(rows)),indent=2));raise
