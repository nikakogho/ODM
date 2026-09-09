"""Saved scientific plots of completed fixed-carrier experiments, not animation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.run_regression import manifest


def select(reports,dt=None):
    rows=[]; excluded=0; signatures=[]
    for report in reports:
        if report.get('sources_unchanged') is not True or report.get('fixture_unchanged') is not True or not report.get('source_manifest'):
            raise ValueError('Source-bound, unchanged inputs required')
        if report.get('method')!='monolithic-endpoint-coulomb-discrete-gradient' or not report.get('physical_parameters'):
            raise ValueError('Explicit endpoint-Coulomb parameters required')
        signatures.append(json.dumps([report['physical_parameters'],report['tail_force_N'],report['amplitude_Nm']],sort_keys=True))
        for row in report['rows']:
            trace=row['trace']
            complete=row['failure'] is None and row['restart_exact'] is True and bool(trace) and abs(trace[-1]['time']-row['duration'])<1e-12
            if not complete: excluded+=1; continue
            if dt is not None and row['dt']!=dt: continue
            if not all(np.isfinite(p[k]) for p in trace for k in ('time','omega_rad_s','maximum_tension_N','heat_J','numerical_loss_J')):
                raise ValueError('Nonfinite plot data')
            times=[p['time'] for p in trace]
            if any(b<=a for a,b in zip(times,times[1:])): raise ValueError('Nonmonotonic saved clock')
            rows.append(row)
    if len(set(signatures))!=1: raise ValueError('Different physical experiments cannot share this comparison')
    if not rows: raise ValueError('No completed cases selected')
    return rows,excluded


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--dt',type=float); p.add_argument('reports',type=Path,nargs='+'); a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    raw=[path.read_bytes() for path in a.reports]; reports=[json.loads(b) for b in raw]
    rows,excluded=select(reports,a.dt); before=manifest(); a.output.mkdir(parents=True)
    fig,axes=plt.subplots(2,2,figsize=(10,6.7),layout='constrained')
    fields=[('omega_rad_s',1.,'Shaft speed [rad/s]'),('maximum_tension_N',1.,'Largest cable tension [N]'),
            ('heat_J',1000.,'Friction work [mJ]'),('numerical_loss_J',1e6,'Numerical kinetic loss [microjoules]')]
    colors=plt.get_cmap('tab10'); meshes=sorted({r['mesh'] for r in rows}); steps=sorted({r['dt'] for r in rows},reverse=True)
    for row in rows:
        trace=row['trace']; label=f"mesh {row['mesh']}, step {row['dt']*1e6:g} us"
        color=colors(meshes.index(row['mesh'])%10); style=('-', '--', ':', '-.')[steps.index(row['dt'])%4]
        for axis,(field,scale,title) in zip(axes.flat,fields):
            axis.plot([p['time']*1000 for p in trace],[p[field]*scale for p in trace],label=label,color=color,ls=style,lw=1.7)
            axis.set(xlabel='Simulated time [ms]',ylabel=title); axis.grid(alpha=.2)
    axes[0,0].legend(fontsize=9)
    fig.suptitle('R13 fixed-carrier pulse: completed runs still require refinement',fontsize=13)
    fig.supxlabel(f"Constant {reports[0]['tail_force_N']:g} N tail; {reports[0]['amplitude_Nm']:g} N m torque pulse. No body/harness/drive join.\n"
                  f"{excluded} incomplete cases not plotted; their failures remain in the source reports.",fontsize=10)
    fig.savefig(a.output/'comparison.png',dpi=150); plt.close(fig)
    for i,b in enumerate(raw): (a.output/f'input-{i}.json').write_bytes(b)
    summary=dict(inputs={str(path):hashlib.sha256(b).hexdigest() for path,b in zip(a.reports,raw)},
                 selected=[dict(mesh=r['mesh'],dt=r['dt'],root_tolerance_m_s=r['root_tolerance_m_s']) for r in rows],
                 incomplete_excluded=excluded,source_manifest=before,sources_unchanged=before==manifest(),
                 inputs_unchanged=all(b==path.read_bytes() for path,b in zip(a.reports,raw)),
                 scope='Plot of saved experimental results, not a passing numerical audit or physical qualification.')
    (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__=='__main__': main()
