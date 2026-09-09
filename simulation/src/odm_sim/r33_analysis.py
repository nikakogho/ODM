"""Diagnostic comparison and local identifiability; not physical qualification."""
import math
import numpy as np
from simulation.src.odm_sim.measurement_record import ImportedRecord, number, parse_record


def vector(v,name):
    if not isinstance(v,(list,tuple)) or not v: raise ValueError(name+': nonempty sequence required')
    return [number(x,name) for x in v]


def discrepancy(record,channel,model_times,model_values,*,configuration_sha256,
                absolute_tolerance,relative_tolerance,reference_scale,
                numerical_bound,clock_standard_uncertainty=0.,coverage_factor=2.,
                maximum_uncertainty_fraction=.25):
    """Conservative additive uncertainty screen on a declared shared clock.

    Linear interpolation is explicit; its error must be in numerical_bound.
    No time-shift fit, extrapolation, automatic parameter fitting or empirical
    acceptance. The stated coverage factor is not a coverage proof.
    """
    if not isinstance(record,ImportedRecord): raise ValueError('Parsed byte-bound record required')
    if parse_record(record.raw_bytes)!=record: raise ValueError('Record metadata disagrees with retained bytes')
    doc=record.document()
    if doc['configuration_sha256']!=configuration_sha256: raise ValueError('Configuration mismatch')
    if channel not in doc['channels']: raise ValueError('Missing channel')
    t=vector(model_times,'model time'); y=vector(model_values,'model output')
    if len(t)!=len(y) or len(t)<2 or any(b<=a for a,b in zip(t,t[1:])): raise ValueError('Strict increasing model times and matching outputs required')
    names=('absolute_tolerance','relative_tolerance','reference_scale','numerical_bound','clock_standard_uncertainty','coverage_factor','maximum_uncertainty_fraction')
    vals=(absolute_tolerance,relative_tolerance,reference_scale,numerical_bound,clock_standard_uncertainty,coverage_factor,maximum_uncertainty_fraction)
    for name,v in zip(names,vals): number(v,name,True)
    tolerance=absolute_tolerance+relative_tolerance*reference_scale
    if tolerance<=0 or coverage_factor<=0 or not 0<maximum_uncertainty_fraction<=1: raise ValueError('Positive tolerance/coverage and uncertainty fraction in (0,1] required')
    times=doc['time_s']; observed=doc['channels'][channel]['values']
    if times[0]<t[0] or times[-1]>t[-1]: raise ValueError('No model extrapolation permitted')
    u=doc['channels'][channel]['standard_uncertainty']
    residuals=[]; bounds=[]; estimates=[]; j=0
    for at,value in zip(times,observed):
        while j<len(t)-2 and t[j+1]<at: j+=1
        slope=(y[j+1]-y[j])/(t[j+1]-t[j])
        estimate=y[j]+slope*(at-t[j])
        bound=coverage_factor*(u+abs(slope)*clock_standard_uncertainty)+numerical_bound
        estimates.append(estimate); residuals.append(estimate-value); bounds.append(bound)
    definitely_failed=any(abs(r)-b>tolerance for r,b in zip(residuals,bounds))
    resolved=all(b<=maximum_uncertainty_fraction*tolerance for b in bounds)
    inside=all(abs(r)+b<=tolerance for r,b in zip(residuals,bounds))
    status='FAIL' if definitely_failed else 'PASS' if resolved and inside else 'INCONCLUSIVE'
    return dict(status=status,origin=record.origin,partition=record.partition,
                record_sha256=record.sha256,configuration_sha256=configuration_sha256,
                channel=channel,quantity=doc['channels'][channel]['quantity'],unit=doc['channels'][channel]['unit'],
                tolerance=tolerance,prediction=estimates,residuals=residuals,uncertainty_bounds=bounds,
                maximum_absolute_error=max(map(abs,residuals)),bias=sum(residuals)/len(residuals),
                rms_error=math.sqrt(sum(r*r for r in residuals)/len(residuals)),
                uncertainty_resolved=resolved,physical_validation_established=False,
                limitation='Pointwise comparison only; peak/bandwidth/clock/authenticity and independence require external qualification')


def local_identifiability(jacobian,parameter_scales,output_scales,relative_cutoff=1e-8):
    """Scale before SVD. Full local rank is not global identifiability."""
    p=np.asarray(vector(parameter_scales,'parameter scales'),dtype=float)
    y=np.asarray(vector(output_scales,'output scales'),dtype=float)
    if np.any(p<=0) or np.any(y<=0): raise ValueError('Positive physical scales required')
    if not isinstance(jacobian,(list,tuple)) or len(jacobian)!=len(y): raise ValueError('Jacobian row count mismatch')
    rows=[vector(row,'Jacobian') for row in jacobian]
    if any(len(row)!=len(p) for row in rows): raise ValueError('Jacobian column count mismatch')
    number(relative_cutoff,'rank cutoff',True)
    if not 0<relative_cutoff<1: raise ValueError('Rank cutoff in (0,1) required')
    scaled=np.asarray(rows)*p[None,:]/y[:,None]
    if not np.all(np.isfinite(scaled)): raise ValueError('Scaled Jacobian overflow')
    singular=np.linalg.svd(scaled,compute_uv=False)
    largest=float(singular[0]); rank=int(np.sum(singular>relative_cutoff*largest)) if largest else 0
    full=rank==len(p)
    return dict(rank=rank,parameters=len(p),observations=len(y),locally_full_column_rank=full,
                singular_values=singular.tolist(),condition_number=float(singular[0]/singular[-1]) if full else None,
                relative_cutoff=relative_cutoff,global_identifiability_established=False)
