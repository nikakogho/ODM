"""Independent moving-cut recovery of the reduced elastic energy rate.

This is a massless/quasistatic limiting identity, not a dynamic payout solver.
"""
import hashlib
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_transport as m
from simulation.src.odm_sim.stage12a2_energy_ports import cable_energy_port


def main():
    rng=random.Random(120034); maximum=finite_difference_error=0.
    for _ in range(5000):
        length=rng.uniform(.5,10); chord=length+rng.uniform(.1,1)
        ea=rng.uniform(100,10000); kt=rng.uniform(500,10000)
        ld=rng.uniform(-1,1); dd=rng.uniform(-2,2)
        old=cable_energy_port(length,chord,dd,ld,ea,kt,0,0)
        tension=old['tension_n']; k=old['stiffness_n_per_m']
        td=k*(dd-ld)-tension*k/ea*ld
        stretch=1+tension/ea
        left=m.moving_cut(normal=-1,label_rate=-ld,tangent=(stretch,0,0),boundary_velocity=(0,0,0),density=1,ea=ea)
        right=m.moving_cut(normal=1,label_rate=0,tangent=(stretch,0,0),boundary_velocity=(dd-td/kt,0,0),density=1,ea=ea)
        # Explicit massless limit: omit kinetic flux, not strain flux. The
        # arbitrary positive density used to query the port cancels in q.
        rope_rate=sum(c['traction_power']-c['outward_mass_rate']*c['strain_energy_per_reference_m'] for c in (left,right))
        total_rate=rope_rate+tension*td/kt
        expected=old['stored_energy_rate_w']
        maximum=max(maximum,abs(total_rate-expected)/max(1,abs(expected)))
        def independent_energy(h):
            l=length+ld*h; d=chord+dd*h
            force=(d-l)/(l/ea+1/kt)
            return .5*force**2*l/ea+.5*force**2/kt
        h=1e-5
        fd=(independent_energy(h)-independent_energy(-h))/(2*h)
        finite_difference_error=max(finite_difference_error,abs(total_rate-fd)/max(1,abs(fd)))
    gates={'reduced_identity_relative_below_1e_minus_9':maximum<1e-9,
           'independent_energy_derivative_relative_below_1e_minus_7':finite_difference_error<1e-7}
    paths=[Path(__file__),ROOT/'src/odm_sim/stage12a3_transport.py',ROOT/'src/odm_sim/stage12a2_energy_ports.py']
    report={'cases':5000,'seed':120034,'gates':gates,'maximum_normalized_rate_difference':maximum,
            'maximum_normalized_finite_difference_error':finite_difference_error,
            'massless_elastic_limit_only':True,'timeline_enabled':False,
            'sources':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    out=ROOT/'results/stage_12a3/storage'; out.mkdir(parents=True,exist_ok=True)
    (out/'reduced-limit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report)); return 0 if all(gates.values()) else 1


if __name__=='__main__': raise SystemExit(main())
