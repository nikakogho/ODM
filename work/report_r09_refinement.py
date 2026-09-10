"""Report only frozen numerical gates; never interpret them as real accuracy."""
import hashlib
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

paths=[Path('work/r09-compiled-local-reference-pass-v1.json'),Path('work/r09-compiled-64-coarse-v1.json'),
       Path('work/r09-compiled-64-fine-v1.json'),Path('work/r09-compiled-128-coarse-v1.json'),Path('work/r09-compiled-128-fine-v1.json')]
documents=[json.loads(p.read_text()) for p in paths]
if not all(d['sources_unchanged'] for d in documents):raise ValueError('Changed sources in campaign')
if not all(r['reference_pass'] for r in documents[0]['rows']):raise ValueError('Backend reference gate did not pass')
def values(row):
    n=row['cells'];y=row['final']
    return np.array([y[0],y[2+3*n-3],y[1],y[2+6*n-3],row['peak_tension_n']])
comparisons=[]
for name,a,b in [('128-cell timestep',documents[3]['rows'][0],documents[4]['rows'][0]),
                 ('64-to-128-cell mesh',documents[2]['rows'][0],documents[4]['rows'][0])]:
    delta=abs(values(b)-values(a));limits=np.array([.002,.002,.01,.01,2.])
    comparisons.append(dict(name=name,absolute_differences=dict(zip(('paid_m','hook_m','payout_m_s','hook_m_s','peak_n'),map(float,delta))),
                            passed=bool(np.all(delta<limits)) and max(a['maximum_energy_error_j'],b['maximum_energy_error_j'])<.01))
out=Path('work/r09-refinement-v1')
if out.exists():raise ValueError('Refusing overwrite')
out.mkdir();report=dict(comparisons=comparisons,passed=all(v['passed'] for v in comparisons),
                       inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},hardware_predictive=False,
                       scope='0.6 s fixed-outlet launch; no capture, moving-body or full-system qualification')
(out/'summary.json').write_text(json.dumps(report,indent=2))
base=documents[0]['rows']+[documents[1]['rows'][0],documents[3]['rows'][0]]
fine=[documents[2]['rows'][0],documents[4]['rows'][0]]
fig,axes=plt.subplots(2,2,figsize=(10,7),layout='constrained')
labels=['Paid rope length (m)','Hook position (m)','Payout speed (m/s)','Hook speed (m/s)']
for i,ax in enumerate(axes.ravel()):
    ax.plot([r['cells'] for r in base],[values(r)[i] for r in base],'o-',label='Base timestep policy')
    ax.plot([r['cells'] for r in fine],[values(r)[i] for r in fine],'s--',label='Half timestep and Courant fraction')
    ax.set_xscale('log',base=2);ax.set_xticks([16,32,64,128],['16','32','64','128']);ax.set_xlabel('Cable elements')
    ax.set_ylabel(labels[i]);ax.grid(alpha=.2);ax.ticklabel_format(axis='y',style='plain',useOffset=False)
axes[0,0].legend(fontsize=8)
fig.suptitle('Numerical convergence at 0.6 s — not measurement accuracy',fontsize=13)
fig.savefig(out/'convergence.png',dpi=150)
print(json.dumps(report,indent=2))
raise SystemExit(0 if report['passed'] else 1)
