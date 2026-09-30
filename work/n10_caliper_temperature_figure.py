"""Recorded finite-body gas/body temperatures, never a seal-temperature claim."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def channels(doc):
    p=doc['model']['caliper_bank']; rows=doc['samples'];active=p['active_calipers']
    if p.get('bodies') is None or not active or len(rows)<2:raise ValueError('Actual finite-body observations required')
    time=np.array([r['time_s'] for r in rows])
    gas=np.array([[r['bank']['calipers'][i]['chamber_temperature_K'] for i in active] for r in rows])
    body=np.array([[r['bank']['caliper_body_temperature_K'][i] for i in active] for r in rows])
    if np.max(abs(np.diff(time)-.01))>1e-10 or not all(np.all(np.isfinite(v)) for v in (time,gas,body)):
        raise ValueError('Finite complete 10 ms observations required')
    if min(gas.min(),body.min())<=0:raise ValueError('Positive absolute temperatures required')
    return time,gas-273.15,body-273.15


def run(source,output):
    if output.exists():raise ValueError('Fresh figure output required')
    raw=source.read_bytes();doc=json.loads(raw);t,gas,body=channels(doc)
    fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,layout='constrained')
    colors=('#1a668d','#a95e10'); series=(gas,body)
    for ax,value,name,color in zip(axes,series,('Active chamber gas','Modeled bulk caliper body'),colors):
        low=value.min(axis=1);high=value.max(axis=1)
        ax.fill_between(t,low,high,color=color,alpha=.2,label='Range across active calipers')
        ax.plot(t,low,color=color,lw=1.8,label='Lowest active caliper')
        if np.max(abs(high-low))>1e-7:ax.plot(t,high,color=color,lw=1.3,ls='--',label='Highest active caliper')
        ax.axhline(25.,color='#777777',ls=':',lw=1,label='Initial ambient (25 C)')
        ax.set_title(name,loc='left',fontsize=12);ax.set_ylabel('Temperature (C)')
        span=max(1.,float(high.max()-low.min()));ax.set_ylim(low.min()-.18*span,high.max()+.2*span)
        index=int(np.argmin(low));late=index>len(t)/2
        ax.annotate(f'Min {low[index]:.2f} C',xy=(t[index],low[index]),xytext=((-10 if late else 10),12),textcoords='offset points',ha='right' if late else 'left',fontsize=10)
        isolation=doc['transfer'].get('isolated_at_s')
        if isolation is not None:ax.axvspan(isolation,t[-1],color='#d3dfd5',alpha=.6)
        ax.set_xlim(t[0],t[-1]);ax.grid(alpha=.18);ax.spines[['top','right']].set_visible(False)
        ax.legend(loc='lower left' if name=='Active chamber gas' else 'upper left',fontsize=9)
    axes[-1].set_xlabel('Unbroken simulation clock (s)')
    passed=doc['passed'] is True and all(doc['checks'].values()) and doc['failure'] is None and doc['terminal'] is None
    status='Completed single-run screens' if passed else 'FAILED / INCOMPLETE'
    fig.suptitle('Gas versus caliper body | '+status,fontsize=14)
    C=doc['model']['caliper_bank']['bodies']['capacity_J_K']
    fig.text(.5,-.035,f'Different y-axis scales. Assumed participating body capacities: {C} J/K. Shaded: isolated hold.\n'
        'Fixed-housing 120 kg bench; ideal clutch. Body temperature is NOT seal temperature or a hardware rating.',ha='center',fontsize=10)
    output.mkdir(parents=True);image=output/'gas-and-body.png';fig.savefig(image,dpi=150,bbox_inches='tight');plt.close(fig)
    if raw!=source.read_bytes():raise ValueError('Source changed while plotting')
    result=dict(scope=__doc__,source=str(source.resolve()),input_sha256=hashlib.sha256(raw).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
        displayed_status=status,gas_min_C=float(gas.min()),gas_max_C=float(gas.max()),body_min_C=float(body.min()),body_max_C=float(body.max()),sample_count=len(t),body_capacity_J_K=C)
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print(result,flush=True)
    return image


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
