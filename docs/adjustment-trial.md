# Can the same setting be selected twice?

[Open the local trial](http://127.0.0.1:8765/trial.html) · [Explore the controls](http://127.0.0.1:8765/#fit)

**The software is ready for a label-selection pilot. Human repeatability is unmeasured.** It uses abstract labels without equipment or body measurements. There is no need to wear, suspend or operate anything.

## Design

Each run compares two layouts in two rounds. Each block has six visible targets. Both layouts see each target once per round. The first layout is randomly assigned. The order reverses for the second round. Each block shuffles targets and avoids repeating one immediately at a boundary. Each attempt begins unset. Earlier choices, counts, hints about what is reachable and correctness feedback stay hidden until all 24 attempts are complete. The layouts themselves are visible. This is a matching task, with no memory or speed test.

| Comparison with separate controls | Targets | Available on both |
| --- | --- | ---: |
| Separate plus shortcuts | D5, C5, D6, C6, B5, D4 | 6 |
| Seventeen presets | C4, C6, F7, B5, E6, D4 | 6 |
| Linked strip | C4, C6, F7, B5, E6, D4 | 3 |

The shortcut trial deliberately includes three shortcut hits and three fallback cases. That mix is more favourable to shortcuts than the [held-out survey counts](adjustment-shortcuts.md). The other comparisons reuse the [paper targets](../desk/adjustment-sheet.svg). The paper starts at A1 and uses fixed order. Keep paper and digital results separate. The exact same target is required in both rounds regardless of how it was selected.

## Scoring

- The main count is targets reached exactly twice, out of all shared targets. Skipped targets remain in this denominator and are reported as incomplete. A perfect result is six of six for shortcuts or presets, three of three for linked.
- A missed return requires a correct first selection and an incorrect second selection on a completed shared target. A repeated error means the same incorrect answer twice. Choosing **Not available** on an available target is an incorrect answer. **Skip** leaves an attempt unanswered.
- Missing pairs on the linked strip are excluded from both layouts' shared score. The trial counts how often they were correctly identified in both rounds. Selecting the wrong pair for an impossible target cannot lower a shared score.
- Review the two rounds side by side before clearing. A single session cannot show that one layout works better in general. This selection task leaves reach, donning, clothing, comfort and load effects untested.

The session summary counts label presses on shared targets, including repeats and work before skipping. Record, Skip and Not available are excluded from the press count. Changing a previously selected mark counts as one change per press even if both marks change. A change need not be a mistake. Shortcut use counts attempts with at least one shortcut press. A one-press hit needs an exact recorded answer with a single shortcut press and no other selections. Its denominator is the six attempts with a shortcut available. Six correct returns are possible without ever using a shortcut.

The read-only summary contains only layout order and aggregate counts. Click the text to select it. The page never sends it anywhere. A result with no correct first selections has no opportunity for a missed return.

## Local data and verification

The [page](../desk/trial.html) requests only two lists of anonymous label pairs from the local desk. Answers exist in the open page's memory. There is no save or submission. Clear results, leave the page or reload to discard them. The trial never edits the project board. Synthetic software runs are excluded from human evidence.

Run these offline checks from the repository root with Node and Python installed.

```powershell
node --test desk/test_trial.js
python -B -m unittest desk.test_server
```

The [software checks](../desk/test_trial.js) exercise every label pair, round order, blank starts, shortcut overrides, unavailable choices, repeated errors, skips and hidden interim scores. See the [paper study](adjustment.md) for the original design question.
