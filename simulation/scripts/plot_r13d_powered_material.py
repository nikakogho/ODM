"""Plot the saved fixed-topology common-state powered reference."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'results/r13d-powered-material/campaign'
report=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
for row in report['rows']:
    trace=row['trace']; t=[x['time']*1e6 for x in trace]
    label=f"{row['mode']}, dt={row['dt']*1e6:g} us"
    for ax,key in zip(axes.flat,('current','motor_speed','gear_torque','energy_error')):
        offset=trace[0][key] if key=='motor_speed' else 0.
        ax.plot(t,[x[key]-offset for x in trace],label=label)
for ax,title,y in zip(axes.flat,('Motor current: PWM versus isolation snubber','Motor speed change from initial 32 rad/s','Compliant gearbox torque evolves with rotor angles','Combined electrical + mechanical energy residual'),('A','Change (rad/s)','N m','J')):
    ax.set(title=title,xlabel='Time (microseconds)',ylabel=y); ax.grid(alpha=.25); ax.legend(fontsize=8)
fig.suptitle('R13 fixed-topology powered material reference\n100 us, provisional soft cable; not yet protection switching or supported ascent',fontsize=12)
fig.savefig(folder/'powered-material.png',dpi=150)
