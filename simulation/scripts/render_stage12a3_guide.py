"""Render driven and passive benchmark traces from saved results."""
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/stage_12a3/guide'


def main():
    driven=json.loads((OUT/'summary.json').read_text()); passive=json.loads((OUT/'passive-guide.json').read_text())
    d=driven['refinements'][-1]['samples']; p=passive['refinements'][-1]['samples']
    fig,axes=plt.subplots(1,2,figsize=(11.5,4.2),layout='constrained')
    axes[0].plot([s['time'] for s in d],[s['required_power'] for s in d])
    axes[0].axhline(0,color='black',linewidth=.7)
    axes[0].set(title='Prescribed feed: contact must exchange power',xlabel='Time (s)',ylabel='Required power into cable (W)')
    axes[1].plot([s['time'] for s in p],[1000*(s['solved_cut']-.5) for s in p])
    axes[1].set(title='Frictionless guide: feed solved from cable motion',xlabel='Time (s)',ylabel='Material cut shift (reference mm)')
    for ax in axes: ax.grid(alpha=.2)
    fig.suptitle('Two distinct toy cases at a stationary guide; no reel or person dynamics')
    path=OUT/'guide-boundary.png'; fig.savefig(path,dpi=150); plt.close(fig)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'figure-manifest.json').write_text(json.dumps({'sources':{p.relative_to(ROOT).as_posix():sha(p) for p in (OUT/'summary.json',OUT/'passive-guide.json',Path(__file__))},'figure_sha256':sha(path),'physics_recomputed':False},indent=2)+'\n')


if __name__=='__main__': main()
