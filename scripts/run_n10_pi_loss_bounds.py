"""True gearbox-loss bounds with the same loss-estimate-free controller."""
import argparse,hashlib,json
from pathlib import Path
from dataclasses import replace
from scripts import continue_n10_service_cycle as cycle
_active=False


def fixture(original,fraction):
    if fraction not in (0.,.12):raise ValueError('Declared true loss endpoints required')
    m,e,s,f,w=original('healthy');m=replace(m,drive_loss=replace(m.drive_loss,gear_load_fraction=fraction))
    cycle.core.d.validate(m,s.drive);return m,e,s,f,w


def run(output,fraction,*,travel=.4,tolerance=1e-7):
    global _active
    if _active:raise ValueError('Nested loss-plant override forbidden')
    original=cycle.source.fixture;original_sources=cycle.source.sources
    def modified(condition):
        if condition!='healthy':raise ValueError('Declared supported healthy fixture required')
        return fixture(original,fraction)
    _active=True;cycle.source.fixture=modified
    cycle.source.sources=lambda:{**original_sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:return cycle.run(None,output,travel=travel,tolerance=tolerance,controller='integral')
    finally:cycle.source.fixture=original;cycle.source.sources=original_sources;_active=False


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--fraction',type=float,choices=(0.,.12),required=True);p.add_argument('--travel',type=float,choices=(-.4,.4),default=.4);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);a=p.parse_args()
    raise SystemExit(0 if run(a.output,a.fraction,travel=a.travel,tolerance=a.tolerance)['passed'] else 1)
