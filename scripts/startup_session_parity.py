"""Exact canonical-JSON parity, including the tuple/list storage boundary."""
from scripts import startup_session,artifact_json


def equivalent(left,right):
    canonical=startup_session.contract.canonical
    return canonical(artifact_json.normalize(left))==canonical(artifact_json.normalize(right))
