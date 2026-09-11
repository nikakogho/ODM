"""Plot retained state samples, without inventing continuous trajectory values."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    p=argparse.ArgumentParser();p.add_argument('paths',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    fig,axes=plt.subplots(2,1,figsize=(9,7),layout='constrained');hashes={}
    for path in a.paths:
        report_path=path/('summary.json' if (path/'summary.json').exists() else 'failure.json');report=json.loads(report_path.read_text());frames_path=path/'frames.json';frames=json.loads(frames_path.read_text());cells=report['model']['mechanical']['cells'];time=np.array([f['time'] for f in frames]);hook=np.array([f['q'][7+3*(cells-1)] for f in frames]);tension=np.array([f['tension'][0] for f in frames]);label=f"{cells} cells / {'implicit' if report.get('method') else 'explicit'}";color=axes[0].plot(time,hook,label=label)[0].get_color();axes[1].plot(time,tension,color=color,label=label)
        for event in report['events']:
            if event['kind']=='capture':axes[0].axvline(event['time'],color=color,linestyle=':',alpha=.7)
        for file in (report_path,frames_path):hashes[str(file)]=hashlib.sha256(file.read_bytes()).hexdigest()
    axes[0].axhline(3.,color='.4',linestyle='--',label='Receiver x = 3 m');axes[0].set_ylabel('Hook world x (m)');axes[1].set_ylabel('First-cell elastic tension (N)')
    for ax in axes:ax.set_xlabel('Simulated time (s)');ax.grid(alpha=.2);ax.legend(loc='best');ax.set_xlim(0,.5)
    fig.suptitle('Retained launch/capture samples — not a converged full-duty simulation')
    a.output.mkdir(parents=True);fig.savefig(a.output/'comparison.png',dpi=160);plt.close(fig);(a.output/'manifest.json').write_text(json.dumps(dict(inputs=hashes,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Saved samples; straight plot segments are not an error bound or dense simulation output'),indent=2))


if __name__=='__main__':main()
