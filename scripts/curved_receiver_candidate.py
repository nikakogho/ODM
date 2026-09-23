"""Explicit experimental curved reconstruction in the coupled receiver RHS."""
from types import SimpleNamespace
from scripts import carrier_person_join as join,compliant_receiver_person as receiver
from scripts import curved_gravity_flux_candidate as flux
from scripts.compiled_interval_backend import injected


def evaluator():
    current=join.current;original=current.cable
    backend=SimpleNamespace(evaluate=flux.evaluate)
    cable=SimpleNamespace(**{**vars(original),'directional':backend,
        'evaluate':injected(original.evaluate,directional=backend)})
    drive=SimpleNamespace(**{**vars(current),'cable':cable,'evaluate':injected(current.evaluate,cable=cable)})
    coupled=receiver.evaluator(injected(join.evaluate,current=drive))
    def evaluate(model,state,*args,**kwargs):
        if model.base.drive.mechanical.flux!='directional':raise ValueError('Explicit directional-slot curved candidate required')
        derivative,row=coupled(model,state,*args,**kwargs)
        return derivative,dict(row,backend='curved-gravity-receiver-candidate-v1')
    return evaluate
