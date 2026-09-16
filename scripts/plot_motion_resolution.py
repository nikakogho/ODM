"""Plot only completed, accepted full-motion mesh evidence."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    summary=json.loads((q.input/'summary.json').read_text())
    if summary.get('passed') is not True:p.error('Accepted completed mesh campaign required')
    if q.output.exists():p.error('Fresh output required')
    paths=[q.reference,q.input/'8.json',q.input/'16.json',q.input/'summary.json']
    rows=[json.loads(path.read_text())['trace'] for path in paths[:3]];time=np.array([x['time'] for x in rows[0]])
    if any(len(r)!=len(time) or not np.array_equal(time,[x['time'] for x in r]) for r in rows):p.error('Aligned complete sampled clocks required')
    fig,axes=plt.subplots(3,1,figsize=(9,9),sharex=True,layout='constrained')
    colors=['#787878','#0072b2','#d55e00'];styles=['-', '--', ':']
    for n,r,color,style in zip((4,8,16),rows,colors,styles):
        axes[0].plot(time,[1000*x['body_height'] for x in r],color=color,ls=style,label=f'{n} cable cells',lw=1.7)
        axes[2].plot(time,[abs(x['current']) for x in r],color=color,ls=style,lw=1.3)
    for a,b,label,color in [(rows[0],rows[1],'4 minus 8 cells',colors[1]),(rows[1],rows[2],'8 minus 16 cells',colors[2])]:
        axes[1].plot(time,[(x['body_height']-y['body_height'])*1e6 for x,y in zip(a,b)],label=label,color=color)
    axes[0].set_ylabel('Body rise (mm)');axes[1].set_ylabel('Height difference (micrometres)');axes[2].set_ylabel('Motor current magnitude (A)');axes[2].set_xlabel('Simulated time (s)')
    axes[0].legend(loc='lower right');axes[1].legend(loc='best');axes[1].axhline(0,color='#777777',lw=.6)
    for ax in axes:ax.grid(alpha=.2);ax.axvline(.3,color='#555555',lw=.8,ls='--')
    axes[0].set_title('Same simulated rise and powered stop, finer cable meshes\nVertical preattached reference; 120 kg person + 40 kg carried mass')
    axes[2].set_title('Current demand is an assumed-model result, not a verified motor rating',fontsize=10)
    q.output.mkdir(parents=True);fig.savefig(q.output/'motion-resolution.png',dpi=150);plt.close(fig)
    (q.output/'sources.json').write_text(json.dumps({str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in paths+[Path(__file__)]},indent=2))
