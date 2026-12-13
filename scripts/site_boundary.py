"""Partition existing accounting groups. No assumed new equipment or motion."""
import argparse
import json
from math import fsum, isfinite
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "project/climb-scope.json"
DRIVE, POWER = "Drive and holding", "Power and electronics"
CASES = (
    ("All retained groups carried", ()),
    ("Drive and holding at site", (DRIVE,)),
    ("Drive, holding and power at site", (DRIVE, POWER)),
)


def compare(source):
    groups = {row["name"]: row["kg"] for row in source["carrierGroups"]}
    if len(groups) != len(source["carrierGroups"]) or not {DRIVE, POWER} <= groups.keys():
        raise ValueError("Duplicate or missing groups")
    fixed = {"Harness": source["harnessKg"], "Variable line": source["variableLineKg"]}
    if groups.keys() & fixed.keys():
        raise ValueError("Duplicate harness or line")
    masses = {**groups, **fixed}
    for kg in [*masses.values(), source["carrierKg"], source["retainedKg"]]:
        if type(kg) not in (int, float) or not isfinite(kg) or kg <= 0:
            raise ValueError("Expected positive recorded mass")
    total = source["retainedKg"]
    # Source group subtotals are independently rounded to nine decimal places.
    if (abs(fsum(groups.values()) - source["carrierKg"]) > 4e-9
            or abs(fsum(masses.values()) - total) > 4e-9):
        raise ValueError("Inconsistent aggregate mass")

    scenarios = []
    for name, site_groups in CASES:
        site = fsum(masses[g] for g in site_groups)
        carried = total - site
        left = [g for g in masses if g not in site_groups]
        if abs(carried - fsum(masses[g] for g in left)) > 4e-9:
            raise ValueError("Mass partition mismatch")
        scenarios.append(dict(name=name, siteGroups=list(site_groups), carriedGroups=left,
                              carriedKg=round(carried, 9), siteKg=round(site, 9),
                              combinedKg=round(carried + site, 9), marginTo40Kg=round(40-carried, 9),
                              extraCarriedKg=None, extraSiteKg=None, buildKg=None,
                              additionalCostUsd=None, totalCostUsd=None))
    return dict(source=SOURCE, comparisonKg=40, retainedKg=total, groupsKg=masses,
                scope="Accounting only. Includes all retained line mass on the moving side. "
                      "Person, new connection, site provision and other additions excluded.",
                scenarios=scenarios)


def report():
    return compare(json.loads((ROOT / SOURCE).read_text(encoding="utf-8")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    destination = parser.parse_args().output
    result = report()
    with destination.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(result, indent=2) + "\n")
