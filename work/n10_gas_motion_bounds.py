"""Conservative conditional recoil bounds from saved finite-supply exports.

No jet direction, measured gas temperature or free-body qualification is
implied. sqrt(2 cp Tmax) is an ideal-gas total-enthalpy speed ceiling, not
an assumed actual nozzle velocity. All discharged mass is aligned for the
worst directional bound, with no credit for cancellation or an attached line.
"""
import argparse,hashlib,json,math
from pathlib import Path


def bound(mass,temperature,cp,body_mass,lever):
    if any(not math.isfinite(x) or x<=0 for x in (temperature,cp,body_mass)) or mass<0 or lever<0:raise ValueError('Physical nonnegative export and positive thermal/mass bounds required')
    speed=math.sqrt(2*cp*temperature);impulse=mass*speed
    return dict(export_kg=mass,speed_ceiling_m_s=speed,impulse_ceiling_N_s=impulse,free_speed_change_ceiling_m_s=impulse/body_mass,angular_impulse_ceiling_N_m_s=lever*impulse)


def run(parent,output):
    if output.exists():raise ValueError('Fresh bound artifact required')
    output.mkdir();files=[parent/'healthy-1e-08.json',parent/'protocol.json',parent/'summary.json',Path(__file__)]
    sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};row=json.loads(files[0].read_bytes());protocol=json.loads(files[1].read_bytes());receipt=json.loads(files[2].read_bytes())
    if not receipt['passed'] or not receipt['sources_unchanged'] or not row['normal_pressure_pass']:raise ValueError('Qualified supported reference required')
    p=protocol['parameters']['caliper'];cp=p['gamma']*p['gas_constant']/(p['gamma']-1);temperature=500.;lever=.4
    cases=[]
    for t in (3.,6.,9.):
        sample=next(r for r in row['samples'] if r['time_s']==t);mass=sum(sample['state'][9+8*i] for i in range(protocol['parameters']['count']))
        cases.append(dict(time_s=t,carrier_only=bound(mass,temperature,cp,55.21448,lever),with_120kg_person=bound(mass,temperature,cp,175.21448,lever)))
    observed_temperature=max(c['chamber_temperature_K'] for r in row['samples'] for c in r['calipers'])
    # Tiny invariant checks: zero export, scaling in m, inverse body mass.
    assert bound(0.,temperature,cp,1.,lever)['impulse_ceiling_N_s']==0.
    assert math.isclose(bound(.002,temperature,cp,2.,lever)['free_speed_change_ceiling_m_s'],bound(.001,temperature,cp,1.,lever)['free_speed_change_ceiling_m_s'])
    result=dict(scope=__doc__,sources=sources,temperature_domain_ceiling_K=temperature,observed_sampled_maximum_K=observed_temperature,temperature_domain_measured=False,lever_assumption_m=lever,cases=cases,
        conclusion='Do not discard vent recoil in free-body integration. Directions, gas mass locations and exhaust momentum need an explicit owned port or a demonstrated mission-specific error bound.',
        sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print(result)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.parent,a.output)
