"""Bounded diagnostic profile; a profiler run is not a timing qualification."""
import cProfile,pstats,argparse
from scripts import n09_supported_stress as stress


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cells',type=int,default=8);args=p.parse_args()
    _,m,e,s,fixed,_,caps=stress.fixture('stop',args.cells)
    origin,rhs,_=stress.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,_event_probe=True)
    rhs(origin)  # Compile before recording operation costs.
    profile=cProfile.Profile();profile.enable()
    try:
        _,row=stress.stiff.advance(m,e,s,.05,fixed=fixed,isolated=True,clutch_capacity=caps[0],brake_capacity=caps[1],
            method='BDF',tolerance=1e-9,maximum_step=.0005)
        print(row)
    except Exception as error:print(repr(error))
    finally:
        profile.disable();pstats.Stats(profile).strip_dirs().sort_stats('cumulative').print_stats(32)
