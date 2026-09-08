"""Seeded and contact-refined common inventory-impulse campaign."""
from dataclasses import replace,asdict
import argparse
import hashlib
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_inventory_contact as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_inventory_contact import fixture
from simulation.scripts.run_regression import manifest
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite impulse evidence')
    out.mkdir(parents=True); before=manifest(); rng=np.random.default_rng(13304); cases=[]
    for i in range(20):
        speed=float(-rng.uniform(.001,.2)); model,state=fixture(speed)
        mu=float(rng.uniform(.1,.5)); contact=replace(model.contact,mu_static=mu,mu_kinetic=min(mu,.2))
        boundary=m.prior.Boundary(15,'empty',float(rng.uniform(0.,.8)))
        cases.append((f'seeded_{i:02d}',model,state,contact,boundary))
    for order in (4,8):
        model,state=fixture(); cases.append((f'contact_order_{order}',model,state,replace(model.contact,order=order),m.prior.Boundary(15,'empty')))
    inputs={'cases':[{'name':name,'model':asdict(model),'state':asdict(state),'contact':asdict(contact),'boundary':asdict(boundary)} for name,model,state,contact,boundary in cases],
            'source_manifest':before,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Hypothetical retaining stop at each supplied inventory coordinate; no time localization or peak-force prediction.'}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for name,model,state,contact,boundary in cases:
        begin=time.perf_counter()
        try:
            raw=m.assembled(model,state,boundary,contact)
            row={k:v for k,v in raw.items() if k not in ('mass','before_velocity')}
            row.update(name=name,failure=None,elapsed_s=time.perf_counter()-begin)
        except Exception as exc: row={'name':name,'failure':{'type':type(exc).__name__,'reason':str(exc)},'elapsed_s':time.perf_counter()-begin}
        rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
        print(dumps({key:row[key] for key in ('name','failure','elapsed_s')}),flush=True)
    complete=all(r['failure'] is None for r in rows); valid=[r for r in rows if r['failure'] is None]
    refinement=None if not complete else float(np.max(abs(rows[-2]['velocity']-rows[-1]['velocity'])))
    gates={'all_cases_completed':complete,'passive_loss':all(r['unresolved_impact_loss']>=0 for r in valid),
           'force_residual_under_1e_9':all(r['force_residual']<1e-9 for r in valid),
           'energy_residual_under_1e_10':all(abs(r['energy_residual'])<1e-10 for r in valid),
           'retained_normal_impulse':all(min(r['fine_normal_impulses'])>=-1e-12 for r in valid),
           'contact_refinement_under_1e_6':refinement is not None and refinement<1e-6,'inputs_unchanged':before==manifest()}
    report={'passed':all(gates.values()),'R13_complete':False,'gates':gates,'rows':rows,'contact_velocity_refinement':refinement,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest()}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    if complete:
        fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
        for row,order in zip(rows[-2:],(4,8)):
            nodes=(np.polynomial.legendre.leggauss(order)[0]+1)/2
            axes[0].plot(nodes,row['normal_impulses'],'o-',label=f'{order} contact points')
        axes[0].set(xlabel='Fraction around circular route',ylabel='Normal impulse per length (N s/m)'); axes[0].legend()
        axes[1].bar(range(20),[r['unresolved_impact_loss'] for r in rows[:20]])
        axes[1].set(xlabel='Seeded initial condition',ylabel='Unresolved impact loss (J)')
        fig.suptitle('Coupled ideal stop impulse — not peak forces, known heat allocation, or a time-evolving stop')
        fig.savefig(out/'impulse-checks.png',dpi=150)
    print(dumps(gates)); raise SystemExit(0 if report['passed'] else 1)
