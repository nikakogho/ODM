"""Plot only saved short-probe samples; do not imply a long validated motion."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('summary',type=Path); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args()
    if args.output.exists(): raise SystemExit('Refusing to overwrite plot')
    report=json.loads(args.summary.read_text(encoding='utf-8'))
    fig,axes=plt.subplots(1,3,figsize=(14,4.6),layout='constrained')
    for row in report['rows']:
        trace=row['trace']
        if not trace: continue
        time=[t['time']*1e6 for t in trace]; label=f"{row['cells']} cells, {row['macrosteps']} intervals"
        axes[0].plot(time,[t['normal'] for t in trace],'.-',label=label)
        axes[1].plot(time,[(t['receiver_position'][0]-trace[0]['receiver_position'][0])*1e6 for t in trace],'.-',label=label)
        axes[2].plot(time,[t['energy_error'] for t in trace],'.-',label=label)
    for ax,ylabel in zip(axes,('Minimum guide normal load (N/m)','Receiver x displacement (micrometers)','Total energy residual (J)')):
        ax.set(xlabel='Time (microseconds)',ylabel=ylabel); ax.grid(alpha=.2); ax.legend(fontsize=8)
    fig.suptitle('Stiff cable + passive receiver/floor: 10-microsecond diagnostic only\nNot the final wall-ascent geometry; spatial convergence and useful-duration runtime remain open')
    fig.savefig(args.output,dpi=150)
