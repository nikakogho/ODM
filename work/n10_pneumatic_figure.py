"""Plot saved reference evidence, not a newly simulated trajectory."""
import json,zipfile,hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

source=Path('work/n10-pneumatic-reference-v1/histories.zip')
output=Path('work/n10-pneumatic-figure-v1');output.mkdir(exist_ok=False)
fig,axes=plt.subplots(2,1,figsize=(9,6.4),sharex=True,layout='constrained')
with zipfile.ZipFile(source) as archive:
    for name,label,color,style in [('release_then_power_loss','Exhaust works','#1565c0','-'),('blocked_exhaust','Exhaust blocked','#c45100','--')]:
        doc=json.loads(archive.read(name+'.json'));history=doc['history']
        # Plot every saved observation; no synthetic extrapolated samples.
        t=[r['time_s'] for r in history]
        pressure=[(r['chamber_pressure_Pa']-doc['summary']['parameters']['ambient_pressure'])/1e5 for r in history]
        force=[r['pad_force_N']/1000 for r in history]
        axes[0].plot(t,pressure,label=label,color=color,linestyle=style,lw=2)
        axes[1].plot(t,force,label=label,color=color,linestyle=style,lw=2)
for ax in axes:
    ax.axvline(.15,color='.35',linestyle=':',lw=1.4)
    ax.grid(alpha=.2);ax.set_xlim(0,.45);ax.spines[['top','right']].set_visible(False)
axes[0].set_ylabel('Release chamber\npressure above ambient (bar)')
axes[1].set_ylabel('Pad force (kN)\nOne provisional caliper')
axes[1].set_xlabel('Time (s)')
axes[0].legend(loc='lower right',frameon=False)
axes[0].text(.155,axes[0].get_ylim()[1]*.92,'Power removed',fontsize=10,color='.2')
fig.suptitle('Losing power does not apply the brake if pressure is trapped',fontsize=14)
fig.supxlabel('Saved fixed-housing reference; assumed spring/flow geometry, not a calibrated PFS47 or cable mission.',fontsize=9)
fig.savefig(output/'pressure-and-pad-force.png',dpi=160)
(output/'source.json').write_text(json.dumps(dict(archive=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),figure_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Historical pneumatic-reference-v1 evidence, no rerun or full cable trajectory implied'),indent=2),encoding='utf-8')
