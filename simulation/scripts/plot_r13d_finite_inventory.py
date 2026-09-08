"""Display saved samples and exact event clocks without interpolating a jump."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('summary',type=Path); args=parser.parse_args()
    report=json.loads(args.summary.read_text(encoding='utf-8'))
    fig,axes=plt.subplots(1,3,figsize=(14,4),layout='constrained')
    for row in report['rows']:
        if row['dt']!=.5e-6: continue
        trace=row['trace']; t=[x['time']*1e6 for x in trace]
        line=axes[0].plot(t,[(x['stored_length']-trace[0]['stored_length'])*1e6 for x in trace],'.-',label=row['name'])[0]
        axes[1].plot(t,[x['stored_rate'] for x in trace],'.',label=row['name'],color=line.get_color())
        for event in row['events']:
            axes[1].axvline(event['time']*1e6,color=line.get_color(),linestyle=':',alpha=.6)
        axes[2].plot(t,[x['energy_error'] for x in trace],'.-',label=row['name'])
    for ax,label in zip(axes,('Inventory change (micrometers reference length)','Rate samples (m/s); dotted lines = events','Energy balance residual (J)')):
        ax.set(xlabel='Time (microseconds)',ylabel=label); ax.grid(alpha=.2); ax.legend(fontsize=8)
    fig.suptitle('Finite reserve events: velocity jumps are not drawn as ramps\nAbrupt full-stop case remains rejected; this is not a complete inventory seal')
    fig.savefig(args.summary.with_name('reserve-events-sampled.png'),dpi=150)
