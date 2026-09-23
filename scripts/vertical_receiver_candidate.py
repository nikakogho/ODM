"""Explicit vertical gravity-flux adapter for the full receiver/person RHS.

No global replacement, input conversion, initializer, or default-policy change.
The cable candidate's vertical/taut domain restrictions still apply.
"""
from types import SimpleNamespace
from scripts import carrier_person_join as join,compliant_receiver_person as receiver
from scripts import vertical_gravity_flux_candidate as flux
from scripts.compiled_interval_backend import injected


def evaluator():
    current=join.current;original=current.cable
    cable=SimpleNamespace(**{**vars(original),'directional':SimpleNamespace(evaluate=flux.evaluate),
        'evaluate':injected(original.evaluate,directional=SimpleNamespace(evaluate=flux.evaluate))})
    drive=SimpleNamespace(**{**vars(current),'cable':cable,'evaluate':injected(current.evaluate,cable=cable)})
    body=injected(join.evaluate,current=drive);coupled=receiver.evaluator(body)
    def evaluate(model,state,*args,**kwargs):
        if model.base.drive.mechanical.flux!='directional':
            raise ValueError('Explicit directional-slot vertical candidate required; no silent scalar bypass')
        derivative,row=coupled(model,state,*args,**kwargs)
        return derivative,dict(row,backend='vertical-gravity-receiver-candidate-v1',
            scope='Opt-in vertical taut cable reconstruction in actual receiver/person RHS. No general 3D, equilibrium fit, event or trajectory qualification.')
    return evaluate
