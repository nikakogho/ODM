"""Observe signed battery flow without changing the six revised virtual returns."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_expand as motion, nine_weights as weights

b,study,require = motion.b,motion.study,motion.require
ports = study.r.floor.kernel.h.run.inputs.energy.PhysicsPorts
PAIRS = (*study.PAIRS,study.CONTROL[:2])


def sources():
    pin = motion.sources()
    require(pin==b.read(motion.OUTPUT)['sources'] and weights.report()==weights.read(weights.OUTPUT),
            'Changed reference')
    return {**pin,**weights.sources(),**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (motion.OUTPUT,weights.OUTPUT,'scripts/nine_power_cases.py')}}


def reference(kg,name,dt):
    if (kg,name)==study.CONTROL[:2]:
        row, = [v for v in b.read(motion.reference.OUTPUT)['rows'] if v['dt']==dt]
        return row['results']['pitch']['motion']
    row, = [v for v in b.read(motion.OUTPUT)['rows'] if (v['kg'],v['shape'],v['dt'])==(kg,name,dt)]
    return row['pitch']


def summarize(rows,dt):
    count = sum(x[0]<0 for x in rows)
    return dict(steps=len(rows),minA=min(x[0] for x in rows),maxA=max(x[0] for x in rows),
                minV=min(x[1] for x in rows),maxV=max(x[1] for x in rows),
                minW=min(x[2] for x in rows),maxW=max(x[2] for x in rows),
                drawJ=sum(max(0.,x[2])*dt for x in rows),
                returnedJ=sum(max(0.,-x[2])*dt for x in rows),negativeSteps=count,
                negativeS=count*dt,belowMinusOneWSteps=sum(x[2]<-1 for x in rows))


def execute(payload):
    folder,kg,name,dt,setup = payload
    job = (kg,name,dt,1.9)
    cfg = setup[0]
    checks = study.f.old.study.checks
    run,original = checks.run,ports.battery_state
    rows = []
    model = {}
    def capture(self,d,soc,power):
        out = original(self,d,soc,power)
        amps,bus,_,limited = out
        require(not limited and abs(amps*bus-power)<1e-7,'Changed bus')
        if not rows:
            model.update(motor=cfg['drive']['motor_model'],ratio=d.total_ratio,
                         motorKt=d.motor_kt_n_m_per_a,phaseA=d.motor_phase_current_limit_a,
                         radiusM=d.capstan_radius_m,tailN=d.tail_tension_n,
                         inertia=d.output_inertia_kg_m2,periodS=d.controller_period_s,
                         series=d.battery_series,parallel=d.battery_parallel,capacityAh=d.battery_pack_capacity_a_h,
                         resistance=d.battery_resistance_ohm,dischargeA=d.battery_discharge_limit_a,
                         regenA=d.battery_regen_limit_a,fullV=d.battery_full_ocv_v)
        rows.append((float(amps),float(bus),float(power),float(d.ocv_v(soc)*amps)))
        return out
    # The preliminary ascent is a control. Only observe the uninterrupted 24 seconds.
    def observe(key):
        with patch.object(ports,'battery_state',capture):
            return run(key)
    with patch.object(checks,'run',observe):
        data = study.experiment(job,'pitch',setup)
    trip = data['trip']
    ref = reference(kg,name,dt)
    require(trip['stop'] is None and trip['end']==24 and trip['prefixChecked']==481 and
            motion.recovery.digest(trip['trace'])==ref['traceHash'] and
            trip['stats']==ref['stats'] and trip['pause']==ref['load']['pause'],'Changed motion')
    require(len(rows)==round(24/dt) and abs(sum(x[3]*dt for x in rows)-trip['packJ'])<1e-7 and
            abs(sum(x[2]*dt for x in rows)-trip['dcJ'])<1e-7 and
            abs(trip['packJ']-trip['packLossJ']-trip['dcJ'])<1e-6,'Energy audit')
    phases = [summarize(rows[round(a/dt):round(z/dt)],dt) for a,z in ((0,12),(12,24))]
    out = dict(kg=kg,shape=name,dt=dt,model=model,traceHash=ref['traceHash'],phases=phases,
               packJ=trip['packJ'],lossJ=trip['packLossJ'],netJ=trip['dcJ'])
    with study.f.filename(folder,job).open('x',encoding='utf8') as fp:
        json.dump(out,fp,allow_nan=False)
    print(job,[(x['minA'],x['maxA'],x['returnedJ']) for x in phases],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    folder = parser.parse_args().folder
    pin = sources()
    folder.mkdir()
    setups = {pair:study.transfer(*pair) for pair in PAIRS}
    jobs = [(folder,k,n,dt,setup) for dt in study.STEPS for (k,n),setup in setups.items()]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        list(pool.map(execute,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
