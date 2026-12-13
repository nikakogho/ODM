"""Compare inventory boundaries for an unoccupied, preattached study."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import fsum
from pathlib import Path

from scripts.mass_bridge import ROOT, SOURCES


# Close this accounting classification if the reviewed snapshot changes.
SNAPSHOT = "ae55b100dc3809bb6ded9be4c86a992054448d18c8e7efdf638a1d103c12c842"
GROUPS = {
    "Drive and holding": {"motor", "gear", "limiter", "drum", "disc", "caliper"},
    "Interfaces and support": {"interfaces", "interface_support"},
    "Release and stored medium": {"release", "pneumatic_gas"},
    "Power and electronics": {"battery", "electrical"},
    "Structure and mounts": {"structure", "mount_structure"},
    "Line management and articulation": {
        "guide", "traverse_nut", "carriage", "traverse_screw", "traverse_rails",
        "traverse_bearings", "traverse_transmission", "swivel_pivot_shaft",
        "swivel_pivot_flange", "swivel_pivot_housing", "swivel_bearing",
        "swivel_yoke", "swivel_joint",
    },
}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def compare(rows, bridge):
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    if sha256(payload).hexdigest() != SNAPSHOT:
        raise ValueError("Inventory changed. Review scope before reclassification.")
    counts = Counter(g for group in GROUPS.values() for g in group)
    if set(counts.values()) != {1} or not counts.keys() <= {r["group"] for r in rows}:
        raise ValueError("Invalid carrier groups")
    carrier = []
    for name, groups in GROUPS.items():
        part = [r for r in rows if r["group"] in groups]
        if any(r["owner"] != "equipment" for r in part):
            raise ValueError("Unexpected ownership")
        carrier.append(dict(name=name, rows=len(part), kg=round(fsum(r["mass_kg"] for r in part), 9)))
    buckets = {
        "harness": [r for r in rows if r["owner"] == "person_harness"],
        "variableLine": [r for r in rows if r["owner"] == "variable_rope"],
        "priorStage": [r for r in rows if r["owner"] == "equipment" and r["group"] not in counts],
        "priorEndpoints": [r for r in rows if r["owner"] not in
                           ("equipment", "variable_rope", "person_harness")],
    }
    if ([len(r) for r in buckets.values()] != [1, 2, 2, 2]
            or sum(r["rows"] for r in carrier) + sum(map(len, buckets.values())) != len(rows)):
        raise ValueError("Unreviewed ownership boundary")
    kg = {name: round(fsum(r["mass_kg"] for r in part), 9) for name, part in buckets.items()}
    carrier_kg = round(fsum(r["mass_kg"] for r in rows if r["group"] in counts), 9)
    if (abs(carrier_kg + fsum(kg.values()) - bridge["totalKg"]) > 1e-8
            or len(rows) != bridge["rows"]):
        raise ValueError("Archived mass mismatch")
    retained = round(carrier_kg + kg["harness"] + kg["variableLine"], 9)
    return dict(scope="Unoccupied preattached comparison. Retained entries are unchanged estimates.",
                source=SOURCES["inventory"], componentDigest=SNAPSHOT,
                originalKg=bridge["totalKg"], carrierGroups=carrier, carrierKg=carrier_kg,
                harnessKg=kg["harness"], variableLineKg=kg["variableLine"],
                priorStageKg=kg["priorStage"], priorEndpointsKg=kg["priorEndpoints"],
                retainedKg=retained, gapTo40Kg=round(retained - 40, 9),
                wearableKg=None, fixedSiteKg=None, additionalCostUsd=None, totalCostUsd=None,
                note="Previous endpoints are outside the common subtotal. Their replacement "
                     "and location are unresolved. No transfer to fixed infrastructure assumed.")


def report():
    return compare(read(SOURCES["inventory"])["components"], read("project/mass-bridge.json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    destination = parser.parse_args().output
    result = report()
    with destination.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
