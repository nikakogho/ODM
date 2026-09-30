"""Finite carried-air sizing bounds, not a calibrated supply or operating guide.

Compare both meanings of the catalogue's unspecified '10 cu-in to retract'.
Use ideal rigid-tank isothermal/adiabatic limits; no compressor or infinite air.
"""
import argparse,hashlib,json,math
from pathlib import Path

ATM=101325.;PSI=6894.757293;R=287.05;T=293.15
TANKS=((.1,.226),(.4,.543),(.75,.736),(2.,1.681),(5.,3.581),(10.,6.459),(20.,10.208))


def capacity(volume_m3,initial_gauge_Pa,minimum_gauge_Pa,exponent=1.4):
    """Withdrawable air as equivalent ambient volume at initial temperature."""
    if any(not math.isfinite(x) for x in (volume_m3,initial_gauge_Pa,minimum_gauge_Pa,exponent)) or volume_m3<=0 or not 0<=minimum_gauge_Pa<initial_gauge_Pa or not 1<=exponent<=1.4:raise ValueError('Physical tank blowdown envelope required')
    p0=ATM+initial_gauge_Pa;p1=ATM+minimum_gauge_Pa
    return volume_m3*p0/ATM*(1-(p1/p0)**(1/exponent))


def demand(calipers,interpretation,downstream_gauge_Pa=675000.,allowance=.25):
    if type(calipers) is not int or not 1<=calipers<=4 or interpretation not in ('free_air','pressurized_volume') or not math.isfinite(downstream_gauge_Pa) or downstream_gauge_Pa<0 or not math.isfinite(allowance) or allowance<0:raise ValueError('Explicit consumption interpretation required')
    # This bracket is not a manufacturer-derived uncertainty distribution.
    volume=10*.0254**3
    ratio=1. if interpretation=='free_air' else (ATM+downstream_gauge_Pa)/ATM
    return calipers*volume*ratio*(1+allowance)


def screen():
    rows=[]
    for liters,mass in TANKS:
        actual_volume=.8*liters*.001 # catalogue minus-20% volume tolerance
        for count in (2,4):
            for interpretation in ('free_air','pressurized_volume'):
                usage=demand(count,interpretation);lo=capacity(actual_volume,1400000.,735000.);hi=capacity(actual_volume,1400000.,735000.,1.)
                gas_mass=(ATM+1400000.)*liters*.001/(R*T)
                rows.append(dict(nominal_tank_L=liters,minimum_tank_L=actual_volume*1000,tank_dry_kg=mass,regulator_kg=.350,
                    nominal_charge_air_kg=gas_mass,subtotal_kg=mass+.350+gas_mass,active_calipers=count,consumption_interpretation=interpretation,
                    demand_free_air_L=usage*1000,available_free_air_adiabatic_L=lo*1000,available_free_air_isothermal_L=hi*1000,
                    complete_release_count_adiabatic=math.floor(lo/usage),complete_release_count_isothermal=math.floor(hi/usage)))
    pressure=dict(release_gauge_Pa=85*PSI,maximum_gauge_Pa=100*PSI,setpoint_gauge_Pa=635000.,catalogue_hysteresis_Pa=20000.,
        assumed_droop_Pa=20000.,assumed_creep_Pa=20000.,low_gauge_Pa=595000.,high_gauge_Pa=675000.)
    pressure['bounded_normal_pressure_pass']=pressure['low_gauge_Pa']>=pressure['release_gauge_Pa'] and pressure['high_gauge_Pa']<=pressure['maximum_gauge_Pa']
    return dict(scope=__doc__,completed=True,hardware_qualified=False,pressure=pressure,cases=rows,
        assumptions=['14 bar initial gauge at 293.15 K; regulator minimum upstream 7.35 bar gauge is an assumption',
            '20% low tank volume; 25% consumption allowance covers no measured leakage or hose inventory',
            '0.2 bar regulator hysteresis is catalogue; additional droop/creep are sensitivity values, not guaranteed ratings',
            'Reservoir/regulator/nominal air subtotal excludes relief, independent shutoff, valves, sensor, hoses and mounts',
            'Consumption reference pressure unresolved; neither interpretation is asserted correct',
            'No refill/compressor, regulator fail-open protection, thermal wall dynamics or full-device qualification'],
        initial_gauge_Pa=1400000.,minimum_upstream_gauge_Pa=735000.,
        sealed_hot_gauge_Pa=(ATM+1400000.)*313.15/T-ATM,raw_reservoir_rating_gauge_Pa=1600000.)


def run(output):
    if output.exists():raise ValueError('Fresh sizing report required')
    result=screen();paths=[Path(__file__),Path('simulation/configs/n10-air-supply-source-contract.json'),Path('work/r31-light-caliper-source-v1/pfs47-drawing.pdf'),Path('work/n10-air-supply-sources-v1/festo-lr-mini.pdf')]
    result['source_manifest']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};output.mkdir();(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('cases','source_manifest')});print([r for r in result['cases'] if r['nominal_tank_L'] in (2.,5.,10.) and r['active_calipers']==4 and r['consumption_interpretation']=='pressurized_volume']);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.output)
