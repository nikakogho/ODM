"""Single surviving 4-ohm channel, using the unchanged common service driver."""
import argparse
from dataclasses import asdict,replace
import hashlib
import json
from pathlib import Path
from scripts import run_n10_sink_service as service

_active=False


def fixture(original):
    m,env,state,fixed,wear=original('full_battery')
    c=replace(m.electrical.gear.circuit,dump_resistance=4.)
    capacities=list(m.thermal.capacity_J_K);conductances=list(m.thermal.conductance_W_K)
    capacities[3]*=.5;conductances[3]*=.5
    m=replace(m,electrical=replace(m.electrical,gear=replace(m.electrical.gear,circuit=c)),
        thermal=replace(m.thermal,capacity_J_K=tuple(capacities),conductance_W_K=tuple(conductances)))
    service.core.d.validate(m,state.drive)
    return m,env,state,fixed,wear


def run(output,tolerance=1e-7):
    global _active
    if _active:raise ValueError('Nested scenario override forbidden')
    original=service.fixture;original_sources=service.sources
    def modified(condition):
        if condition!='full_battery':raise ValueError('Declared full-battery single-channel case only')
        return fixture(original)
    _active=True;service.fixture=modified
    service.sources=lambda:{**original_sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        result=service.run(output,condition='full_battery',tolerance=tolerance)
        result.update(sink_topology='one remaining 4 ohm branch; second branch unavailable',
            limitation='Equivalent one-switch experiment, not independently owned two-channel faults. Thermal parameters are assumed, not catalogue-calibrated.')
        (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
        return result
    finally:service.fixture=original;service.sources=original_sources;_active=False


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);a=p.parse_args()
    raise SystemExit(0 if run(a.output,a.tolerance)['passed'] else 1)
