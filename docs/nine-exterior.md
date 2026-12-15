# Do the large regions connect to cells that pass the containment check?

**Yes, under the grid's face adjacency rule.** Starting from 2,450 cells that pass the conservative check, the search reaches another 2,909 cells. It leaves 335 cells disconnected. Removing those isolated cells preserves the largest mirrored region of 2,127 cells, or 5.217 L per side. This is a reason to check containment directly. Actual clearance remains unknown.

[Recorded field](../project/nine-free-frames.json) · [Flood fill](../scripts/nine_exterior.py) · [Result](../project/nine-exterior.json) · [Independent checks](../scripts/test_nine_exterior.py)

## What changed

The field combines all three drawings over 7,910 recorded frames from one performer and two synthetic poses. The conservative mask excludes potential interiors using bounding boxes. The surface mask excludes recorded surface crossings and equipment overlaps. Starting at every cell open under both masks, the search crosses shared faces in the full field, including across the midplane. It cannot enter a surface-blocked cell, step diagonally or leave the grid.

After the search, split the field into halves. Use the [same connected-region count](nine-free-shape.md) on the left half, the reflected right half and their intersection. Mirrored counts require the same arbitrary shape on each side. All numbers below are whole cells in the largest component.

| Region | Conservative | Reached from conservative cells | Surfaces only |
| --- | ---: | ---: | ---: |
| Left | 427 | 2,311 | 2,311 |
| Right | 2,023 | 3,048 | 3,048 |
| Mirrored per side | 412 | 2,127 | 2,127 |

## Conditional 32 m comparison

The recorded field uses [inventory estimates](nine-stock-scope.md) rounded up to whole cells per side. Positive margins mean only that enough cells were counted. A single-cell passage can join two much larger regions.

| Estimate | Cells needed per side | Mirrored margin | Separate shapes, equal shares |
| --- | ---: | ---: | ---: |
| Ideal cylinder | 523 | +1,604 | +1,788 |
| BUCKET 15 | 1,833 | +294 | +478 |
| BUCKET 30 | 1,435 | +692 | +876 |
| CMC #2 | 2,098 | +29 | +213 |
| ACS-0009-1, 5 L label | 1,833 | +294 | +478 |
| ACS-0009-1, 9 L label | 3,299 | −1,172 | −988 |

The [two ACS labels](nine-small-catalogue.md) describe the same article and conflict. The calculation does not choose between them. The [two-box limit](nine-free-limit.md) still applies to rectangular volumes.

## What could invalidate the path

An exterior interpretation requires genuinely exterior seeds and closed surfaces that register every separating crossing. A triangle coincident with a grid face can separate two cells without entering either interior. Mesh holes, numerical contact tolerances and unverified closures can also create apparent paths. Disconnected cells could still be outside. Check the newly reached cells independently before treating them as available. Wall thickness, accessibility, actual packing, motion under load and physical fit remain unresolved.

Run `python -B -m scripts.nine_exterior --output tmp/exterior-repeat.json` with a fresh path and `python -B -m unittest scripts.test_nine_exterior`.
