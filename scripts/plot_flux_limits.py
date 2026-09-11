"""Saved numerical limitations, explicitly not hardware validation."""
import json,hashlib,argparse
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():p.error('Fresh output required')
paths=[Path('work/r12-implicit-flux-waves-v4/summary.json'),Path('work/r13-flux-endpoint-recoil-v1/summary.json')]
wave,recoil=[json.loads(p.read_text()) for p in paths];rows=[r for r in wave['rows'] if 'continuum_gradient_error' in r]
fig,axes=plt.subplots(1,2,figsize=(11,4.8),layout='constrained')
axes[0].plot([r['cells'] for r in rows],[100*r['continuum_gradient_error'] for r in rows],'-o',color='#196a8a')
axes[0].set(xscale='log',xlabel='Cable cells',ylabel='Transverse wave amplitude error (%)',title='Implicit time solver: spatial diffusion remains')
axes[0].annotate('9.23% at 512 cells',xy=(512,9.2317),xytext=(80,35),arrowprops={'arrowstyle':'->','color':'#555555'})
axes[1].plot([r['cells'] for r in recoil['rows']],[r['angular_momentum_error'] for r in recoil['rows']],'-s',color='#196a8a')
axes[1].set(xscale='log',yscale='log',xlabel='Cable cells',ylabel='Angular momentum error (kg m²/s)',title='Endpoint recoil: angular error is not zero')
for ax,ticks in zip(axes,((32,128,512),(8,16,32,64))):
    ax.set_xticks(ticks,labels=[str(n) for n in ticks]);ax.set_xticks([],minor=True);ax.grid(alpha=.2);ax.spines[['top','right']].set_visible(False)
fig.suptitle('Candidate-solver limitations — smaller errors do not mean full-system validation',fontsize=13)
a.output.mkdir(parents=True);fig.savefig(a.output/'limits.png',dpi=160)
(a.output/'sources.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},indent=2))
