"""Actual recorded service trace; failed prefixes remain visibly failed."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts.n10_absolute_schedule import Schedule


def channels(d):
    rows=d['samples']; p=Schedule(**d['profile']); bank=d['model']['caliper_bank']
    g=bank['supply']['caliper']; active=bank['active_calipers']; ambient=g['ambient_pressure']
    t=np.asarray([r['time_s'] for r in rows]); length=rows[0]['paid_length_m']
    if len(t)<2 or np.any(np.diff(t)<=0) or np.max(abs(np.diff(t)-.01))>1e-10:
        raise ValueError('Actual complete 10ms sample history required')
    def temperature(row):
        y=row['bank_state']; cv=g['gas_constant']/(g['gamma']-1)
        return [y[i+1]/(y[i]*cv) for i in [0,2]+[5+8*k for k in range(bank['supply']['count'])]]
    temp=np.asarray([temperature(r) for r in rows])
    c=dict(time_s=t,paid_m=np.asarray([r['paid_length_m']-length for r in rows]),
        target_m=np.asarray([p.target(float(x),length,d['travel_m'])[0]-length for x in t]),
        active_pressure_kPa=np.asarray([min(r['bank']['calipers'][k]['chamber_pressure_Pa']-ambient for k in active)/1000 for r in rows]),
        manifold_pressure_kPa=np.asarray([(r['bank']['manifold_pressure_Pa']-ambient)/1000 for r in rows]),
        vessel_max_K=temp[:,:2].max(axis=1), active_gas_max_K=temp[:,[2+k for k in active]].max(axis=1),
        motor_current_A=np.asarray([r['current_A'] for r in rows]))
    if any(not np.all(np.isfinite(v)) for v in c.values()):raise ValueError('Finite displayed channels required')
    return c


def run(source,output):
    if output.exists():raise ValueError('Fresh figure required')
    raw=source.read_bytes();d=json.loads(raw);c=channels(d);p=Schedule(**d['profile']);t=c['time_s']
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained',sharex=True)
    blue='#175f91';orange='#bb6510';gray='#646464';red='#b52b28'
    scale=1000. if max(np.max(abs(c['paid_m'])),np.max(abs(c['target_m'])))<.005 else 1.
    unit='mm' if scale==1000. else 'm'
    ax=axes[0,0];ax.plot(t,c['paid_m']*scale,color=blue,lw=2,label='Actual paid line')
    ax.plot(t,c['target_m']*scale,'--',color=gray,lw=1.3,label='Commanded target')
    ax.set_ylabel('Paid-line change ('+unit+')');ax.set_title('Positive = payout / lowering',loc='left',fontsize=11);ax.legend(fontsize=9)
    ax=axes[0,1];ax.plot(t,c['active_pressure_kPa'],color=blue,label='Lowest active chamber')
    ax.plot(t,c['manifold_pressure_kPa'],color=orange,label='Manifold')
    bank=d['model']['caliper_bank'];ax.axhline(bank['minimum_release_gauge_pressure_Pa']/1000,color=gray,ls='--',label='Release requirement')
    ax.axhline(bank['maximum_gauge_pressure_Pa']/1000,color=red,ls=':',label='Maximum boundary')
    ax.set_ylabel('Gauge pressure (kPa)');ax.set_title('Pressure must remain sufficient during motion',loc='left',fontsize=11);ax.legend(fontsize=9,loc='lower right')
    ax=axes[1,0];ax.plot(t,c['vessel_max_K'],color=orange,label='Hotter vessel gas')
    ax.plot(t,c['active_gas_max_K'],color=blue,label='Hotter active chamber gas')
    ax.axhline(373.15,color=red,ls='--',label='Vessel upper limit / chamber screen')
    ax.set_ylabel('Gas temperature (K)');ax.legend(fontsize=9,loc='lower right')
    ax=axes[1,1];ax.plot(t,c['motor_current_A'],color=blue);ax.set_ylabel('Motor current (A)')
    ax.set_title('Current is not battery current',loc='left',fontsize=11)
    isolation=d['transfer'].get('isolated_at_s')
    for ax in axes.flat:
        for point in (p.release,p.motion_start,p.motor_stop):
            if t[0]<=point<=t[-1]:ax.axvline(point,color=gray,lw=.8,ls=':')
        if isolation is not None and isolation<=t[-1]:ax.axvspan(isolation,t[-1],color='#d7e6da',alpha=.65)
        ax.grid(alpha=.15);ax.spines[['top','right']].set_visible(False)
        ax.set_xlim(t[0],t[-1]);ax.tick_params(labelsize=9)
    for ax in axes[1]:ax.set_xlabel('Unbroken simulation clock (s)')
    pre=c['paid_m'][t<p.motion_start-1e-12]
    creep=float(np.max(abs(pre))) if len(pre) else 0.
    status='PASS: reviewed single-run gates only' if d['passed'] and 'review_input' in d else 'UNQUALIFIED: physical receipt only' if d['passed'] else 'FAIL / INCOMPLETE: accepted prefix only'
    fig.suptitle('Supported 120 kg service bench | '+status,fontsize=14)
    caption=(f'Release command {p.release:g}s; motion authorization {p.motion_start:g}s; motor-stop check {p.motor_stop:g}s. '
             f'Pre-motion creep {creep*1000:.3f} mm.\n'
             'Shaded: electrically isolated hold. Fixed housing, ideal clutch and exact-state feedback; not free-wearer or hardware validation.')
    fig.text(.5,-.08,caption,ha='center',fontsize=10)
    output.mkdir(parents=True);path=output/'service-trace.png';fig.savefig(path,dpi=150,bbox_inches='tight');plt.close(fig)
    if source.read_bytes()!=raw:raise ValueError('Input changed during rendering')
    receipt=dict(input_path=str(source.resolve()),input_sha256=hashlib.sha256(raw).hexdigest(),
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),image_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        displayed_status=status,pre_motion_creep_m=creep,samples=len(t),end_s=float(t[-1]))
    (output/'summary.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(path)
    return path


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
