"""Static scientific figure from completed saved baseline phases only."""
import argparse,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output directory required')
    paths=[a.input/f'baseline-stage-{i}.json' for i in range(6)]
    if not all(x.exists() for x in paths):p.error('Both completed baseline cycles required')
    data=[json.loads(x.read_text()) for x in paths];rows=[r for stage in data for r in stage['trace']]
    status='Baseline only; independent restart verification pending.'
    summary=a.input/'summary.json'
    if summary.exists():
        paths.append(summary);passed=json.loads(summary.read_text())['passed'];status='Baseline and declared restart checks passed.' if passed else 'Baseline completed; one or more verification gates failed.'
    # Startup records speed magnitude. Motion is an invariant vertical reference,
    # so use its absolute vertical speed rather than inventing a signed sample.
    t=np.array([r['time'] for r in rows]);height=np.array([r['body_height'] for r in rows])*1000;speed=np.array([r['body_speed'] if 'body_speed' in r else abs(r['body_vertical_speed']) for r in rows])*1000;current=abs(np.array([r['current'] for r in rows]))
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    fig,axs=plt.subplots(3,1,figsize=(11,8),sharex=True,gridspec_kw={'height_ratios':[1,1,1.2]})
    palette={'motion':'#2878b5','handover':'#d98c20','startup':'#2c9870'}
    start=0.
    for stage in data:
        end=stage['trace'][-1]['time'];phase=stage['trace'][0]['phase']
        for ax in axs:ax.axvspan(start,end,color=palette[phase],alpha=.09,lw=0)
        start=end
    axs[0].plot(t,height,color='#18354e',lw=1.6);axs[0].set_ylabel('Body rise (mm)')
    for i in (2,5):
        r=data[i]['trace'][-1];axs[0].plot(r['time'],r['body_height']*1000,'o',color='#18354e');axs[0].annotate(f"Cycle {i//3+1}: {r['body_height']*1000:.2f} mm",(r['time'],r['body_height']*1000),xytext=(-8,-22),textcoords='offset points',ha='right')
    axs[1].plot(t,speed,color='#18354e',lw=1.4);axs[1].axhline(0,color='#777777',lw=.7);axs[1].set_ylabel('Body speed (mm/s)')
    axs[2].plot(t,current,color='#18354e',lw=1.4,label='Actual modeled current magnitude');axs[2].axhline(100,color='#b73d36',ls='--',lw=1,label='100 A catalogue value: convention unverified')
    axs[2].set_ylabel('Motor current magnitude (A)');axs[2].set_xlabel('One continuous simulation clock (s)');axs[2].legend(loc='lower left',fontsize=9)
    for ax in axs:ax.grid(alpha=.2);ax.margins(x=.01)
    axs[0].legend(handles=[Patch(facecolor=palette[k],alpha=.25,label=v) for k,v in [('motion','Powered lift and stop'),('handover','Brake handover'),('startup','Motor preload / brake release')]],loc='upper left',fontsize=9,ncol=1)
    fig.suptitle('Two short lift–stop–brake–restart cycles',fontsize=15,y=.98)
    fig.text(.08,.045,status,fontsize=11)
    fig.text(.08,.018,'160 kg translating reference, preattached cable. No launch, rotating harness or hardware qualification.',fontsize=10)
    fig.tight_layout(rect=(0,.07,1,.95));a.output.mkdir(parents=True);fig.savefig(a.output/'supported-cycles.png',dpi=160);plt.close(fig)
    manifest=dict(inputs={str(x.resolve()):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths},source=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),status=status,rows=len(rows))
    (a.output/'manifest.json').write_text(json.dumps(manifest,indent=2));print(manifest)
