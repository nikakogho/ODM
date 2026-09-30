"""Plot saved fault evidence, with numerical and physical verdicts separated."""
import argparse,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def run(parent,output):
    if output.exists():raise ValueError('Fresh figure output required')
    receipt=json.loads((parent/'summary.json').read_bytes())
    if not receipt['passed'] or not receipt['sources_unchanged']:raise ValueError('Numerically accepted paired campaign required')
    output.mkdir();inputs={};fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,layout='constrained')
    for case in receipt['cases']:
        path=parent/(case['case']+'-1e-08.json');raw=path.read_bytes();inputs[str(path)]=hashlib.sha256(raw).hexdigest();r=json.loads(raw)
        samples=[x for x in r['samples'] if x['time_s']>=.2-1e-12]
        t=np.array([x['time_s'] for x in samples]);pressure=r['model']['caliper_bank']['maximum_gauge_pressure_Pa']-np.array([x['pressure_margins_Pa'][0] for x in samples]);x=1000*(t-.2)
        label=case['case']+(' — survived 100 ms' if case['survived'] else ' — pressure stop')
        line=axes[0].plot(x,pressure/1000,label=label)[0]
        if not case['survived']:axes[0].plot(x[-1],pressure[-1]/1000,'x',color=line.get_color(),markersize=9)
        axes[1].plot(x,[v['state']['drive']['bank_state'][-3] for v in samples],color=line.get_color())
    limit=r['model']['caliper_bank']['maximum_gauge_pressure_Pa']/1000
    axes[0].axhline(limit,color='black',linestyle='--',label=f'Declared inlet limit: {limit:.2f} kPa')
    axes[0].set_ylabel('Manifold gauge pressure (kPa)');axes[0].legend(fontsize=9,loc='lower right')
    axes[1].set_ylabel('Relief opening (fraction)');axes[1].set_xlabel('Time after regulator fails open (ms)')
    axes[1].set_ylim(-.03,1.03)
    for ax in axes:ax.grid(alpha=.2);ax.set_xlim(0,100)
    volume=r['model']['caliper_bank']['supply']['caliper']['reservoir_volume']*1e6
    fig.suptitle(f'{volume:g} mL buffer: larger volume helps, valve failure still matters\nSupported 120 kg point payload; four inlet valves closed',fontsize=13)
    fig.supxlabel('Actual saved common-runtime traces • paired numerical checks passed • not hardware qualification',fontsize=10)
    fig.savefig(output/'relief-fault.png',dpi=150);plt.close(fig)
    inputs[str(parent/'summary.json')]=hashlib.sha256((parent/'summary.json').read_bytes()).hexdigest()
    (output/'receipt.json').write_text(json.dumps(dict(inputs=inputs,generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__),indent=2),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.parent,a.output)
