"""Scientific plots of saved physical states; no regenerated trajectories."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=Path('work/r13-directional-controlled-motion-v1'));p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():p.error('Fresh output required')
a.output.mkdir(parents=True);data=[json.loads((a.input/f'{n}.json').read_text()) for n in (16,32)]
assert json.loads((a.input/'summary.json').read_text())['passed']
fig,axes=plt.subplots(2,2,figsize=(11,8),layout='constrained');fig.suptitle('Passed 30 mm rise and powered stop — disturbed spatial cable',fontsize=15)
for row,style in zip(data,('-', '--')):
    time=np.array([t['time'] for t in row['trace']]);height=np.array([t['body_height'] for t in row['trace']]);current=np.array([t['current'] for t in row['trace']])
    axes[0,0].plot(time,1000*height,style,label=f"{row['cells']} cells")
    axes[0,1].plot(time,current,style,label=f"{row['cells']} cells")
axes[0,0].axhline(30,color='.4',ls=':',lw=1,label='30 mm target');axes[0,0].set(xlabel='Time (s)',ylabel='Carrier rise (mm)',title='Actual carrier translation')
axes[0,1].set(xlabel='Time (s)',ylabel='Signed motor current (A)',title='Negative current is the winding direction')
row=data[1];n=row['cells'];maximum_closure=0.
for target,style in zip((.01,.1,.3,.7),('-', '--', '-.', ':')):
    sample=min(row['samples'],key=lambda x:abs(x['time']-target));y=np.array(sample['physical']);g=y[14:14+3*n].reshape(n,3)
    points=np.vstack((y[:3],y[:3]+y[6]/n*np.cumsum(g,axis=0)))
    maximum_closure=max(maximum_closure,float(max(abs(points[-1]-y[8:11]))));fraction=np.arange(n+1)/n
    for axis,index in zip(axes[1],(0,2)):axis.plot(fraction,points[:,index]*1000,style,label=f"{sample['time']:.2f} s")
assert maximum_closure<1e-7
for axis,name in zip(axes[1],('X','Z')):axis.set(xlabel='Fraction along deployed cable (0 carrier → 1 receiver)',ylabel=f'{name} displacement (mm)',title=f'Sideways {name} position — 32-cell saved states')
for ax in axes.ravel():ax.grid(alpha=.2);ax.legend(fontsize=9)
fig.text(.5,-.018,'Fixed carrier orientation; pre-attached receiver; exact-state controller. Not harness, launch or hardware validation.',ha='center',fontsize=10)
fig.savefig(a.output/'controlled-spatial-motion.png',dpi=160,bbox_inches='tight');plt.close(fig)
receipt=dict(input_hashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in [a.input/'16.json',a.input/'32.json',a.input/'summary.json']},maximum_reconstructed_endpoint_error_m=maximum_closure,scope='Saved-state plots only; separate physical units and scales on every axis')
(a.output/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
