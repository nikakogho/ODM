"""Plot recomputed load-transfer observations, not invented brake forces."""
import argparse,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    source=a.input/'summary.json';doc=json.loads(source.read_text());rows=next(c['trace'] for c in doc['cases'] if c['cells']==16 and c['tolerance']==1e-8)
    a.output.mkdir(parents=True);sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in (Path(__file__),source)}
    t=[r['time'] for r in rows];fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,layout='constrained')
    axes[0].plot(t,[abs(r['mesh_Nm']) for r in rows],label='Gearbox mesh torque magnitude',color='#3764a0')
    axes[0].plot(t,[abs(r['brake_Nm']) for r in rows],label='Brake reaction magnitude',color='#a05a2c')
    axes[0].axhline(150.,color='0.4',linestyle='--',label='Assumed brake capacity (not demand)')
    axes[0].set(ylabel='Torque (N m)',title='Load transfer from motor/gearbox to brake');axes[0].legend()
    axes[1].plot(t,[r['current_A'] for r in rows],color='#3764a0');axes[1].axhline(0.,color='0.6',linewidth=.8);axes[1].set(ylabel='Motor current (A)',title='Motor current falls; supply has not been isolated')
    axes[2].plot(t,[1000*r['person_speed'] for r in rows],color='#8e52a2');axes[2].axhline(1.,color='0.4',linestyle='--',label='Earlier 1 mm/s endpoint criterion');axes[2].set(xlabel='Continuous simulation time (s)',ylabel='Person total speed (mm/s)',title='A locked reel does not eliminate compliant body motion');axes[2].legend()
    for ax in axes:ax.grid(alpha=.2)
    fig.suptitle('120 kg person + 40 kg equipment: powered unloading ('+('PASS' if doc['passed'] else 'FAIL')+')',fontsize=13)
    fig.get_layout_engine().set(rect=(0,.07,1,.94));fig.text(.02,.018,'Actual saved-state reactions; assumed brake, harness and body properties; ideal fixed anchor.\nClutch remains engaged and electronics powered. This is not isolated brake-only hold or human-use qualification.',fontsize=9)
    fig.savefig(a.output/'load-transfer.png',dpi=150)
    (a.output/'receipt.json').write_text(json.dumps(dict(sources=sources,input_passed=doc['passed'],sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items())),indent=2))
    print((a.output/'load-transfer.png').resolve())
