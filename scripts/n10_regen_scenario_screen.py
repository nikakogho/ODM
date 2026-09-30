"""Select a genuinely regenerative sink-fault test, not a mission prediction.

Steady vertical lowering, constant radius and rigid gear ratio. Omits cable,
traverse and transient storage. The actual service fixture supplies coefficients.
Positive bus power means consumption, negative means energy returned to bus.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from scripts import run_n10_service as service


def point(*, mass_kg, radius_m, speed_m_s, ratio, kt, resistance_ohm,
          motor_viscous, output_viscous, loss_fraction, auxiliary_W):
    values=locals().copy()
    for k,v in values.items():
        if type(v) not in (int,float) or not math.isfinite(v) or v<0:
            raise ValueError('Finite nonnegative input: '+k)
    if min(mass_kg,radius_m,ratio,kt)<=0 or loss_fraction>.5:
        raise ValueError('Positive mass/radius/ratio/kt and bounded gear loss required')
    omega=speed_m_s/radius_m
    # Positive speed is lowering. This smooth law is at its positive-speed
    # limiting branch; do not use this calculation as a stiction solver.
    mesh=(-mass_kg*9.81*radius_m+output_viscous*omega)/(1+loss_fraction)
    if mesh>=0:
        raise ValueError('Outside gravity-driven negative-mesh branch')
    current=(mesh/ratio+motor_viscous*ratio*omega)/kt
    motor_mechanical=kt*ratio*omega*current
    copper=resistance_ohm*current**2
    return dict(**values,current_A=current,mesh_Nm=mesh,
        gravity_W=mass_kg*9.81*speed_m_s,motor_mechanical_W=motor_mechanical,
        copper_W=copper,bus_power_W=motor_mechanical+copper+auxiliary_W,
        regeneration_expected=motor_mechanical+copper+auxiliary_W<0,
        scope='Quasistatic scenario-selection screen, not a trajectory or hardware rating')


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    m,_,state,_,_=service.fixture();g=m.electrical.gear;c=g.circuit
    rows=[point(mass_kg=mass,radius_m=r,speed_m_s=v,ratio=g.ratio,kt=c.kt,
        resistance_ohm=c.motor_resistance+c.esc_resistance,
        motor_viscous=c.viscous,output_viscous=g.output_viscous,
        loss_fraction=m.drive_loss.gear_load_fraction,auxiliary_W=2.)
        for mass in (120.,175.21448) for r in (.04,.05695392874947259,.075)
        for v in (.1,.1875,.3,.5)]
    source={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report=dict(rows=rows,source_manifest=source,
        decision='Use a prospective 0.4 m / 1.5 s quintic descent (0.5 m/s peak) for sink-fault stress; the old 0.1 m / 1 s descent is insufficient.',
        scope='Constant-radius independent bounds. No acceleration, compliance, thermal feedback, battery dynamics or motion qualification. 175.21448 kg is a separate whole-mass screen, not the supported service payload.')
    output.mkdir(parents=True)
    (output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(dict(cases=len(rows),regenerative=sum(r['regeneration_expected'] for r in rows),decision=report['decision']))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    run(p.parse_args().output)
