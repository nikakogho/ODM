"""Plot saved thermal evidence, without rerunning or altering the simulation."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('summary',type=Path); args=parser.parse_args()
    report=json.loads(args.summary.read_text(encoding='utf-8'))
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    for row in report['rows']:
        if row['dt']!=1e-6: continue
        trace=row['trace']; t=np.array([x['time'] for x in trace])*1e3
        label=f"initial motor {row['initial_motor_temperature']:g} C"
        axes[0,0].plot(t,[(x['motor_temperature']-trace[0]['motor_temperature'])*1e6 for x in trace],label=label)
        axes[0,1].plot(t,[x['motor_cooling']*1e3 for x in trace],label=label)
        axes[1,0].plot(t,[x['current'] for x in trace],label=label)
        axes[1,1].plot(t,[x['energy_error'] for x in trace],label=label+' energy')
        axes[1,1].plot(t,[max(abs(v) for v in x['partition_error']) for x in trace],linestyle='--',label=label+' partition')
    titles=['Tiny temperature change on this short interval','Signed heat to environment (negative = absorbed)','Electrical response includes temperature-dependent resistance','Numerical balance residuals, not physical heat']
    labels=['Motor temperature change (microkelvin)','Cooling ledger (mJ)','Motor current (A)','Residual (J)']
    for ax,title,ylabel in zip(axes.flat,titles,labels):
        ax.set(title=title,xlabel='Simulated time (ms)',ylabel=ylabel); ax.grid(alpha=.25); ax.legend(fontsize=8)
    fig.suptitle('R13 thermal join: 0.1 ms provisional hot/cold checks\nNot a warm-up/endurance or hardware validation',fontsize=14)
    fig.savefig(args.summary.with_name('thermal-checks.png'),dpi=150)
