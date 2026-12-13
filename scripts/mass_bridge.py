"""Reconcile aggregate mass entries in the archived inventory. No physics."""
from __future__ import annotations

import argparse
import json
from math import fsum, isfinite
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "before": "work/n10-air-package-screen-v2/candidate.json",
    "inventory": "work/n10-disconnect-package-v2/candidate.json",
    "relocated": "work/n10-battery-layout-v1/candidate.json",
    "summary": "work/n10-whole-package-decision-v1/summary.json",
    "comparison": "work/contact-mass-v1/summary.json",
}
BASES = {
    "Catalogue references": ("published_family", "published_class", "historical_catalogue",
                             "published_comparator"),
    "Geometry estimates": ("geometry", "ideal-untrimmed-tube-wall-geometry"),
    "Mixed provisional estimates": ("provisional-catalogue-and-geometry",
                                     "provisional-explicit-geometry-or-catalogue"),
    "Allowances": ("allocated",),
    "Initial gas": ("ideal_gas_initial_state",),
}


def read_sources():
    return {key: json.loads((ROOT / path).read_text(encoding="utf-8"))
            for key, path in SOURCES.items()}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def tally(doc):
    items = {}
    for r in doc["components"]:
        key, kg = r["name"], r["mass_kg"]
        check(key and key not in items, "Duplicate or missing inventory name")
        check(type(kg) in (float, int) and isfinite(kg) and kg > 0, "Invalid mass")
        items[key] = (kg, r["group"], r["mass_basis"])
    return items


def reconcile(data):
    doc, summary = data["inventory"], data["summary"]
    items = tally(doc)
    check(items == tally(data["relocated"]), "Relocation changed the mass ledger")
    total = fsum(m for m, _, _ in items.values())
    check(abs(total - summary["equipment_kg"]) < 1e-9, "Total mismatch")
    groups = summary["mass_by_group_kg"]
    check(set(groups) == {g for _, g, _ in items.values()}, "Groups changed")
    for group, reported in groups.items():
        actual = fsum(m for m, g, _ in items.values() if g == group)
        check(abs(actual - reported) < 1e-9, "Group subtotal mismatch")

    before = {k: row[0] for k, row in tally(data["before"]).items()}
    prior = fsum(before.values())
    retained = []
    for change in doc["disconnect_inventory"]["changes"]:
        original, renamed = change["clutch_name"], change["support_name"]
        check(renamed not in before and original in before, "Ambiguous carry-over")
        before[renamed] = before.pop(original)
        retained.append(before[renamed])
    check(all(k in items and items[k][0] == v for k, v in before.items()),
          "Prior mass dropped or changed")
    additions = set(items) - set(before)
    check(additions == {x["clutch_name"] for x in doc["disconnect_inventory"]["changes"]},
          "Unexpected additions")
    added = fsum(items[key][0] for key in additions)
    check(abs(prior + added - total) < 1e-9, "Prior mass bridge failed")

    gas = [k for k, (_, _, tag) in items.items() if tag == "ideal_gas_initial_state"]
    check(sorted(gas) == sorted(doc["air_inventory"]["gas_rows"]), "Gas rows changed")
    check(abs(fsum(items[k][0] for k in gas) - summary["initial_gas_kg"]) < 1e-9,
          "Gas subtotal mismatch")
    tags = [tag for group in BASES.values() for tag in group]
    check(len(tags) == len(set(tags)) and set(tags) == {t for _, _, t in items.values()},
          "Overlapping or unknown mass bases")
    basis = []
    for name, selected in BASES.items():
        values = [m for m, _, tag in items.values() if tag in selected]
        basis.append(dict(name=name, tags=list(selected), rows=len(values),
                          kg=round(fsum(values), 9)))
    catalogue = next(r["kg"] for r in basis if r["name"] == "Catalogue references")
    scenarios = []
    for trial in data["comparison"]["trials"]:
        mass = trial["equipment_kg"]
        check(type(mass) in (int, float) and isfinite(mass) and mass > 0, "Invalid trial")
        scenarios.append(dict(equipmentKg=round(mass, 9), gapKg=round(total - mass, 9),
                              belowCatalogue=mass < catalogue))
    return dict(scope="Historical equipment only. Positive gap = archived mass above trial.",
                sources=SOURCES, rows=len(items), groupCount=len(groups),
                priorKg=round(prior, 9), addedKg=round(added, 9),
                retainedInsidePriorKg=fsum(retained), totalKg=round(total, 9),
                catalogueKg=catalogue, gapTo40Kg=round(total - 40, 9),
                basis=basis, scenarios=scenarios,
                limits="Catalogue entries include proxies. Physical overlap, omitted costs and "
                       "missing mass remain unresolved. No hardware lower bound.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    target = parser.parse_args().output
    report = reconcile(read_sources())
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
