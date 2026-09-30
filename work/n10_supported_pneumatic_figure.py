"""Plot saved physical samples only; never synthesize a successful trajectory."""
import json,hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

paths=[Path('work/n10-supported-pneumatic-v3/summary.json'),Path('work/n10-supported-pneumatic-blocked-v3/summary.json')]
rows=[json.loads(p.read_text()) for p in paths]
if any(not r['completed'] or not r['sources_unchanged'] or len(r['samples'])!=351 for r in rows):raise ValueError('Complete source-frozen sampled cases required')
out=Path('work/n10-supported-pneumatic-figure-v3');out.mkdir(exist_ok=False)
fig,axes=plt.subplots(2,2,figsize=(10,6.2),sharex=True,layout='constrained')
for row,label,color,style in zip(rows,('Normal exhaust','Blocked exhaust'),('#2375ad','#b54035'),('-','--')):
    samples=row['samples'];t=[s['time_s'] for s in samples];initial=samples[0]['payload_down_m']
    series=([1000*(s['payload_down_m']-initial) for s in samples], [s['payload_speed_m_s'] for s in samples],
            [s['brake_torque_Nm'] for s in samples],[(s['chamber_pressure_Pa']-101325)/1e5 for s in samples])
    for ax,y in zip(axes.flat,series):ax.plot(t,y,label=label,color=color,linestyle=style,lw=1.8)
for ax,title,ylabel in zip(axes.flat,('Payload displacement','Payload velocity','Available brake torque','Release-chamber pressure'),('Downward travel (mm)','Downward speed (m/s)','Torque (N m)','Gauge pressure (bar)')):
    ax.set_title(title,loc='left',fontsize=11);ax.set_ylabel(ylabel);ax.grid(alpha=.2);ax.axvline(.06,color='.4',lw=1,ls=':');ax.set_xlim(0,.35)
for ax in axes[1]:ax.set_xlabel('Time (s)')
axes[0,0].legend(frameon=False,fontsize=9)
fig.suptitle('120 kg fixed-winch simulation | release power removed at 0.06 s\nProvisional pneumatic model; not the wearable assembly or measured hardware',fontsize=12)
fig.savefig(out/'motion-and-braking.png',dpi=160)
(out/'sources.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (*paths,Path(__file__))},indent=2),encoding='utf-8')
print(out/'motion-and-braking.png')
