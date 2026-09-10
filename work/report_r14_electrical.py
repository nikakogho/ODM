"""Compare retained runs and plot their saved states, without rerunning physics."""
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

base=Path('simulation/results');coarse=base/'r14-electrical-coarse-v1';fine=base/'r14-electrical-fine-v1'
out=base/'r14-electrical-comparison-v1'
if out.exists():raise ValueError('Refusing overwrite')
rows=[];hashes={}
for name in ('isolation','isolation-clutch-open','weak-output-brake','early-isolation'):
    a=json.loads((coarse/(name+'.json')).read_text());b=json.loads((fine/(name+'.json')).read_text())
    for root in (coarse,fine):
        path=root/(name+'.json');hashes[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    x=a['final']['mechanical'];y=b['final']['mechanical']
    row=dict(name=name,final_tension_difference_n=abs(a['final_tension_n']-b['final_tension_n']),
             final_x_difference_m=abs(x['x']-y['x']),final_paid_difference_m=abs(x['paid']-y['paid']),
             peak_tension_difference_n=abs(a['peak_tension_n']-b['peak_tension_n']),
             capture_time_difference_s=abs(x['capture_tick']*a['model']['transfer']['dt']-y['capture_tick']*b['model']['transfer']['dt']),
             maximum_fine_energy_residual_j=b['final']['maximum_energy_residual'],
             outcomes_match=a['transferred']==b['transferred'] and x['captured']==y['captured'] and a['final']['bms_open']==b['final']['bms_open'])
    row['passed']=(row['final_x_difference_m']<.002 and row['final_paid_difference_m']<.002 and
                   row['peak_tension_difference_n']<2. and row['capture_time_difference_s']<.001 and
                   row['outcomes_match'] and a['expectation_pass'] and b['expectation_pass'] and a['numerical_pass'] and b['numerical_pass'])
    rows.append(row)
out.mkdir();(out/'comparison.json').write_text(json.dumps(dict(rows=rows,passed=all(r['passed'] for r in rows),input_sha256=hashes),indent=2))
fig,axes=plt.subplots(3,1,figsize=(9,8),sharex=True,layout='constrained')
for name,label,style in (('isolation-clutch-open','Independent 10 Nm brake','-'),('weak-output-brake','Weak 2 Nm brake','--')):
    row=json.loads((fine/(name+'.json')).read_text());frames=row['frames'];clock=[v['time'] for v in frames]
    for ax,key in zip(axes,('tension','current','paid')):
        ax.plot(clock,[v[key] for v in frames],style,label=label)
axes[0].axhline(100.,color='grey',lw=.8);axes[0].set_ylabel('Line tension (N)')
axes[1].set_ylabel('Actual motor current (A)');axes[2].set_ylabel('Paid rope length (m)');axes[2].set_xlabel('Simulation time (s)')
axes[0].legend(loc='upper right');axes[0].set_title('Actual-current transfer: hold succeeds or is lost after isolation')
for ax in axes:
    ax.axvline(12.,color='grey',lw=.8);ax.grid(alpha=.2)
fig.suptitle('Fixed 1D fixture, not a person-lifting test; isolation at 12 s',fontsize=11)
fig.savefig(out/'actual-current-transfer.png',dpi=150)
print(json.dumps(rows,indent=2))
raise SystemExit(0 if all(r['passed'] for r in rows) else 1)
