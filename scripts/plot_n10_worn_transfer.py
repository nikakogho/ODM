"""Saved observations of the retained one-shot worn-brake transfer failure."""
import argparse
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def run(source,output):
    if output.exists():raise ValueError('Fresh figure output required')
    doc=json.loads(source.read_bytes())
    if doc.get('variant')!='worn_6mm' or doc['passed'] or doc['holding_check']['passed'] or doc['failure'] is not None:
        raise ValueError('Declared completed, failed-holding worn case required')
    rows=[r for r in doc['samples'] if r['time_s']>=2.6-1e-12]
    t=[r['time_s'] for r in rows]
    fig,axes=plt.subplots(2,1,figsize=(10,6.5),sharex=True,layout='constrained')
    fig.get_layout_engine().set(rect=(0,.11,1,.88))
    axes[0].plot(t,[r['capacity_Nm'] for r in rows],color='#276b9a',lw=2)
    axes[0].set_ylabel('Available brake torque (N m)')
    axes[0].annotate('3.00 s: transfer check fails\n0 N m available',xy=(3.,0),xytext=(2.63,32),fontsize=11,
        arrowprops=dict(arrowstyle='->',color='#555555'))
    axes[0].annotate('3.15 s: 76.8 N m\nNo new check is made',xy=(3.15,76.7977165),xytext=(3.42,43),fontsize=11,
        arrowprops=dict(arrowstyle='->',color='#555555'))
    axes[1].plot(t,[r['current_A'] for r in rows],color='#b25d19',lw=2)
    axes[1].set_ylabel('Actual motor current (A)');axes[1].set_xlabel('Physical simulation time (s)')
    axes[1].text(.98,.12,'Motor remains powered; no isolated hold',transform=axes[1].transAxes,ha='right',fontsize=11)
    for ax in axes:
        ax.axvline(2.8,color='#777777',ls=':',lw=1);ax.axvline(3.,color='#777777',ls='--',lw=1)
        ax.grid(alpha=.2);ax.set_xlim(min(t),max(t))
    fig.suptitle('Worn-brake case: nominal transfer fails, motor support remains',fontsize=15)
    fig.text(.5,.025,'Dotted: vent requested at 2.8 s. Dashed: one-shot check at 3.0 s.\nSaved 120 kg fixed-housing simulation; provisional wear/actuation data, not hardware validation.',ha='center',fontsize=10)
    output.mkdir(parents=True);fig.savefig(output/'worn-transfer.png',dpi=150,bbox_inches='tight');plt.close(fig)
    manifest=dict(sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,Path(__file__))},simulation_passed=False,scope='Actual saved 10 ms observations only; no extrapolated corrected trajectory.')
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
