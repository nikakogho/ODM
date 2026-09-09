"""Render recorded state, not a fabricated launch animation."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=json.loads(a.input.read_text());f=r['frames'];t=[x['time_s'] for x in f]
    fig,axes=plt.subplots(1,3,figsize=(14,4))
    axes[0].plot(t,[x['x'] for x in f],label='Projectile position')
    axes[0].plot(t,[x['paid'] for x in f],label='Paid cable length')
    axes[0].axhline(r['parameters']['receiver_position'],color='black',ls='--',label='Receiver')
    axes[0].set(xlabel='Time (s)',ylabel='Metres',title='Capture, overrun, slack retrieval')
    axes[1].plot(t,[x['tension_n'] for x in f]);axes[1].axhline(100,color='black',ls='--')
    axes[1].set(xlabel='Time (s)',ylabel='Line tension (N)',title='Actual elastic tension')
    axes[2].plot(t,[x['u'] for x in f],label='Payout rotor')
    axes[2].plot(t,[x['drive_u'] for x in f],label='Drive (line-equivalent)')
    axes[2].set(xlabel='Time (s)',ylabel='Line-equivalent speed (m/s)',title='Separate rotors; no speed reset',xlim=(0,1.))
    axes[0].legend(fontsize=7);axes[2].legend(fontsize=7)
    fig.suptitle('R14 fixed-fixture 1D join benchmark — not a physical launch or human-motion prediction',fontsize=11)
    fig.tight_layout();fig.savefig(a.output,dpi=150)

if __name__=='__main__':main()
