"""Saved-state component traces; baseline evidence, not a qualification badge."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def run(output):
    if output.exists():raise ValueError('Fresh figure output required')
    output.mkdir(parents=True)
    inputs=[Path('work/n10-arming-screen-v2/1e-08.json'),Path('work/n10-arming-active-subspace-v1/1e-08.json')]
    colors=['#b35023','#235a91'];labels=['Original caliper inlet: fast, hotter','10x smaller inlet: slower, cooler']
    fig,axes=plt.subplots(2,1,figsize=(11,7.5),sharex=True,layout='constrained')
    for path,color,label in zip(inputs,colors,labels):
        data=json.loads(path.read_bytes());rows=data['samples'];t=np.array([r['t'] for r in rows])
        pressure=np.array([r['gauge_pressure_Pa'][1] for r in rows])/1000
        temperature=np.array([r['gas_temperature_K'][2] for r in rows])-273.15
        axes[0].plot(t,pressure,color=color,label=label,lw=2)
        axes[1].plot(t,temperature,color=color,lw=2)
        at=data['first_sampled_ready_s'];axes[0].axvline(at,color=color,ls=':',lw=1)
        axes[0].text(at+.14,300,f'Ready: {at:.2f} s',rotation=90,color=color,va='bottom',fontsize=11)
        idx=int(np.argmax(temperature));point=(t[idx]+.35,temperature[idx]+6) if path==inputs[0] else (7.4,77.)
        axes[1].annotate(f'Peak: {temperature[idx]:.1f} C',xy=(t[idx],temperature[idx]),xytext=point,color=color,fontsize=12)
    axes[0].axhline(85*6894.757293/1000,color='#555555',ls='--',lw=1)
    axes[0].text(12.7,651,'Required release pressure: 586 kPa',ha='right',fontsize=10)
    axes[1].axhline(100.,color='#555555',ls='--',lw=1)
    axes[1].text(12.7,102,'Conservative screen; brake rating unknown',ha='right',fontsize=10)
    axes[0].set_ylabel('Active chamber gauge pressure (kPa)');axes[1].set_ylabel('Active chamber gas temperature (C)');axes[1].set_xlabel('Time since startup (s)')
    for ax in axes:
        ax.axvspan(0,3,color='#dddddd',alpha=.35);ax.grid(alpha=.18)
        ax.spines[['top','right']].set_visible(False);ax.tick_params(labelsize=11)
    axes[0].legend(loc='lower right',fontsize=10)
    axes[0].set_ylim(0,680);axes[1].set_ylim(15,140);axes[1].set_xlim(0,13)
    fig.suptitle('Brake release: pressure, temperature and waiting time\nSame supported air model; charging ends at 3 seconds',fontsize=15)
    fig.supxlabel('Both cases have passing numerical refinement pairs; slower case uses an exact state reduction.\nProvisional component-model inputs. No full service-cycle or hardware qualification.',fontsize=10)
    fig.savefig(output/'arming-tradeoff.png',dpi=150)
    receipt=dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__)
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
